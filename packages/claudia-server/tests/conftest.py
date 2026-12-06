import pytest
from starlette.testclient import TestClient

from claudia_core import Document, MemoryStore
from claudia_core.testing import FakeClock, ListModel
from claudia_server import hub
from claudia_server.auth import Account
from claudia_server.protocol import EVENT_DATA, MethodTable
from claudia_server.wire_shapes import misfit


@pytest.fixture(autouse=True)
def _test_client_calls_the_server_by_a_name_it_answers_to(monkeypatch):
    """A server only answers to its own names (SEC-01). Starlette's test client calls itself ``testserver``, which is
    nobody's name, so here it is ``localhost``. Tests that are about the host name pass their own ``base_url``.

    Starlette's ``websocket_connect`` calls every socket ``testserver`` whatever the ``base_url`` says, so the host of
    the client is put in the headers of a socket unless the test names one."""
    original_init, original_connect = TestClient.__init__, TestClient.websocket_connect

    def init(self, app, base_url="http://localhost", *args, **kwargs):
        original_init(self, app, base_url, *args, **kwargs)

    def websocket_connect(self, url, *args, **kwargs):
        headers = dict(kwargs.pop("headers", None) or {})
        headers.setdefault("host", self.base_url.netloc.decode())
        return original_connect(self, url, *args, headers=headers, **kwargs)

    monkeypatch.setattr(TestClient, "__init__", init)
    monkeypatch.setattr(TestClient, "websocket_connect", websocket_connect)


@pytest.fixture(autouse=True)
def _what_the_server_sends_fits_what_it_declares(monkeypatch):
    """D1960: an answer of a method that declares what it answers, and an event that declares what it carries, is
    checked against its declaration in every server test, so a declaration (and the client types made from it) cannot
    lie. A frame is checked as it is turned into text, after it was shaped for the person's role (D1261). A misfit fails
    the test that caused it, after it ran, since the server answers an exception inside a request as `internal`."""
    misfits: list[str] = []
    dispatch, as_text = MethodTable.dispatch, hub._as_text

    def dispatch_checked(self, ctx, name, params):
        result = dispatch(self, ctx, name, params)
        shape = self.answers_of(name) if isinstance(name, str) else None
        if shape is not None and (why := misfit(shape, result)):
            misfits.append(f"{name} answered what it does not declare: {why}")
        return result

    def as_text_checked(message):
        event = message.get("event")
        if event in EVENT_DATA and (why := misfit(EVENT_DATA[event], message["data"])):
            misfits.append(f"the event {event} carried what it does not declare: {why}")
        return as_text(message)

    monkeypatch.setattr(MethodTable, "dispatch", dispatch_checked)
    monkeypatch.setattr(hub, "_as_text", as_text_checked)
    yield
    assert not misfits, "\n".join(misfits)


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def doc(clock):
    return Document(ListModel(), clock=clock.time, lock_clock=clock.lock_time, store=MemoryStore())


@pytest.fixture
def ann():
    return Account("ann", "owner")


@pytest.fixture
def ben():
    return Account("ben", "editor")


@pytest.fixture
def vera():
    return Account("vera", "viewer")
