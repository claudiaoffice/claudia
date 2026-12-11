"""The protocol version at the door (D2162, D2163, E3.2): a hello says which version the client speaks, and a server
refuses one it does not support, with its own close code, before it looks at the password. There is no backward
compatibility yet: a hello that names no version is refused like an old one."""

import json

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from claudia_core.testing import ListModel
from claudia_server import Hub, MemoryProvider, ScryptDirectory, create_app
from claudia_server.protocol import PROTOCOL_VERSION, core_methods

PASSWORD = "correct horse battery"


def hello(**extra):
    params = {"user": "ann", "password": PASSWORD, "create": True, "protocol": PROTOCOL_VERSION, **extra}
    return json.dumps({"id": 1, "method": "hello", "params": params})


def answer(client, **extra):
    """``"ok"`` or ``(close code, error code)``."""
    with client.websocket_connect("/api/docs/plan/ws") as ws:
        ws.send_text(hello(**extra))
        frame = ws.receive_json()
        if frame["ok"]:
            return "ok"
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_json()
        return closed.value.code, frame["error"]["code"]


@pytest.fixture
def client():
    with TestClient(create_app(Hub(MemoryProvider(ListModel)), ScryptDirectory(cost=2**4))) as client:
        yield client


def test_a_client_that_speaks_the_servers_version_comes_in(client):
    assert answer(client) == "ok"


def test_a_client_that_names_no_version_is_refused_like_an_old_one(client):
    assert answer(client, protocol=None) == (4426, "unsupported_protocol")


def test_a_version_the_server_does_not_support_is_refused_with_its_own_close_code(client):
    assert answer(client, protocol=PROTOCOL_VERSION - 1) == (4426, "unsupported_protocol")
    assert answer(client, protocol=PROTOCOL_VERSION + 1) == (4426, "unsupported_protocol")


def test_a_version_that_is_not_a_number_is_a_malformed_hello(client):
    assert answer(client, protocol="3") == (4400, "bad_request")


def test_the_description_names_the_versions_the_server_supports():
    described = core_methods.describe()
    assert described["supported"] == [PROTOCOL_VERSION]
    assert "unsupported_protocol" in described["errors"]


def test_a_refused_version_is_refused_before_the_password_and_does_not_count_as_a_wrong_try(client):
    assert answer(client) == "ok"  # the document is there, with Ann's password
    for _ in range(6):  # more than the free tries of the login throttle (D1266)
        assert answer(client, protocol=PROTOCOL_VERSION + 1, password="wrong") == (4426, "unsupported_protocol")
    assert answer(client, create=False) == "ok"
