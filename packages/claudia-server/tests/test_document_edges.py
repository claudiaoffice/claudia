"""The edges of document processes (E3.15 S3, #707): refusals that come back over the link as the gateway answered
them in one process, a window a full document cannot take, and the error paths of what crosses the link."""

import asyncio
import functools
import json
import multiprocessing
from types import SimpleNamespace

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from test_server_formats import made

from claudia_ai import FailureReason, ModelError, ModelTimeout, ProviderError, Request, Turn
from claudia_composes import TextModel
from claudia_fonts import AddRefused, GetRefused
from claudia_server import create_app
from claudia_server.ai_desk import Failure, ProviderDesk
from claudia_server.apps.registry import methods_for
from claudia_server.auth import AuthRefused
from claudia_server.document_calls import (
    LinkedDesk,
    LinkedFontGetter,
    LinkedRunner,
    LinkedServerFonts,
    answer_ai,
    answer_font_add,
    answer_font_admin,
    answer_font_get,
    note_ai_health,
)
from claudia_server.document_host import DocumentProcesses, ProcessHost, _refusal
from claudia_server.document_link import CallFailed, CallRefused, Link, LinkClosed, encode_text
from claudia_server.document_plan import PLAIN, DocumentPlan, Shared, model_spec
from claudia_server.filestore import FileDirectory, FileProvider
from claudia_server.hub import Hub, HubError
from claudia_server.i18n import msg
from claudia_server.protocol import PROTOCOL_VERSION
from claudia_server.suite import Suite

PASSWORD = "Correct-Horse-9"


def run(scenario):
    """A test written as a coroutine, run on an event loop of its own."""

    @functools.wraps(scenario)
    def test(*args, **kwargs):
        return asyncio.run(scenario(*args, **kwargs))

    return test


def server(tmp_path, **plan_options):
    folder = tmp_path / "documents"
    processes = DocumentProcesses([model_spec(TextModel)])
    plan = DocumentPlan("composes", model_spec(TextModel), PLAIN, folder, **plan_options)
    store = Hub(FileProvider(folder, TextModel), methods=methods_for(TextModel))
    host = ProcessHost(store, FileDirectory(folder), processes=processes, plan=plan)
    return TestClient(create_app(Suite([host]), allowed_hosts={"testserver", "localhost"}))


def hello(**params):
    return {
        "id": 1,
        "method": "hello",
        "params": {"protocol": PROTOCOL_VERSION, "user": "ann", "password": PASSWORD, **params},
    }


def refused(ws, frame):
    ws.send_json(frame)
    answer = ws.receive_json()
    with pytest.raises(WebSocketDisconnect) as closed:
        ws.receive_json()
    return answer["error"]["code"], closed.value.code


# ------------------------------------------------------------------------ refusals, as the gateway answered them
def test_what_a_document_process_refuses_is_answered_as_one_process_answered_it(tmp_path):
    with server(tmp_path) as client:
        url = "/api/composes/docs/plan/ws"
        with client.websocket_connect(url) as ws:  # a password that is too short: the value cannot be used
            assert refused(ws, hello(create=True, password="short")) == ("bad_request", 4400)
        with client.websocket_connect(url) as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
        with client.websocket_connect(url) as ws:  # a plain folder keeps no recovery keys
            frame = hello(recovery_key="ABCD-EFGH", user="ann", password="Another-Horse-9")
            assert refused(ws, frame) == ("unavailable", 1013)
        upload = client.post("/api/uploads", content=made("xlsx"), headers={"x-claudia-name": "Budget.xlsx"})
        token = upload.json()["upload"]
        with client.websocket_connect("/api/composes/docs/budget/ws") as ws:  # a workbook is no text
            assert refused(ws, hello(create=True, upload=token)) == ("bad_request", 4400)


def test_a_document_with_as_many_windows_as_it_may_refuses_the_next(tmp_path):
    with server(tmp_path, max_connections=1) as client, client.websocket_connect("/api/composes/docs/plan/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        with client.websocket_connect("/api/composes/docs/plan/ws") as second:
            assert refused(second, hello()) == ("unavailable", 1013)


@pytest.mark.parametrize(
    ("kind", "code", "expected"),
    [("auth", "unauthorized", AuthRefused), ("value", "bad_request", ValueError), ("hub", "sealed", HubError)],
)
def test_a_refusal_of_a_document_process_becomes_the_error_the_gateway_knows(kind, code, expected):
    error = _refusal(CallFailed(kind, code, encode_text(msg("no {thing}", thing="way"))))
    assert isinstance(error, expected)
    assert str(error.args[0] if not isinstance(error, HubError) else error.message) == "no way"
    assert isinstance(_refusal(CallFailed("strange", "x", {})), HubError)


# ------------------------------------------------------------------------------- the AI, as a document process asks
class _Link:
    """A link whose calls answer as told."""

    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.sent = answer, error, []

    async def call(self, name, **args):
        if self.error is not None:
            raise self.error
        return self.answer

    def call_blocking(self, name, timeout, **args):
        if self.error is not None:
            raise self.error
        return self.answer

    def send(self, op, **data):
        if isinstance(self.error, LinkClosed):
            raise self.error
        self.sent.append((op, data))


@run
async def test_a_linked_runner_raises_what_the_main_process_said():
    request = Request(asker="ann", text="hi")
    assert await LinkedRunner(_Link(Turn(say="hello")), "local", "m", False, 1).answer(request) == Turn(say="hello")
    timeout = CallFailed("model", "timeout", encode_text("too slow"))
    with pytest.raises(ModelTimeout):
        await LinkedRunner(_Link(error=timeout), "local", "m", False, 1).answer(request)
    unknown = CallFailed("model", "provider:no-such-reason:x", encode_text("down"))
    with pytest.raises(ProviderError) as provider:
        await LinkedRunner(_Link(error=unknown), "claude", "c", True, 1).answer(request)
    assert provider.value.reason == FailureReason.OTHER
    with pytest.raises(ModelError, match="stopping"):
        await LinkedRunner(_Link(error=LinkClosed()), "local", "m", False, 1).answer(request)
    with pytest.raises(ModelError, match="did not come"):
        await LinkedRunner(_Link({"not": "a turn"}), "local", "m", False, 1).answer(request)


def test_what_goes_wrong_with_a_provider_is_told_to_the_main_process():
    link = _Link()
    desk = LinkedDesk(link, {"provider": "claude", "approved": True, "local": None, "claude": None})
    failure = Failure("claude", FailureReason.TIMED_OUT, "slow", "2026-12-04T10:00:00Z")
    desk.health.failed(failure)
    desk.health.answered("claude")
    assert [op for op, _ in link.sent] == ["ai_health", "ai_health"]
    assert link.sent[0][1]["reason"] == FailureReason.TIMED_OUT.value and link.sent[1][1]["reason"] is None
    desk.close()  # nothing to stop: the runners are the main process's
    LinkedDesk(_Link(error=LinkClosed()), {"provider": "stand-in"}).health.answered("claude")  # the server is going

    main = ProviderDesk()
    host = SimpleNamespace(desk=main)
    note_ai_health(host, {"provider": "claude", "reason": "timed-out", "detail": "slow", "when": "now"})
    assert main.health.last is not None and main.health.last.detail == "slow"
    note_ai_health(host, {"provider": "claude", "reason": "no-such", "detail": ""})
    assert main.health.last.reason == FailureReason.OTHER
    note_ai_health(host, {"provider": "claude", "reason": None})
    assert main.health.last is None
    note_ai_health(SimpleNamespace(desk=None), {"provider": "claude", "reason": None})


@run
async def test_the_main_process_answers_only_with_the_runner_it_still_has():
    class Runner:
        name, remote = "fake", False

        async def answer(self, request):
            if request.text == "fail":
                raise ModelTimeout("too slow")
            return Turn(say=request.text)

    runner = Runner()
    host = SimpleNamespace(desk=SimpleNamespace(local=runner, claude=None))
    data = {"asker": "ann", "text": "echo", "tools": [], "history": [], "exchange": []}
    assert (await answer_ai(host, {"slot": "local", "key": id(runner), "request": data})).say == "echo"
    with pytest.raises(CallRefused) as gone:
        await answer_ai(host, {"slot": "claude", "key": id(runner), "request": data})
    assert gone.value.kind == "model"
    with pytest.raises(CallRefused) as slow:
        await answer_ai(host, {"slot": "local", "key": id(runner), "request": {**data, "text": "fail"}})
    assert slow.value.code == "timeout"


# ------------------------------------------------------------------------------ the fonts, as a document process asks
def test_the_servers_fonts_seen_from_a_document_process():
    shared = Shared(server_name=None, getting=None)
    fonts = LinkedServerFonts(_Link("tobi"), shared)
    assert fonts.name() == "this server"
    assert fonts.administrator("token") == "tobi"
    assert LinkedServerFonts(_Link(None), shared).administrator("token") is None
    LinkedServerFonts(_Link({"catalogue": 1}), shared).add([("a.ttf", b"x")], family="A", licence="OFL", admin="tobi")
    assert shared.catalogue == {"catalogue": 1}
    with pytest.raises(AddRefused):
        refusing = _Link(error=CallFailed("font", "refused", encode_text("no folder")))
        LinkedServerFonts(refusing, shared).add([], family="A", licence="OFL", admin="tobi")
    getter = LinkedFontGetter(_Link(), shared)
    assert (getter.on, getter.limit, getter.find("Lato")) == (False, 0, None)


@run
async def test_a_get_is_refused_when_the_main_process_goes():
    class Family:
        family = "Lato"

    with pytest.raises(GetRefused) as refused_get:
        await LinkedFontGetter(_Link(error=LinkClosed()), Shared(getting={"on": True})).get(Family(), print, None)
    assert refused_get.value.code == "server-error"


@run
async def test_the_main_process_answers_the_font_calls_with_its_own_fonts():
    added = []

    class Fonts:
        def administrator(self, token):
            return "tobi" if token == "good" else None

        def add(self, files, *, family, licence, admin):
            if family == "Refused":
                raise AddRefused("no folder")
            added.append((files, family, licence, admin))

    store = SimpleNamespace(font_catalogue=lambda: "catalogue after")
    host = SimpleNamespace(state=SimpleNamespace(server_fonts=Fonts(), getter=None), hub=store)
    assert answer_font_admin(host, {"token": "good"}) == "tobi"
    assert answer_font_admin(host, {"token": 7}) is None
    args = {"files": [["a.ttf", "eA=="]], "family": "A", "licence": "OFL", "admin": "tobi"}
    assert await answer_font_add(host, args) == "catalogue after"
    assert added == [([("a.ttf", b"x")], "A", "OFL", "tobi")]
    with pytest.raises(CallRefused):
        await answer_font_add(host, {**args, "family": "Refused"})
    with pytest.raises(CallRefused):
        await answer_font_add(SimpleNamespace(state=SimpleNamespace(server_fonts=None)), args)

    class Getter:
        def find(self, family):
            return SimpleNamespace(family=family) if family != "Nobody" else None

        async def get(self, family, listener, document):
            listener("getting", 1, 2)
            if family.family == "Full":
                raise GetRefused("space-full", "no room")

    told = []
    running = SimpleNamespace(tell=lambda op, **data: told.append((op, data)))
    host.state.getter = Getter()
    assert await answer_font_get(host, running, {"family": "Lato", "listen": 3}) == "catalogue after"
    assert told == [("font_progress", {"listen": 3, "state": "getting", "done": 1, "total": 2})]
    for family, code in (("Nobody", "not-expected"), ("Full", "space-full")):
        with pytest.raises(CallRefused) as failed:
            await answer_font_get(host, running, {"family": family, "listen": 4})
        assert failed.value.code == code


# ----------------------------------------------------------------------------------------------- the link itself
@run
async def test_a_call_nobody_answers_and_a_blocking_call_that_waits_too_long():
    main_end, document_end = multiprocessing.Pipe()
    main = Link(main_end, trusted_peer=False)
    document = Link(document_end, trusted_peer=True)
    main.start()
    document.start()
    with pytest.raises(CallFailed) as nobody:
        await main.call("anything")
    assert nobody.value.kind == "internal"
    main.answer = lambda _name, _args: asyncio.get_running_loop().create_future()  # an answer that never comes
    with pytest.raises(TimeoutError):
        await asyncio.to_thread(document.call_blocking, "slow", 0.05)
    main.close()
    with pytest.raises(LinkClosed):
        await asyncio.to_thread(document.call_blocking, "gone", 5)
    document.close()


@run
async def test_an_answer_that_fails_is_an_internal_error_and_an_answer_after_the_close_is_dropped():
    def answer(name, _args):
        raise RuntimeError("a bug")

    main_end, document_end = multiprocessing.Pipe()
    main = Link(main_end, trusted_peer=False)
    document = Link(document_end, trusted_peer=True, answer=answer)
    main.start()
    document.start()
    with pytest.raises(CallFailed) as failed:
        await main.call("anything")
    assert (failed.value.kind, failed.value.code) == ("internal", "internal")
    assert json.loads(json.dumps(encode_text("plain"))) == {"text": "plain"}
    main.close()
    document.close()
