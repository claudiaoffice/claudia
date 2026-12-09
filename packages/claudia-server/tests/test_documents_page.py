"""What the Documents page of the server settings is told (E3.15 S8.1, #892; specs/server/documents-page.feature):
what the server keeps (how many documents of each app, their size on disk, the free disk) and what runs now (each
document's process, the people in it, its memory and its deaths)."""

import os
import sys

import process_tools
import pytest
from starlette.testclient import TestClient
from test_supervisor import Clock, admin_session, hello, kill_with_open_window, process_of, server, until

from claudia_server.cli import make_plan
from claudia_server.process_memory import resident_bytes
from claudia_server.supervisor import Supervisor

LINUX = sys.platform.startswith("linux")


# ------------------------------------------------------------------------------------------------- the pieces
def test_the_supervisor_counts_a_document_s_deaths_of_the_last_five_minutes():
    clock = Clock()
    supervisor = Supervisor(None, clock=clock)
    assert supervisor.deaths("composes", "plan") == 0
    supervisor.died("composes", "plan", "signal SIGKILL")
    clock.now += 200
    supervisor.died("composes", "plan", "signal SIGKILL")
    assert supervisor.deaths("composes", "plan") == 2
    clock.now += 150  # the first is now older than five minutes
    assert supervisor.deaths("composes", "plan") == 1
    assert supervisor.deaths("composes", "other") == 0


@pytest.mark.skipif(not LINUX, reason="the memory of a process is read from /proc")
def test_the_memory_of_a_process_is_what_it_holds_now():
    assert resident_bytes([os.getpid()]) > 10 * 1024 * 1024
    assert resident_bytes([]) == 0


def test_the_memory_of_a_process_that_is_gone_is_none_of_it():
    assert resident_bytes([2**30]) in (0, None)


def test_where_memory_cannot_be_read_it_is_unknown(monkeypatch):
    monkeypatch.setattr("claudia_server.process_memory._PROC", None)
    assert resident_bytes([os.getpid()]) is None


# ------------------------------------------------------------------------------------------------ a whole server
def made(client, doc_id, app="composes"):
    with client.websocket_connect(f"/api/{app}/docs/{doc_id}/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]


def test_the_page_counts_what_the_server_keeps_by_app_with_its_size_on_disk(tmp_path):
    with server(tmp_path) as client:
        made(client, "plan")
        made(client, "notes")
        made(client, "budget", app="computes")
        admin_session(client, tmp_path)
        until(lambda: client.get("/api/admin/documents/kept").json()["documents"] == 3)
        kept = client.get("/api/admin/documents/kept").json()
    apps = {entry["app"]: entry for entry in kept["apps"]}
    assert (apps["composes"]["documents"], apps["computes"]["documents"], apps["creates"]["documents"]) == (2, 1, 0)
    assert apps["composes"]["bytes"] > 0 and apps["composes"]["modified"]
    assert apps["creates"]["bytes"] == 0 and apps["creates"]["modified"] is None
    assert kept["bytes"] == sum(entry["bytes"] for entry in kept["apps"])
    assert kept["max_documents"] >= 3
    assert 0 < kept["disk"]["free"] <= kept["disk"]["total"]
    largest = kept["largest"]
    assert {(entry["app"], entry["id"]) for entry in largest} == {
        ("composes", "plan"),
        ("composes", "notes"),
        ("computes", "budget"),
    }
    assert [entry["bytes"] for entry in largest] == sorted((entry["bytes"] for entry in largest), reverse=True)


def test_only_an_administrator_is_told(tmp_path):
    with server(tmp_path) as client:
        assert client.get("/api/admin/documents/kept").status_code == 401
        assert client.get("/api/admin/documents/in-use").status_code == 401


@pytest.mark.must_not_break("E3.15")
def test_the_page_lists_each_open_document_with_its_people_memory_and_deaths(tmp_path):
    """The key risk of S8: the page an administrator reads to find a document in trouble lists it wrongly. A document
    open in a window is running with its person in it; one whose process died and came back says so; one held closed
    is on the list of those held, with how its last process ended."""
    with server(tmp_path) as client:
        made(client, "plan")
        admin_session(client, tmp_path)
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello())
            assert ws.receive_json()["ok"]
            in_use = client.get("/api/admin/documents/in-use").json()
            assert in_use["separate"] is True
            (row,) = [r for r in in_use["documents"] if r["id"] == "plan"]
            assert (row["app"], row["state"], row["people"], row["deaths"]) == ("composes", "running", 1, 0)
            assert row["memory"] is None or row["memory"] > 0
            assert in_use["memory"] is None or in_use["memory"] >= (row["memory"] or 0)
            assert in_use["most_open"] >= 1 and in_use["held"] == []
        kill_with_open_window(client, "plan")
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello())
            assert ws.receive_json()["ok"]
            (row,) = [r for r in client.get("/api/admin/documents/in-use").json()["documents"] if r["id"] == "plan"]
            assert (row["state"], row["deaths"]) == ("running", 1)
        kill_with_open_window(client, "plan")
        kill_with_open_window(client, "plan")
        in_use = client.get("/api/admin/documents/in-use").json()
    assert [r["id"] for r in in_use["documents"]] == []
    (held,) = in_use["held"]
    assert (held["app"], held["id"], held["last_end"]) == ("composes", "plan", process_tools.KILLED)
    assert held["since"]


def test_a_document_nobody_is_in_is_idle_with_the_seconds_since_it_was_used(tmp_path):
    with server(tmp_path) as client:
        made(client, "plan")
        admin_session(client, tmp_path)
        until(lambda: process_of(client, "composes", "plan") is not None)
        (row,) = client.get("/api/admin/documents/in-use").json()["documents"]
    assert (row["id"], row["state"], row["people"]) == ("plan", "idle", 0)
    assert row["idle_seconds"] >= 0


def test_a_server_of_one_process_says_its_documents_run_in_it(tmp_path):
    plan = make_plan(["--no-tls", "--state-dir", str(tmp_path / "state"), "--in-process-documents"])
    with TestClient(plan.app) as client:
        admin_session(client, tmp_path)
        in_use = client.get("/api/admin/documents/in-use").json()
        kept = client.get("/api/admin/documents/kept").json()
    assert in_use == {"separate": False, "documents": [], "held": [], "memory": None, "most_open": in_use["most_open"]}
    assert kept["documents"] == 0 and kept["largest"] == []
    assert kept["disk"] is None and kept["bytes"] == 0  # its documents are in memory


def test_a_sealed_document_s_size_is_its_file_and_its_journal(tmp_path):
    plan = make_plan(["--no-tls", "--state-dir", str(tmp_path / "state"), "--dir", str(tmp_path / "sealed")])
    folder = tmp_path / "sealed" / "composes" / "docs"

    def on_disk():
        return sum(path.stat().st_size for path in folder.iterdir() if path.name.startswith("plan.claudia"))

    with TestClient(plan.app) as client:
        made(client, "plan")
        admin_session(client, tmp_path)
        until(
            lambda: client.get("/api/admin/documents/kept").json()["largest"]
            == [{"app": "composes", "id": "plan", "bytes": on_disk()}]
        )
        assert client.get("/api/admin/documents/kept").json()["disk"]["free"] > 0


# ------------------------------------------------------------------------------------- the AI page's AI server (S8.3)
def test_the_ai_page_reads_the_ai_server_and_starts_it_again(tmp_path):
    from claudia_server.ai_server_runner import AiServerRunner, AiServerStart

    with server(tmp_path) as client:
        admin_session(client, tmp_path)
        assert client.get("/api/admin/ai/server").json() == {"server": None}
        assert client.post("/api/admin/ai/server/start-again").status_code == 404
        desk = client.app.state.suite.first.desk
        runner = AiServerRunner(
            AiServerStart("echo", ("--model-factory", "claudia_ai.testing:echo_model"), 50, 60.0),
            health=desk.health,
            now=desk.now,
        )
        desk.install(provider="local", local=runner)
        try:
            assert client.get("/api/admin/ai/server").json()["server"]["state"] == "not_started"
            runner.held = True
            assert client.get("/api/admin/ai/server").json()["server"]["state"] == "held"
            started = client.post("/api/admin/ai/server/start-again").json()["server"]
            assert started["state"] in ("starting", "ready") and started["pid"] == runner.pid
            assert runner.loaded() is None
            assert client.get("/api/admin/ai/server").json()["server"]["state"] == "ready"
        finally:
            runner.close()
