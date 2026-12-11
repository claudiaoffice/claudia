"""What a document process asks of the main process (E3.15 S3, #707, Q3 and Q6): the AI's model and the server's fonts.
What crosses the link comes back as it went, and a server of document processes answers ``@ai`` and its fonts as one
process did."""

import asyncio
import functools
import json
import multiprocessing
import time

import pytest
from starlette.testclient import TestClient

from claudia_ai import (
    FailureReason,
    ModelError,
    ModelRunner,
    ModelTimeout,
    ProviderError,
    Request,
    ToolSpec,
    request_from_json,
    request_to_json,
)
from claudia_ai.testing import FakeModel
from claudia_server.ai_consent import AiConsent
from claudia_server.ai_desk import ProviderDesk
from claudia_server.ai_server_runner import AiServerRunner, AiServerStart
from claudia_server.cli import make_plan
from claudia_server.document_calls import (
    LinkedDesk,
    LinkedFontGetter,
    LinkedRunner,
    answer_ai,
    model_error,
    refuse_model_error,
)
from claudia_server.document_host import desk_state
from claudia_server.document_link import CallFailed, CallRefused, Link
from claudia_server.document_plan import Shared
from claudia_server.hub import SERVER_FONTS_CHANGED
from claudia_server.protocol import PROTOCOL_VERSION

PASSWORD = "Correct-Horse-9"
DEADLINE = 20


def run(scenario):
    """A test written as a coroutine, run on an event loop of its own."""

    @functools.wraps(scenario)
    def test(*args, **kwargs):
        return asyncio.run(scenario(*args, **kwargs))

    return test


def _links(answer):
    main_end, document_end = multiprocessing.Pipe()
    main = Link(main_end, trusted_peer=False, answer=answer)
    document = Link(document_end, trusted_peer=True)
    return main, document


# ------------------------------------------------------------------------------------------------- what crosses
def test_a_request_to_the_model_comes_back_as_it_went():
    request = Request(
        asker="ann",
        text="sum the column",
        context="Sheet1: A1..A3",
        tools=(ToolSpec("set_cells", "set_cells(...)", "write cells"), ToolSpec("look", "look()", "read", "look")),
        history=({"role": "user", "content": "hi"},),
        exchange=({"role": "assistant", "content": "ok"},),
        persona="careful",
        skills="sums",
    )
    sent = json.loads(json.dumps(request_to_json(request)))  # it travels as JSON
    assert request_from_json(sent) == request


@pytest.mark.parametrize(
    "error",
    [
        ModelTimeout("the model did not answer in 60 s"),
        ProviderError(FailureReason.TIMED_OUT, "no answer"),
        ProviderError(FailureReason.OTHER, ""),
        ModelError("the model broke"),
    ],
)
def test_an_error_of_the_model_comes_back_as_it_was_raised(error):
    refused = refuse_model_error(error)
    again = model_error(CallFailed(refused.kind, refused.code, refused.to_data()["message"]))
    assert type(again) is type(error)
    assert str(again) == str(error)
    if isinstance(error, ProviderError):
        assert (again.reason, again.detail) == (error.reason, error.detail)


def test_a_linked_desk_decides_as_the_servers_desk_and_keeps_a_runner_that_stays():
    """The key risk of deciding in another process: a question running on Claude is stopped because the desk was
    sent again unchanged, or goes on after its runner was replaced (``ProviderDesk.may_ask_claude``)."""
    main_end, _ = multiprocessing.Pipe()
    link = Link(main_end, trusted_peer=True)
    local = ModelRunner(FakeModel(), timeout=5)
    try:
        from claudia_server.ai_desk import ProviderDesk

        desk = ProviderDesk()
        desk.install(provider="local", local=local)
        linked = LinkedDesk(link, desk_state(desk))
        decision, _note = linked.decide(AiConsent())
        assert isinstance(decision.runner, LinkedRunner)
        assert (decision.runner.name, decision.via.provider) == (local.name, "local")
        held = linked.local
        linked.take(desk_state(desk))
        assert linked.local is held
        replacement = ModelRunner(FakeModel(), timeout=5)
        desk.install(provider="local", local=replacement)
        linked.take(desk_state(desk))
        assert linked.local is not held
        replacement.close()
    finally:
        local.close()


@run
async def test_a_get_of_a_font_hears_how_it_goes_and_takes_the_catalogue_it_answers_with():
    heard = []

    async def answer(name, args):
        assert (name, args["family"]) == ("font_get", "Lato")
        main.send("font_progress", listen=args["listen"], state="getting", done=5, total=10)  # before the answer,
        return {"catalogue": "after"}  # on the same link: it is heard first

    main, document = _links(answer)
    shared = Shared(getting={"on": True, "limit": 10})
    getter = LinkedFontGetter(document, shared)
    document.on_message = getter.heard
    main.start()
    document.start()

    class Family:
        family = "Lato"

    await getter.get(Family(), lambda *state: heard.append(state), object())
    assert heard == [("getting", 5, 10)]
    assert shared.catalogue == {"catalogue": "after"}
    main.close()
    document.close()


@run
async def test_a_get_the_main_process_refuses_is_refused_as_there():
    from claudia_fonts import GetRefused

    def answer(_name, _args):
        raise CallRefused("font", "space-full", "no room")

    main, document = _links(answer)
    main.start()
    document.start()

    class Family:
        family = "Lato"

    with pytest.raises(GetRefused) as refused:
        await LinkedFontGetter(document, Shared(getting={"on": True, "limit": 1})).get(Family(), print, None)
    assert refused.value.code == "space-full"
    main.close()
    document.close()


# ------------------------------------------------------------------------------------------------ a whole server
def server(tmp_path):
    plan = make_plan(
        ["--no-tls", "--state-dir", str(tmp_path / "state"), "--document-processes", "--plain-dir", str(tmp_path)]
    )
    return TestClient(plan.app)


def hello(create=True):
    return {
        "id": 1,
        "method": "hello",
        "params": {"protocol": PROTOCOL_VERSION, "user": "ann", "password": PASSWORD, "create": create},
    }


def until_frame(ws, found):
    deadline = time.monotonic() + DEADLINE
    while time.monotonic() < deadline:
        frame = ws.receive_json()
        if found(frame):
            return frame
    raise AssertionError("not sent in time")


@pytest.mark.must_not_break("E3.15")
def test_the_ai_of_a_document_in_its_own_process_is_answered_by_the_servers_model(tmp_path):
    """The key risk of Q3: the engine runs in the document's process and the model in the main process, and a
    question gets no answer across them."""
    with server(tmp_path) as client:
        suite = client.app.state.suite
        desk = suite.first.desk
        runner = ModelRunner(FakeModel(lambda _messages: "Hello from the model."), timeout=10)
        desk.install(provider="local", local=runner)
        for module in suite:
            module.use_ai(lambda: None)  # what the settings page does once it installed a model
        try:
            with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
                ws.send_json(hello())
                assert ws.receive_json()["ok"]
                ws.send_json({"id": 2, "method": "chat", "params": {"text": "@ai hello"}})
                said = until_frame(ws, lambda frame: "Hello from the model." in json.dumps(frame))
                assert said["event"] == "chat"
        finally:
            runner.close()


def test_a_font_added_from_a_document_needs_an_administrator_the_main_process_knows(tmp_path):
    with server(tmp_path) as client, client.websocket_connect("/api/composes/docs/plan/ws") as ws:
        ws.send_json(hello())
        assert ws.receive_json()["ok"]
        params = {"family": "Lato", "admin": "not-a-sign-in", "licence": "OFL"}
        ws.send_json({"id": 2, "method": "add_font_to_server", "params": params})
        answer = until_frame(ws, lambda frame: frame.get("id") == 2)
        assert answer["error"]["code"] == "unauthorized"


def test_when_the_servers_fonts_change_every_open_document_is_told(tmp_path):
    with server(tmp_path) as client, client.websocket_connect("/api/composes/docs/plan/ws") as ws:
        ws.send_json(hello())
        assert ws.receive_json()["ok"]
        client.app.state.suite.module("composes").tell_open_documents(SERVER_FONTS_CHANGED, {})
        assert until_frame(
            ws, lambda frame: frame.get("event") == "ephemeral" and frame["data"].get("kind") == SERVER_FONTS_CHANGED
        )
        texts = client.app.state.suite.module("composes")
        assert client.portal.call(texts.open_documents_asking_for, {"Inter"}) == 1  # a new text asks for it
        assert client.portal.call(texts.open_documents_asking_for, {"Nobody Sans"}) == 0


def test_adding_a_documents_fonts_runs_off_the_main_loop():
    """Writing font files and changing the catalogue takes a while; on the main loop it would hold up every document
    of the server (S5, #709, round 2 Q2)."""
    import asyncio
    import threading
    from types import SimpleNamespace

    from claudia_server import document_calls

    main_thread = threading.get_ident()
    seen = {}

    class SlowFonts:
        def add(self, files, *, family, licence, admin):
            seen["thread"] = threading.get_ident()

    host = SimpleNamespace(
        state=SimpleNamespace(server_fonts=SlowFonts()), hub=SimpleNamespace(font_catalogue=lambda: "catalogue")
    )
    args = {"files": [], "family": "Sans", "licence": "OFL", "admin": "root"}
    assert asyncio.run(document_calls.answer_font_add(host, args)) == "catalogue"
    assert seen["thread"] != main_thread


def test_the_ai_of_a_document_in_its_own_process_is_answered_by_the_ai_server(tmp_path):
    """D1970: document process, main process, AI server, and back: three processes, one answer."""
    with server(tmp_path) as client:
        suite = client.app.state.suite
        desk = suite.first.desk
        start = AiServerStart("echo", ("--model-factory", "claudia_ai.testing:echo_model"), 50, 30.0)
        runner = AiServerRunner(start, health=desk.health, now=desk.now)
        runner.start()
        desk.install(provider="local", local=runner)
        for module in suite:
            module.use_ai(lambda: None)
        try:
            with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
                ws.send_json(hello())
                assert ws.receive_json()["ok"]
                ws.send_json({"id": 2, "method": "chat", "params": {"text": "@ai through three processes"}})
                said = until_frame(
                    ws, lambda frame: frame.get("event") == "chat" and frame["data"].get("author") == "ai"
                )
                assert said["data"]["text"] == "through three processes"
                assert said["data"]["via"] == {"provider": "local", "label": "echo", "remote": False, "note": ""}
        finally:
            runner.close()


# ------------------------------------------------------------------------------------- a question given up (D1972)
class _Host:
    """What ``answer_ai`` needs of the host of an app: its desk."""

    def __init__(self, desk):
        self.desk = desk


async def _ask_over_the_link(runner, scenario):
    """A document's ``LinkedRunner`` asking ``runner`` in the main process over a real link, as ``scenario`` does."""
    desk = ProviderDesk()
    desk.install(provider="local", local=runner)
    host = _Host(desk)
    main_end, document_end = multiprocessing.Pipe()
    main = Link(
        main_end,
        trusted_peer=False,
        answer=lambda name, args: answer_ai(host, args, document="composes/d1"),
        cancellable=frozenset({"ai_answer"}),
    )
    document = Link(document_end, trusted_peer=True)
    main.start()
    document.start()
    linked = LinkedDesk(document, desk_state(desk)).local
    try:
        return await scenario(linked, document)
    finally:
        main.close()
        document.close()


async def _until_answering(runner):
    while await runner.answering() is None:
        pass


@pytest.fixture
def echo_server():
    desk_health = ProviderDesk().health
    start = AiServerStart("echo", ("--model-factory", "claudia_ai.testing:echo_model"), 50, 60.0)
    runner = AiServerRunner(start, health=desk_health, now=lambda: "2026-12-07T12:00:00Z")
    runner.start()
    yield runner
    runner.close()


def test_a_question_the_document_gives_up_stops_the_model_in_the_ai_server(echo_server):
    """The key risk of S7.3: one question nobody waits for holds up every document behind it."""

    async def scenario(linked, _document):
        waiting = asyncio.create_task(linked.answer(Request("ann", "wait")))
        await _until_answering(echo_server)
        waiting.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiting
        return await asyncio.wait_for(linked.answer(Request("ann", "next")), 30)

    assert asyncio.run(_ask_over_the_link(echo_server, scenario)).say == "next"


def test_a_document_process_that_dies_stops_its_question_in_the_ai_server(echo_server):
    async def scenario(linked, document):
        waiting = asyncio.create_task(linked.answer(Request("ann", "wait")))
        await _until_answering(echo_server)
        document.close()  # as its process ends
        with pytest.raises(ModelError):
            await waiting
        while await echo_server.answering() is not None:
            pass  # the AI server's model stops: it would work on for 60 s otherwise
        return True

    assert asyncio.run(asyncio.wait_for(_ask_over_the_link(echo_server, scenario), 30))
