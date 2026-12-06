"""The supervisor of document processes (E3.15 S4, #708, D1886): a document whose process dies comes back when its
windows connect again; after three deaths in five minutes it is held closed, also across a restart of the server, until
an administrator opens it again."""

import json
import os
import sys
import time

import process_tools
import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from claudia_server.cli import make_plan
from claudia_server.protocol import HELD_CLOSE, PROTOCOL_VERSION, RESTARTED_CLOSE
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
    return {
        "id": 1,
        "method": "hello",
        "params": {"protocol": PROTOCOL_VERSION, "user": "ann", "password": PASSWORD, "create": create},
    }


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


def kill_with_open_window(client, doc_id, how=process_tools.kill):
    with client.websocket_connect(f"/api/composes/docs/{doc_id}/ws") as ws:
        ws.send_json(hello())
        assert ws.receive_json()["ok"]
        how(process_of(client, "composes", doc_id).process.pid)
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
            process_tools.crash(process_of(client, "composes", "plan").process.pid)
            assert closed_with(ws) == RESTARTED_CLOSE
        with client.websocket_connect("/api/composes/docs/plan/ws") as again:  # what the apps do on 4512
            again.send_json(hello())
            assert again.receive_json()["ok"]
            assert "kept" in str(request(again, "chat_log"))


@pytest.mark.skipif(process_tools.WINDOWS, reason="copies the end of a socket pair by its file descriptor")
def test_a_process_that_dies_while_its_pipe_stays_open_is_found_dead_by_the_watchdog(tmp_path, monkeypatch):
    """A link only says the other end is gone when every copy of that end is closed. On Windows one can outlive the
    process (#746: a document killed as it started was never found dead), so the watchdog also asks the process: one
    that has ended is a death, whatever its pipe says. Here the main process keeps a copy of the document's end."""
    from claudia_server import document_process

    kept = []
    real_pipe = document_process.BaseContext.Pipe

    def pipe_keeping_a_copy(self, duplex=True):
        ours, theirs = real_pipe(self, duplex)
        kept.append(os.dup(theirs.fileno()))  # the document's end stays open in this process too
        return ours, theirs

    monkeypatch.setattr(document_process.BaseContext, "Pipe", pipe_keeping_a_copy)
    with server(tmp_path) as client, client.websocket_connect("/api/composes/docs/plan/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        process_tools.kill(process_of(client, "composes", "plan").process.pid)
        assert closed_with(ws) == RESTARTED_CLOSE
    for copy in kept:
        os.close(copy)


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
        assert (held["app"], held["id"], held["last_end"]) == ("composes", "plan", process_tools.KILLED)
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
        process_tools.kill(self.process.pid)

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


# ------------------------------------------------------------------------------------------------- the watchdog
def watched(tmp_path, *args):
    state = tmp_path / "state"
    plan = make_plan(
        [
            "--no-tls",
            "--state-dir",
            str(state),
            "--document-processes",
            "--plain-dir",
            str(tmp_path / "documents"),
            *args,
        ]
    )
    return TestClient(plan.app)


def test_how_the_documents_are_watched_is_a_setting_with_bounds(tmp_path):
    from claudia_server.cli import UsageError
    from claudia_server.server_settings import ProcessSettings, ServerSettings

    settings = ServerSettings(max_documents=10)
    assert settings.processes == ProcessSettings(5.0, 120.0, 4096)
    settings.processes = ProcessSettings(2.0, 30.0, 0)
    assert ServerSettings.load(settings.dump()).processes == ProcessSettings(2.0, 30.0, 0)
    assert ServerSettings.load({"max_documents": 3}).processes == ProcessSettings()  # saved before it existed
    for wrong in (ProcessSettings(0.5, 120, 4096), ProcessSettings(5, 5, 4096), ProcessSettings(5, 120, 100)):
        with pytest.raises(ValueError):
            wrong.checked()
    with pytest.raises(UsageError, match="longer"):
        watched(tmp_path, "--watchdog-log", "10", "--watchdog-kill", "10")
    with watched(tmp_path / "a", "--watchdog-kill", "60", "--document-memory", "0") as client:
        assert client.app.state.suite.module("composes").processes.watch == ProcessSettings(5.0, 60.0, 0)


def test_an_administrator_changes_how_the_documents_are_watched(tmp_path):
    with watched(tmp_path) as client:
        admin_session(client, tmp_path)
        answer = client.put("/api/admin/settings/processes", json={"stall_kill_seconds": 300})
        assert answer.status_code == 200
        assert answer.json()["processes"] == {"stall_log_seconds": 5.0, "stall_kill_seconds": 300, "memory_mib": 4096}
        assert client.app.state.suite.module("computes").processes.watch.stall_kill_seconds == 300
        assert client.put("/api/admin/settings/processes", json={"memory_mib": 12}).status_code == 400
        assert client.put("/api/admin/settings/processes", json={"later": 1}).status_code == 400
        assert client.get("/api/admin/settings").json()["processes"]["stall_kill_seconds"] == 300


@pytest.mark.must_not_break("E3.15")
def test_a_document_whose_loop_does_not_answer_is_logged_then_stopped_and_comes_back(tmp_path, caplog):
    with watched(tmp_path, "--watchdog-log", "1", "--watchdog-kill", "2.5") as client:
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
            assert request(ws, "chat", {"text": "kept"})["ok"]
            time.sleep(3)  # must not happen: a document that answers is stopped
            assert request(ws, "ping", request_id=3)["ok"]
            process_tools.stop(process_of(client, "composes", "plan").process.pid)  # a loop that hangs
            assert closed_with(ws) == RESTARTED_CLOSE
        assert "has not answered for" in caplog.text
        until(lambda: any("died" in record.getMessage() for record in caplog.records))  # once it is reaped
        (died,) = [record for record in caplog.records if "died" in record.getMessage()]
        assert "the watchdog" in died.getMessage()
        with client.websocket_connect("/api/composes/docs/plan/ws") as again:
            again.send_json(hello())
            assert again.receive_json()["ok"]
            assert "kept" in str(request(again, "chat_log"))


def test_a_loop_that_waits_a_while_is_logged_and_heard_again(tmp_path, caplog, monkeypatch):
    """A loop that waits for the main process (adding a font to the server, ``call_blocking``) stalls without dying."""
    import asyncio

    from claudia_server.document_host import DocumentProcesses

    answer = DocumentProcesses.answer

    async def slow(self, running, name, args):
        await asyncio.sleep(2.5)  # work: the main process takes its time to answer
        return await answer(self, running, name, args)

    monkeypatch.setattr(DocumentProcesses, "answer", slow)
    with (
        watched(tmp_path, "--watchdog-log", "1", "--watchdog-kill", "30") as client,
        client.websocket_connect("/api/composes/docs/plan/ws") as ws,
    ):
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        params = {"family": "Lato", "admin": "not-a-sign-in", "licence": "OFL"}
        assert request(ws, "add_font_to_server", params)["error"]["code"] == "unauthorized"
        until(lambda: "answers again" in caplog.text)
        assert "has not answered for" in caplog.text


def test_a_document_process_says_where_its_loop_is_stuck(monkeypatch):
    """The alarm outside the loop (``faulthandler``) is put off every second, by as long as the watchdog says."""
    import asyncio
    import faulthandler
    import multiprocessing

    from claudia_server.document_side import DocumentSide

    armed = []
    monkeypatch.setattr(faulthandler, "dump_traceback_later", lambda after, repeat: armed.append((after, repeat)))

    async def scenario():
        main_end, document_end = multiprocessing.Pipe()
        side = DocumentSide(document_end)
        alarm = asyncio.get_running_loop().create_task(side._alarm())
        await asyncio.sleep(0)
        side._message({"op": "beat", "log_after": 7})
        deadline = time.monotonic() + DEADLINE
        while armed[-1][0] != 7.0 and time.monotonic() < deadline:
            await asyncio.sleep(0.01)
        alarm.cancel()
        assert main_end.poll(1)  # it answered the beat
        main_end.close()
        document_end.close()

    asyncio.run(scenario())
    assert armed[0] == (5.0, False) and armed[-1] == (7.0, False)


# ------------------------------------------------------------------------------------------------ the memory cap
def address_space_of(pid):
    """The limit of the process's address space, from ``/proc``: bytes, or ``None`` for none."""
    from pathlib import Path

    (line,) = [line for line in Path(f"/proc/{pid}/limits").read_text().splitlines() if "address space" in line]
    soft = line.split()[3]
    return None if soft == "unlimited" else int(soft)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="only Linux holds a process to an address space")
@pytest.mark.parametrize(("memory", "held"), [(None, 4096 * 2**20), ("1024", 1024 * 2**20), ("0", None)])
def test_a_document_process_is_held_to_its_memory(tmp_path, memory, held):
    args = [] if memory is None else ["--document-memory", memory]
    own = address_space_of(os.getpid())
    with watched(tmp_path, *args) as client, client.websocket_connect("/api/computes/docs/sheet/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        assert request(ws, "ping")["ok"]
        assert address_space_of(process_of(client, "computes", "sheet").process.pid) == held
        assert address_space_of(os.getpid()) == own  # the main process is not held


def test_a_system_that_cannot_cap_memory_runs_a_document_process_as_it_is(monkeypatch):
    from claudia_server import memory_cap

    monkeypatch.setattr(memory_cap.sys, "platform", "darwin")
    assert memory_cap.cap_process(2**30) is False


def test_a_process_letting_go_of_its_document_has_its_own_time_for_it(tmp_path, caplog, monkeypatch):
    """Packing a sealed document may take longer than the watchdog's limits; the time to let go is what bounds it."""
    from claudia_server import document_host

    monkeypatch.setattr(document_host, "ENDING_TIMEOUT", 3.5)
    with watched(tmp_path, "--watchdog-log", "1", "--watchdog-kill", "2") as client:
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
        running = process_of(client, "composes", "plan")
        process_tools.stop(running.process.pid)  # stuck while it packs
        client.portal.call(lambda: running._message({"op": "letting_go"}))
        time.sleep(2.5)  # must not happen: the watchdog stops a process that is letting go
        assert not running.killed_for and process_of(client, "composes", "plan") is None
        until(lambda: running.ended.done())
        assert "longer than 3 s to let go" in running.killed_for and running.died
