"""The supervisor of document processes (E3.15 S4, #708, D1886): a document whose process dies comes back when its
windows connect again; after three deaths in five minutes it is held closed, also across a restart of the server, until
an administrator opens it again."""

import json
import os
import signal
import time

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from claudia_server.cli import make_plan
from claudia_server.protocol import HELD_CLOSE, RESTARTED_CLOSE
from claudia_server.supervisor import HELD_FILE, Supervisor

PASSWORD = "Correct-Horse-9"
DEADLINE = 20


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


# ------------------------------------------------------------------------------------------------- the counting
def test_three_deaths_within_five_minutes_hold_a_document_closed():
    clock = Clock()
    supervisor = Supervisor(None, clock=clock)
    assert not supervisor.died("computes", "budget", "signal SIGSEGV")
    clock.now += 100
    assert not supervisor.died("computes", "budget", "signal SIGSEGV")
    assert not supervisor.died("computes", "other", "signal SIGSEGV")  # each document counts its own
    clock.now += 100
    assert supervisor.died("computes", "budget", "signal SIGKILL")
    assert supervisor.is_held("computes", "budget") and not supervisor.is_held("computes", "other")
    (held,) = supervisor.held()
    assert (held.app, held.doc_id, held.last_end) == ("computes", "budget", "signal SIGKILL")


def test_deaths_further_apart_than_five_minutes_do_not_add_up():
    clock = Clock()
    supervisor = Supervisor(None, clock=clock)
    for _ in range(5):
        assert not supervisor.died("computes", "budget", "exit code 1")
        clock.now += 151  # the third death always finds only one other within 300 s
    assert supervisor.held() == []


def test_being_held_closed_is_kept_on_disk_and_opening_again_forgets_the_deaths(tmp_path):
    clock = Clock()
    supervisor = Supervisor(tmp_path, clock=clock)
    for _ in range(3):
        supervisor.died("composes", "plan", "signal SIGABRT")
    assert json.loads((tmp_path / HELD_FILE).read_text())["held"][0]["doc_id"] == "plan"
    after_a_restart = Supervisor(tmp_path, clock=clock)
    assert after_a_restart.is_held("composes", "plan")
    assert after_a_restart.reopen("composes", "plan", "admin")
    assert not after_a_restart.reopen("composes", "plan", "admin")  # it is not held any more
    assert not after_a_restart.died("composes", "plan", "signal SIGABRT")  # its deaths start again from none
    assert not Supervisor(tmp_path).is_held("composes", "plan")


def test_a_damaged_file_holds_no_document_closed(tmp_path):
    (tmp_path / HELD_FILE).parent.mkdir()
    (tmp_path / HELD_FILE).write_text("{not json")
    assert Supervisor(tmp_path).held() == []


# ------------------------------------------------------------------------------------------------ a whole server
def make(tmp_path):
    state = tmp_path / "state"
    return make_plan(
        ["--no-tls", "--state-dir", str(state), "--document-processes", "--plain-dir", str(tmp_path / "documents")]
    )


def server(tmp_path):
    return TestClient(make(tmp_path).app)


def hello(create=False):
    return {"id": 1, "method": "hello", "params": {"user": "ann", "password": PASSWORD, "create": create}}


def request(ws, method, params=None, request_id=2):
    ws.send_json({"id": request_id, "method": method, "params": params or {}})
    while True:
        frame = ws.receive_json()
        if frame.get("id") == request_id:
            return frame


def process_of(client, app, doc_id):
    return client.app.state.suite.module(app).processes.running(app, doc_id)


def closed_with(ws):
    with pytest.raises(WebSocketDisconnect) as closed:
        while True:
            ws.receive_json()
    return closed.value.code


def kill_with_open_window(client, doc_id, how=signal.SIGKILL):
    with client.websocket_connect(f"/api/composes/docs/{doc_id}/ws") as ws:
        ws.send_json(hello())
        assert ws.receive_json()["ok"]
        os.kill(process_of(client, "composes", doc_id).process.pid, how)
        return closed_with(ws)


def admin_session(client, tmp_path):
    """Become the server's first administrator, with the setup code it wrote to its state folder (D1370)."""
    from claudia_server.setup_code import read_code

    body = {"name": "root", "password": PASSWORD, "code": str(read_code(tmp_path / "state"))}
    answer = client.post("/api/admin/setup", json=body)
    assert answer.status_code == 200
    client.headers["Authorization"] = f"Bearer {answer.json()['token']}"


@pytest.mark.must_not_break("E3.15")
def test_a_window_on_a_document_whose_process_dies_is_told_to_connect_again_and_finds_it_back(tmp_path):
    with server(tmp_path) as client:
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
            assert request(ws, "chat", {"text": "kept"})["ok"]
            os.kill(process_of(client, "composes", "plan").process.pid, signal.SIGSEGV)
            assert closed_with(ws) == RESTARTED_CLOSE
        with client.websocket_connect("/api/composes/docs/plan/ws") as again:  # what the apps do on 4512
            again.send_json(hello())
            assert again.receive_json()["ok"]
            assert "kept" in str(request(again, "chat_log"))


def test_an_end_the_server_asked_for_is_no_death(tmp_path):
    with server(tmp_path) as client:
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
        running = process_of(client, "composes", "plan")
        client.app.state.suite.module("composes").processes.most_open = 1
        with client.websocket_connect("/api/composes/docs/other/ws") as ws:  # makes room: "plan" is unloaded
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
        assert running.ended.done() and not running.died


@pytest.mark.must_not_break("E3.15")
def test_after_three_deaths_in_five_minutes_the_document_is_held_closed_until_an_administrator_opens_it(tmp_path):
    with server(tmp_path) as client:
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
        for _ in range(3):
            assert kill_with_open_window(client, "plan") == RESTARTED_CLOSE
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello())
            refused = ws.receive_json()
            assert refused["error"]["code"] == "held"
            assert "administrator" in refused["error"]["message"]
            assert closed_with(ws) == HELD_CLOSE
        admin_session(client, tmp_path)
        (held,) = client.get("/api/admin/documents/held").json()["held"]
        assert (held["app"], held["id"], held["last_end"]) == ("composes", "plan", "signal SIGKILL")
        assert client.post("/api/admin/documents/held/composes/nothing/reopen").status_code == 404
        assert client.post("/api/admin/documents/held/composes/plan/reopen").status_code == 204
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello())
            assert ws.receive_json()["ok"]


def test_a_document_held_closed_stays_closed_when_the_server_starts_again(tmp_path):
    first = make(tmp_path)
    with TestClient(first.app) as client:
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
        for _ in range(3):
            kill_with_open_window(client, "plan")
    first.close()  # lets go of the folder
    with server(tmp_path) as client, client.websocket_connect("/api/composes/docs/plan/ws") as ws:
        ws.send_json(hello())
        assert ws.receive_json()["error"]["code"] == "held"


def test_a_server_of_one_process_holds_no_document_closed(tmp_path):
    plan = make_plan(["--no-tls", "--state-dir", str(tmp_path / "state"), "--in-process-documents"])
    with TestClient(plan.app) as client:
        admin_session(client, tmp_path)
        assert client.get("/api/admin/documents/held").json() == {"held": []}
        assert client.post("/api/admin/documents/held/composes/plan/reopen").status_code == 404


def until(condition):
    deadline = time.monotonic() + DEADLINE
    while not condition():
        assert time.monotonic() < deadline, "not in time"
        time.sleep(0.01)


def test_a_process_that_dies_while_a_person_comes_in_is_a_death_and_the_hello_is_told_to_come_again(
    tmp_path, monkeypatch
):
    """A document whose journal crashes every replay: each hello is told to connect again, and the third death holds
    it closed, so that the apps stop trying."""
    from claudia_server.document_host import RunningDocument

    started = RunningDocument.start

    def start_and_die(self, plan):
        started(self, plan)
        os.kill(self.process.pid, signal.SIGKILL)

    with server(tmp_path) as client:
        monkeypatch.setattr(RunningDocument, "start", start_and_die)
        for code in ("restarted", "restarted", "held"):
            with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
                ws.send_json(hello(create=True))
                assert ws.receive_json()["error"]["code"] == code
                assert closed_with(ws) == (RESTARTED_CLOSE if code == "restarted" else HELD_CLOSE)
        monkeypatch.setattr(RunningDocument, "start", started)
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["error"]["code"] == "held"
