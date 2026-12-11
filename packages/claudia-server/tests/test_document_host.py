"""A server whose open documents each run in a process of their own (E3.15 S3, #707, D1880, D1888): the command line's
switch, and the server as a client sees it over real WebSockets, which must be what it was in one process."""

import multiprocessing
import os
import time

import process_tools
import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from test_server_formats import made

from claudia_server.cli import UsageError, make_plan
from claudia_server.document_host import ProcessHost
from claudia_server.protocol import PROTOCOL_VERSION, RESTARTED_CLOSE

PASSWORD = "Correct-Horse-9"
DEADLINE = 20


def server(tmp_path, *args):
    """A server of document processes, as ``python -m claudia_server`` starts one (its socket and lifespan by
    ``TestClient``)."""
    state = tmp_path / "state"
    plan = make_plan(["--no-tls", "--state-dir", str(state), "--document-processes", *args])
    return TestClient(plan.app)


def hello(user="ann", password=PASSWORD, create=False, **extra):
    return {
        "id": 1,
        "method": "hello",
        "params": {"protocol": PROTOCOL_VERSION, "user": user, "password": password, "create": create, **extra},
    }


def request(ws, method, params=None, request_id=2):
    ws.send_json({"id": request_id, "method": method, "params": params or {}})
    while True:
        frame = ws.receive_json()
        if frame.get("id") == request_id:
            return frame


def process_of(client, app, doc_id):
    return client.app.state.suite.module(app).processes.running(app, doc_id)


@pytest.fixture(params=["--plain-dir", "--dir"])
def store(request, tmp_path):
    return [request.param, str(tmp_path / "documents")]


@pytest.mark.must_not_break("E3.15")
def test_a_document_is_made_used_and_entered_again_as_in_one_process(tmp_path, store):
    """The key risk of document processes: a client sees a server that behaves differently (making, requests, a wrong
    password, logging in again)."""
    with server(tmp_path, *store) as client:
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            welcome = ws.receive_json()
            assert welcome["ok"] and welcome["result"]["created"] is True
            assert welcome["result"]["user"] == "ann" and welcome["result"]["role"] == "owner"
            assert request(ws, "ping")["ok"]
            running = process_of(client, "composes", "plan")
            assert running.process.pid != os.getpid()
            listed = client.get("/api/docs").json()["documents"]
            assert [(d["id"], d["app"], d["online"]) for d in listed] == [("plan", "composes", 1)]
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(password="Wrong-Horse-9"))
            refused = ws.receive_json()
            assert refused["error"]["code"] == "unauthorized"
            with pytest.raises(WebSocketDisconnect) as closed:
                ws.receive_json()
            assert closed.value.code == 4401
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello())
            again = ws.receive_json()
            assert again["ok"] and again["result"]["created"] is False


def test_two_documents_run_in_two_processes_and_a_window_on_each_sees_only_its_own(tmp_path):
    with (
        server(tmp_path, "--plain-dir", str(tmp_path / "documents")) as client,
        client.websocket_connect("/api/composes/docs/one/ws") as first,
        client.websocket_connect("/api/computes/docs/two/ws") as second,
    ):
        first.send_json(hello(create=True))
        second.send_json(hello(create=True))
        assert first.receive_json()["ok"] and second.receive_json()["ok"]
        one, two = process_of(client, "composes", "one"), process_of(client, "computes", "two")
        assert one.process.pid != two.process.pid
        assert request(first, "ping")["ok"] and request(second, "ping")["ok"]


def test_a_document_whose_process_dies_takes_no_other_with_it(tmp_path):
    """The point of it all (D1880): the next login starts a new process for the one that died."""
    with server(tmp_path, "--plain-dir", str(tmp_path / "documents")) as client:
        with (
            client.websocket_connect("/api/composes/docs/one/ws") as first,
            client.websocket_connect("/api/composes/docs/two/ws") as second,
        ):
            first.send_json(hello(create=True))
            second.send_json(hello(create=True))
            assert first.receive_json()["ok"] and second.receive_json()["ok"]
            assert request(first, "chat", {"text": "kept"})["ok"]
            dying = process_of(client, "composes", "one")
            process_tools.kill(dying.process.pid)
            with pytest.raises(WebSocketDisconnect) as closed:
                while True:
                    first.receive_json()
            assert closed.value.code == RESTARTED_CLOSE  # the apps connect again (D1886)
            assert request(second, "ping", request_id=5)["ok"]
        deadline = time.monotonic() + DEADLINE
        while process_of(client, "composes", "one") is not None and time.monotonic() < deadline:
            time.sleep(0.01)
        with client.websocket_connect("/api/composes/docs/one/ws") as again:
            again.send_json(hello())
            assert again.receive_json()["ok"]
            assert "kept" in str(request(again, "chat_log"))  # acknowledged, so in its journal (D2012)


def test_a_file_brought_by_a_person_becomes_a_document_in_its_process(tmp_path):
    with server(tmp_path, "--plain-dir", str(tmp_path / "documents")) as client:
        token = client.post(
            "/api/uploads", content=made("xlsx"), headers={"x-claudia-name": "Budget 2026.xlsx"}
        ).json()["upload"]
        with client.websocket_connect("/api/computes/docs/budget/ws") as ws:
            ws.send_json(hello(create=True, upload=token))
            welcome = ws.receive_json()
            assert welcome["ok"], welcome
            assert welcome["result"]["imported"]["format"] == "xlsx"
        assert client.app.state.gateway.uploads.peek(token) is None  # let go of once the document was made


def test_a_document_made_in_its_process_counts_against_the_servers_most_documents(tmp_path):
    with server(tmp_path, "--plain-dir", str(tmp_path / "documents"), "--max-documents", "1") as client:
        with client.websocket_connect("/api/composes/docs/one/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
        with client.websocket_connect("/api/computes/docs/two/ws") as ws:
            ws.send_json(hello(create=True))
            refused = ws.receive_json()
            assert refused["error"]["code"] == "unavailable"


def test_the_main_process_has_no_hub_of_a_document(tmp_path):
    with server(tmp_path, "--plain-dir", str(tmp_path / "documents")) as client:
        suite = client.app.state.suite
        assert all(isinstance(module, ProcessHost) for module in suite)
        assert client.app.state.hub is None
        with pytest.raises(RuntimeError, match="process of its own"):
            suite.hub_in_this_process


def test_document_processes_need_a_folder_and_say_how_they_start(tmp_path):
    with pytest.raises(UsageError, match="--dir or --plain-dir"):
        make_plan(["--no-tls", "--state-dir", str(tmp_path), "--document-processes"])
    plan = make_plan(["--no-tls", "--state-dir", str(tmp_path), "--document-processes", "--plain-dir", str(tmp_path)])
    assert any(line.startswith("document processes: one per open document") for line in plan.banner)
    one = make_plan(
        ["--no-tls", "--state-dir", str(tmp_path), "--in-process-documents", "--plain-dir", str(tmp_path / "b")]
    )
    assert not any(line.startswith("document processes") for line in one.banner)


def test_a_server_with_a_folder_runs_document_processes_unless_told_otherwise(tmp_path):
    """Since the supervisor (S4 of #708, D1891): a server that keeps its documents in a folder gives each open one a
    process of its own; a server of documents in memory keeps one process."""
    folder = make_plan(["--no-tls", "--state-dir", str(tmp_path), "--plain-dir", str(tmp_path / "a")])
    assert any(line.startswith("document processes") for line in folder.banner)
    folder.close()
    memory = make_plan(["--no-tls", "--state-dir", str(tmp_path)])
    assert not any(line.startswith("document processes") for line in memory.banner)


# --------------------------------------------------------------------------------------- the most open at once
def enter_and_leave(client, app, doc_id):
    with client.websocket_connect(f"/api/{app}/docs/{doc_id}/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        assert request(ws, "ping")["ok"]


def until(condition):
    deadline = time.monotonic() + DEADLINE
    while not condition():
        assert time.monotonic() < deadline, "not in time"
        time.sleep(0.01)


@pytest.mark.must_not_break("E3.15")
def test_past_the_most_open_documents_the_idle_one_unused_longest_is_unloaded_first(tmp_path):
    """The key risk of the limit (D1888): a server full of open documents refuses the next one while some of them
    sit unused, or unloads one somebody is in."""
    with server(tmp_path, "--plain-dir", str(tmp_path / "documents"), "--most-open-documents", "2") as client:
        enter_and_leave(client, "composes", "first")
        enter_and_leave(client, "composes", "second")
        with client.websocket_connect("/api/composes/docs/second/ws") as busy:
            busy.send_json(hello())
            assert busy.receive_json()["ok"]
            enter_and_leave(client, "computes", "third")  # "first" is idle and unused longest: it makes room
            assert process_of(client, "composes", "first") is None
            assert process_of(client, "composes", "second") is not None
            assert request(busy, "ping", request_id=9)["ok"]
        enter_and_leave(client, "composes", "first")  # and opens again, from its file
        assert process_of(client, "computes", "third") is None  # unused longest now, second was just used


def test_when_every_open_document_is_in_use_the_next_is_refused_for_now(tmp_path):
    with (
        server(tmp_path, "--plain-dir", str(tmp_path / "documents"), "--most-open-documents", "1") as client,
        client.websocket_connect("/api/composes/docs/first/ws") as busy,
    ):
        busy.send_json(hello(create=True))
        assert busy.receive_json()["ok"]
        with client.websocket_connect("/api/composes/docs/second/ws") as ws:
            ws.send_json(hello(create=True))
            refused = ws.receive_json()
            assert refused["error"]["code"] == "unavailable"
            with pytest.raises(WebSocketDisconnect) as closed:
                ws.receive_json()
            assert closed.value.code == 1013


def test_the_most_open_documents_is_a_setting_of_its_own(tmp_path):
    from claudia_server.server_settings import ServerSettings

    settings = ServerSettings(max_documents=1000)
    assert settings.most_open_documents == 50
    settings.most_open_documents = 7
    assert ServerSettings.load(settings.dump()).most_open_documents == 7
    assert ServerSettings.load({"max_documents": 3}).most_open_documents == 50  # saved before it existed
    with server(tmp_path, "--plain-dir", str(tmp_path / "documents")) as client:
        suite = client.app.state.suite
        assert suite.most_open_documents == 50
        suite.most_open_documents = 3
        assert suite.module("composes").processes.most_open == 3
    with pytest.raises(UsageError, match="at least 1"):
        make_plan(
            [
                "--no-tls",
                "--state-dir",
                str(tmp_path),
                "--document-processes",
                "--plain-dir",
                str(tmp_path),
                "--most-open-documents",
                "0",
            ]
        )


def test_a_document_nobody_uses_is_unloaded_and_its_process_ends(tmp_path):
    from claudia_composes import TextModel
    from claudia_server import create_app
    from claudia_server.apps.registry import methods_for
    from claudia_server.document_host import DocumentProcesses
    from claudia_server.document_plan import PLAIN, DocumentPlan, model_spec
    from claudia_server.filestore import FileDirectory, FileProvider
    from claudia_server.hub import Hub
    from claudia_server.suite import Suite

    folder = tmp_path / "documents"
    processes = DocumentProcesses([model_spec(TextModel)])
    plan = DocumentPlan("composes", model_spec(TextModel), PLAIN, folder, idle_unload=0.05, sweep_interval=0.02)
    store = Hub(FileProvider(folder, TextModel), methods=methods_for(TextModel))
    host = ProcessHost(store, FileDirectory(folder), processes=processes, plan=plan)
    with TestClient(create_app(Suite([host]), allowed_hosts={"testserver", "localhost"})) as client:
        enter_and_leave(client, "composes", "plan")
        until(lambda: processes.running("composes", "plan") is None and processes.count == 0)
        assert [d["online"] for d in client.get("/api/docs").json()["documents"]] == [0]
        enter_and_leave(client, "composes", "plan")  # a new process opens it from its file


# ------------------------------------------------------------------------------------------ the warm spare (D1890)
def spawning_server(tmp_path, processes):
    from claudia_composes import TextModel
    from claudia_server import create_app
    from claudia_server.apps.registry import methods_for
    from claudia_server.document_plan import PLAIN, DocumentPlan, model_spec
    from claudia_server.filestore import FileDirectory, FileProvider
    from claudia_server.hub import Hub
    from claudia_server.suite import Suite

    folder = tmp_path / "documents"
    plan = DocumentPlan("composes", model_spec(TextModel), PLAIN, folder)
    store = Hub(FileProvider(folder, TextModel), methods=methods_for(TextModel))
    host = ProcessHost(store, FileDirectory(folder), processes=processes, plan=plan)
    return TestClient(create_app(Suite([host]), allowed_hosts={"testserver", "localhost"}))


@pytest.mark.skipif("forkserver" not in multiprocessing.get_all_start_methods(), reason="Windows has no forkserver")
def test_where_document_processes_are_forked_no_spare_is_kept():
    from claudia_server.document_host import DocumentProcesses
    from claudia_server.document_process import FORKSERVER, SPAWN
    from claudia_server.suite import APP_MODELS

    assert DocumentProcesses(APP_MODELS.values(), method=FORKSERVER).keeps_spare is False
    assert DocumentProcesses(APP_MODELS.values(), method=SPAWN).keeps_spare is True


@pytest.mark.must_not_break("E3.15")
def test_where_document_processes_are_spawned_the_next_document_takes_over_the_spare(tmp_path):
    """The key risk of the warm spare (D1890): a Windows server's first person waits for a process to start from
    nothing, or a spare is left behind when the server stops. Run here by spawning, as Windows does."""
    from claudia_composes import TextModel
    from claudia_server.document_host import DocumentProcesses
    from claudia_server.document_plan import model_spec
    from claudia_server.document_process import SPAWN

    processes = DocumentProcesses([model_spec(TextModel)], method=SPAWN)
    with spawning_server(tmp_path, processes) as client:
        until(lambda: processes._spare is not None and processes._spare.done())
        spare, _ = processes._spare.result()
        enter_and_leave(client, "composes", "plan")
        assert process_of(client, "composes", "plan").process.pid == spare.pid
        until(lambda: processes._spare is not None and processes._spare.done())
        behind, _ = processes._spare.result()
        assert behind.pid != spare.pid and behind.is_alive()
    until(lambda: not spare.is_alive() and not behind.is_alive())


# ------------------------------------------------------------------- what the settings pages change reaches them
def test_a_change_on_the_settings_pages_reaches_every_open_document_before_its_answer(tmp_path):
    """The key risk of a document process's copy of the server's own (D1893): it goes stale. Found by the browser
    specs: a server's name taken away on the settings pages was still in an open document's history line."""
    with server(tmp_path, "--plain-dir", str(tmp_path / "documents")) as client:
        code = (tmp_path / "state" / "admin" / "setup-code").read_text().strip()
        body = {"name": "tobi", "password": "Admin-Horse-99", "code": code}
        token = client.post("/api/admin/setup", json=body).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert (
            client.put("/api/admin/settings/name", headers=headers, json={"name": "Studio server"}).status_code == 200
        )
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello(create=True))
            assert ws.receive_json()["ok"]
            running = process_of(client, "composes", "plan")
            told = []
            tell = running.tell
            running.tell = lambda op, **data: (told.append((op, data)), tell(op, **data))
            assert client.put("/api/admin/settings/name", headers=headers, json={"name": " "}).status_code == 200
            shared = [data["shared"] for op, data in told if op == "shared"]
            assert shared and shared[-1].server_name == "this server"  # as the history line says it
            told.clear()
            assert client.get("/api/admin/settings", headers=headers).status_code == 200
            assert [op for op, _ in told if op != "beat"] == []  # reading sends nothing (the watchdog beats on)


def test_an_idle_document_that_does_not_end_to_make_room_is_stopped_after_a_while(tmp_path, monkeypatch):
    """A stuck idle document must not hold up every document that wants to open (S5, #709, round 2 Q2): making room
    waits ``END_WAIT`` for it to end, then stops it."""
    from claudia_server import document_host

    monkeypatch.setattr(document_host, "END_WAIT", 1.0)
    with server(tmp_path, "--plain-dir", str(tmp_path / "documents"), "--most-open-documents", "1") as client:
        enter_and_leave(client, "composes", "first")
        stuck = process_of(client, "composes", "first").process
        process_tools.stop(stuck.pid)  # reads nothing, answers nothing
        try:
            started = time.monotonic()
            enter_and_leave(client, "composes", "second")
            assert time.monotonic() - started < DEADLINE / 2
            assert process_of(client, "composes", "first") is None
        finally:
            if stuck.is_alive():
                process_tools.kill(stuck.pid)


def test_where_document_processes_are_required_a_server_in_one_process_does_not_start(tmp_path, monkeypatch):
    """The browser tests prove the path the products run (D1965): ``./run-e2e.sh`` sets
    ``CLAUDIA_REQUIRE_DOCUMENT_PROCESSES=1``, and every server started under it, by a Python helper or a Node script,
    must run its documents in processes of their own or not start at all."""
    monkeypatch.setenv("CLAUDIA_REQUIRE_DOCUMENT_PROCESSES", "1")
    state = ["--no-tls", "--state-dir", str(tmp_path / "state")]
    with pytest.raises(UsageError, match="processes of their own"):
        make_plan(state)  # documents in memory
    with pytest.raises(UsageError, match="processes of their own"):
        make_plan([*state, "--plain-dir", str(tmp_path / "a"), "--in-process-documents"])
    plan = make_plan([*state, "--plain-dir", str(tmp_path / "b")])
    assert isinstance(plan.app.state.suite.first, ProcessHost)
    plan.close()
