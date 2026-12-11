"""A document process (E3.15 S3, #707, D1880): real processes, started as a server starts them, with the test in the
place of the main process at the other end of the link (``document_link``)."""

import asyncio
import functools
import json
import multiprocessing

import pytest

from claudia_composes import TextModel
from claudia_server.app_host import Hello
from claudia_server.document_link import CallFailed, Frame, Link
from claudia_server.document_plan import PLAIN, SEALED, DocumentPlan, model_spec
from claudia_server.document_process import (
    FORKSERVER,
    SPAWN,
    context_for,
    describe,
    modules_of,
    start,
    start_method,
)
from claudia_server.suite import APP_MODELS

PASSWORD = "Correct-Horse-9"
DEADLINE = 20


def run(scenario):
    """A test written as a coroutine, run on an event loop of its own."""

    @functools.wraps(scenario)
    def test(*args, **kwargs):
        return asyncio.run(scenario(*args, **kwargs))

    return test


@pytest.fixture(scope="module")
def context():
    return context_for(start_method(), APP_MODELS.values())


def plan_for(folder, store=PLAIN, **options) -> DocumentPlan:
    options.setdefault("sweep_interval", 0.02)
    return DocumentPlan("composes", model_spec(TextModel), store, folder, **options)


STARTED: list = []


@pytest.fixture(autouse=True)
def no_process_outlives_its_test():
    """A test that fails half-way must not leave its document processes running (they would hold pytest's output)."""
    yield
    while STARTED:
        process = STARTED.pop()
        if process.is_alive():
            process.kill()
        process.join(DEADLINE)


class Main:
    """The main process's end of one document process's link, as a test drives it."""

    def __init__(self, context, plan: DocumentPlan, doc_id: str):
        self.process, connection = start(context, modules_of(APP_MODELS.values()))
        STARTED.append(self.process)
        self.frames: dict[int, list] = {}
        self.messages: list[dict] = []
        self.gone = asyncio.Event()
        self.link = Link(
            connection,
            trusted_peer=False,
            on_frame=self._frame,
            on_message=self.messages.append,
            on_closed=self.gone.set,
            answer=self._answer,
        )
        self.hashing = 0
        self.link.start()
        self.link.send("start", plan=plan, doc=doc_id)

    def _answer(self, name, _args):
        assert name == "hash"  # the server's cap on hashing: the main process's (SEC-03)
        self.hashing += 1
        return True

    def _frame(self, frame: Frame) -> None:
        self.frames.setdefault(frame.sid, []).append(json.loads(frame.data))

    async def enter(self, hello: Hello, number: int = 1):
        return await asyncio.wait_for(self.link.call("enter", hello=hello, enter=number), DEADLINE)

    async def until(self, condition) -> None:
        async with asyncio.timeout(DEADLINE):
            while not condition():
                await asyncio.sleep(0.005)

    async def answers_of(self, sid: int, request_id) -> dict:
        await self.until(lambda: any(frame.get("id") == request_id for frame in self.frames.get(sid, [])))
        return next(frame for frame in self.frames[sid] if frame.get("id") == request_id)

    async def ended(self) -> None:
        await asyncio.wait_for(self.gone.wait(), DEADLINE)
        await asyncio.to_thread(self.process.join, DEADLINE)
        assert self.process.exitcode == 0


def hello(doc_id: str, user: str = "ann", password: str = PASSWORD, *, create: bool = False) -> Hello:
    return Hello(doc_id, {"user": user, "password": password, "create": create}, "en", may_create=True)


def test_the_systems_part_ways_on_whether_python_offers_a_forkserver():
    """The key risk of the first deep divergence between the systems (D1890): it is decided by something other than
    what a system can do, and a Linux or macOS server spawns (1.5 s a document) or a Windows one tries to fork."""
    assert start_method(["fork", "spawn", "forkserver"]) == FORKSERVER  # Linux
    assert start_method(["spawn", "fork", "forkserver"]) == FORKSERVER  # macOS
    assert start_method(["spawn"]) == SPAWN  # Windows
    assert "forkserver" in describe(FORKSERVER)
    assert "started ahead" in describe(SPAWN)


@pytest.mark.must_not_break("E3.15")
@run
async def test_a_person_makes_a_document_and_her_window_is_served_from_its_own_process(context, tmp_path):
    """The key risk of a document in its own process: the window it is reached through does not work as it did in
    one process (the welcome first, then every frame answered, in order)."""
    main = Main(context, plan_for(tmp_path), "plan")
    entered = await main.enter(hello("plan", create=True))
    assert (entered["user"], entered["role"], entered["created"]) == ("ann", "owner", True)
    assert {"op": "admitted", "enter": 1} in main.messages
    assert main.hashing >= 1 and main.messages.count({"op": "hashed"}) == main.hashing
    main.link.send("connect", ticket=entered["ticket"], sid=3, request=0)
    for number in range(1, 6):
        main.link.send_frame(3, json.dumps({"id": number, "method": "ping"}))
    await main.answers_of(3, 5)
    answered = [frame["id"] for frame in main.frames[3] if "id" in frame]
    assert answered == [0, 1, 2, 3, 4, 5]
    welcome = main.frames[3][0]["result"]
    assert (welcome["user"], welcome["doc"], welcome["created"]) == ("ann", "plan", True)
    main.link.send("close", sid=3)
    await main.link.call("end")
    await main.ended()
    assert main.messages[-1] == {"op": "ending", "doc": "plan"}
    assert (tmp_path / "plan.claudia").exists() or any(tmp_path.iterdir())


@run
async def test_a_wrong_password_enters_nobody_and_the_process_ends(context, tmp_path):
    first = Main(context, plan_for(tmp_path), "plan")
    entered = await first.enter(hello("plan", create=True))
    first.link.send("connect", ticket=entered["ticket"], sid=1, request=0)
    await first.answers_of(1, 0)
    first.link.send("close", sid=1)
    await first.link.call("end")
    await first.ended()

    second = Main(context, plan_for(tmp_path), "plan")
    assert await second.enter(hello("plan", password="Wrong-Horse-9")) is None
    await second.ended()  # nobody is in, nothing is open: nothing keeps it


@run
async def test_the_document_is_unloaded_after_its_idle_time_and_the_process_ends(context, tmp_path):
    main = Main(context, plan_for(tmp_path, idle_unload=0.05), "plan")
    entered = await main.enter(hello("plan", create=True))
    main.link.send("connect", ticket=entered["ticket"], sid=1, request=0)
    await main.answers_of(1, 0)
    main.link.send_frame(1, json.dumps({"id": 1, "method": "ping"}))
    await main.answers_of(1, 1)
    main.link.send("close", sid=1)
    await main.ended()


@run
async def test_a_process_with_a_window_open_does_not_end_to_make_room(context, tmp_path):
    main = Main(context, plan_for(tmp_path), "plan")
    entered = await main.enter(hello("plan", create=True))
    main.link.send("connect", ticket=entered["ticket"], sid=1, request=0)
    await main.answers_of(1, 0)
    assert await main.link.call("end") is False
    main.link.send("close", sid=1)
    await main.until(lambda: True)
    assert await main.link.call("end") is True
    await main.ended()


@run
async def test_a_sealed_document_is_packed_before_its_process_ends(context, tmp_path):
    """The key risk of ending a process: the next one opens the document before the last one packed it."""
    first = Main(context, plan_for(tmp_path, SEALED), "plan")
    entered = await first.enter(hello("plan", create=True))
    first.link.send("connect", ticket=entered["ticket"], sid=1, request=0)
    await first.answers_of(1, 0)
    first.link.send_frame(1, json.dumps({"id": 1, "method": "chat", "params": {"text": "kept"}}))
    assert (await first.answers_of(1, 1))["ok"]
    first.link.send("close", sid=1)
    await first.link.call("end")
    await first.ended()

    second = Main(context, plan_for(tmp_path, SEALED), "plan")
    again = await second.enter(hello("plan"))
    second.link.send("connect", ticket=again["ticket"], sid=1, request=0)
    second.link.send_frame(1, json.dumps({"id": 1, "method": "chat_log"}))
    history = await second.answers_of(1, 1)
    assert "kept" in json.dumps(history)
    second.link.send("close", sid=1)
    await second.link.call("end")
    await second.ended()


@run
async def test_a_refusal_comes_back_as_what_the_gateway_answers(context, tmp_path):
    main = Main(context, plan_for(tmp_path, allow_create=False), "plan")
    assert await main.enter(hello("plan", create=True)) is None
    other = Main(context, plan_for(tmp_path), "plan")
    with pytest.raises(CallFailed) as refused:
        await other.enter(hello("Not an id!", create=True))
    assert refused.value.kind == "ending"  # not this process's document
    await main.ended()
    other.link.close()
    await asyncio.to_thread(other.process.join, DEADLINE)


def test_a_document_process_is_not_a_daemon():
    """A document process starts its own pool of one worker for heavy jobs (Q4 of #707), which a daemon may not."""
    process, link = start(multiprocessing.get_context(SPAWN))
    STARTED.append(process)
    try:
        assert process.daemon is False
    finally:
        link.close()
        process.join(DEADLINE)
