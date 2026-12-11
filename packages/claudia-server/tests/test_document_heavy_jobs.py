"""What S5 must never break (E3.15 S5, #709, round 1 Q10), over real sockets with document processes: a heavy formula
runs in its document's worker while the people in that document go on editing, and a worker that dies takes only its
own job with it."""

import sys
import time

import process_tools
import pytest
from starlette.testclient import TestClient

from claudia_server import suite
from claudia_server.cli import make_plan
from claudia_server.protocol import PROTOCOL_VERSION

PASSWORD = "Correct-Horse-9"
DEADLINE = 30


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setitem(suite.APP_MODELS, "computes", "heavy_workbook:HeavyWorkbook")
    state, documents = tmp_path / "state", tmp_path / "documents"
    plan = make_plan(["--no-tls", "--state-dir", str(state), "--plain-dir", str(documents), "--apps", "computes"])
    with TestClient(plan.app) as client:
        yield client


def hello(create=False):
    return {
        "id": 1,
        "method": "hello",
        "params": {"protocol": PROTOCOL_VERSION, "user": "ann", "password": PASSWORD, "create": create},
    }


def request(ws, method, params, request_id):
    ws.send_json({"id": request_id, "method": method, "params": params})
    return answer(ws, request_id)


def answer(ws, request_id):
    while True:
        frame = ws.receive_json()
        if frame.get("id") == request_id:
            return frame


def cells(ws, items, request_id):
    given = [{"row": row, "col": col, "input": text} for row, col, text in items]
    return request(ws, "set_cells", {"sheet": "s1", "cells": given}, request_id)


def value(ws, row, col, request_id):
    shown = request(ws, "cells", {"sheet": "s1", "row0": row, "row1": row, "col0": col, "col1": col}, request_id)
    assert shown["ok"], shown
    found = [view for r, c, view in shown["result"]["cells"] if (r, c) == (row, col)]
    return found[0].get("v") if found and found[0] else None


def until(condition):
    deadline = time.monotonic() + DEADLINE
    while not condition():
        assert time.monotonic() < deadline, "not in time"
        time.sleep(0.05)


def running_of(client, doc_id):
    return client.app.state.suite.module("computes").processes.running("computes", doc_id)


def worker_of(client, doc_id):
    """The pids of the document's worker (``process_tools.worker_of``)."""
    return process_tools.worker_of(running_of(client, doc_id))


FORKED = process_tools.FORKED


@pytest.mark.must_not_break("E3.15")
def test_a_heavy_formula_runs_in_the_documents_worker_while_its_people_go_on_editing(client, tmp_path):
    gate = tmp_path / "gate"
    with client.websocket_connect("/api/computes/docs/book/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        assert request(ws, "add_sheet", {"name": "Data"}, 2)["ok"]
        assert cells(ws, [(row, 0, str(row)) for row in range(5)], 3)["ok"]
        assert cells(ws, [(0, 1, f'=WAIT_HEAVY(A1:A5, "{gate}")+1')], 4)["ok"]
        until(lambda: worker_of(client, "book"))  # it runs in the worker now, until the gate opens
        started = time.perf_counter()
        edited = cells(ws, [(9, 9, "typed meanwhile")], 5)
        assert edited["ok"] and time.perf_counter() - started < 0.1, "an edit waited for the heavy formula"
        gate.touch()
        number = 6
        while value(ws, 0, 1, number) != 6:  # 5 cells, + 1: computed whole (D1884), landed once it was done
            number += 1
            assert number < 600, "the heavy formula's answer never landed"
            time.sleep(0.05)


@pytest.mark.must_not_break("E3.15")
def test_a_worker_killed_during_a_heavy_job_fails_only_that_job_and_the_document_goes_on(client, tmp_path):
    """SIGKILL of the document's worker while it computes (round 1 Q10): the job fails, the formula is computed again
    in a new worker, and the document goes on editing and exporting (an export answers ``internal`` when its own
    worker dies: ``test_server_export_offload.py``)."""
    gate = tmp_path / "gate"
    with client.websocket_connect("/api/computes/docs/book/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        assert request(ws, "add_sheet", {"name": "Data"}, 2)["ok"]
        assert cells(ws, [(0, 0, "1"), (0, 1, f'=WAIT_HEAVY(A1:A1, "{gate}")')], 3)["ok"]
        until(lambda: worker_of(client, "book"))  # the heavy formula holds the worker
        killed = worker_of(client, "book")
        for pid in killed:
            process_tools.kill(pid)
        until(lambda: not set(worker_of(client, "book")) & set(killed))
        gate.touch()
        assert cells(ws, [(5, 5, "still here")], 4)["ok"]  # the next change tries the formula again, in a new worker
        number = 5
        while value(ws, 0, 1, number) != 1:
            number += 1
            assert number < 600, "the heavy formula's answer never landed"
            time.sleep(0.05)
        made = request(ws, "export_office", {"format": "xlsx"}, 999)
        assert made["ok"], made


def address_space_of(pid):
    with open(f"/proc/{pid}/limits") as limits:
        [line] = [line for line in limits if line.startswith("Max address space")]
    return line.split()[3]


def parent_of(pid):
    return int(open(f"/proc/{pid}/stat").read().rpartition(")")[2].split()[1])


@pytest.mark.skipif(not FORKED, reason="only where document processes are forked from a forkserver (D1966)")
@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="reads /proc")
def test_the_main_process_forks_a_documents_worker_from_the_servers_forkserver_with_the_documents_memory_cap(
    client, tmp_path
):
    """#744, D1966: the worker is the server forkserver's child, as the document process is, not a forkserver's of
    the document's own; the main process started it and knows it; it holds the document's memory cap (D1886)."""
    gate = tmp_path / "gate"
    with client.websocket_connect("/api/computes/docs/book/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        assert request(ws, "add_sheet", {"name": "Data"}, 2)["ok"]
        assert cells(ws, [(0, 0, "1"), (0, 1, f'=WAIT_HEAVY(A1:A1, "{gate}")')], 3)["ok"]
        until(lambda: worker_of(client, "book"))
        running = running_of(client, "book")
        [worker] = worker_of(client, "book")
        assert parent_of(worker) == parent_of(running.process.pid)  # both forked by the server's forkserver
        assert process_tools.children().get(running.process.pid, []) == []  # no forkserver of its own
        until(lambda: address_space_of(worker) == str(4096 * 1024 * 1024))  # set as it starts, before its first job
        gate.touch()


@pytest.mark.must_not_break("E3.15")
def test_a_worker_running_a_job_ends_with_its_document_process(client, tmp_path):
    """#744 Q2, D1966: a document process killed while its worker runs a job that would never end takes the worker
    with it; nothing is left running that nobody would stop."""
    gate = tmp_path / "gate"  # never opened
    with client.websocket_connect("/api/computes/docs/book/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        assert request(ws, "add_sheet", {"name": "Data"}, 2)["ok"]
        assert cells(ws, [(0, 0, "1"), (0, 1, f'=WAIT_HEAVY(A1:A1, "{gate}")')], 3)["ok"]
        until(lambda: worker_of(client, "book"))
        workers = worker_of(client, "book")
        process_tools.kill(running_of(client, "book").process.pid)
        until(lambda: not any(process_tools.alive(pid) for pid in workers))


BOXER = {
    "api": 1,
    "type": "boxer",
    "version": "1.0",
    "title": "Boxer",
    "requires": [{"tool": "boxer"}],
    "params": [],
    "cli": {"argv": ["${tool.boxer}", "${input}", "${output}"], "output": "out.svg"},
}


@pytest.mark.skipif(sys.platform == "win32", reason="the fake tool is a POSIX script")
def test_a_container_in_a_presentation_of_its_own_process_is_drawn_by_its_worker(tmp_path):
    """#614, D1968: the picture of a container is made in the document's worker (here forked from the server's
    forkserver, D1966), not in the document process, and lands in the document as before."""
    import json
    import textwrap

    from claudia_server.server_settings import ServerSettings, save_settings

    state, documents = tmp_path / "state", tmp_path / "documents"
    (state / "plugins").mkdir(parents=True)
    (state / "plugins" / "boxer.json").write_text(json.dumps(BOXER))
    drawn = tmp_path / "drawn.txt"
    tool = tmp_path / "boxer"
    tool.write_text(
        f"#!{sys.executable}\n"
        + textwrap.dedent(f"""
            import os, sys
            if "--version" in sys.argv:
                print("boxer 2.5.1")
                raise SystemExit(0)
            open({str(drawn)!r}, "a").write(f"{{os.getppid()}}\\n")
            open(sys.argv[2], "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 20"></svg>')
        """)
    )
    tool.chmod(0o755)
    settings = ServerSettings(max_documents=100)
    settings.render.tools["boxer"] = str(tool)
    save_settings(state, settings)
    plan = make_plan(["--no-tls", "--state-dir", str(state), "--plain-dir", str(documents), "--apps", "creates"])
    with TestClient(plan.app) as client, client.websocket_connect("/api/creates/docs/deck/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        added = request(
            ws,
            "add_container",
            {"slide": "s1", "x": 10, "y": 10, "w": 300, "h": 120, "type": "boxer", "source": "hello"},
            2,
        )
        assert added["ok"], added
        container = added["result"]["container"]

        def drawn_in():
            listed = request(ws, "containers", {}, 3)["result"]
            return next(c for c in listed if c["id"] == container)["image"]

        until(drawn_in)
        running = client.app.state.suite.module("creates").processes.running("creates", "deck")
        [parent] = [int(line) for line in drawn.read_text().split()]
        assert parent != running.process.pid  # not the document process
        assert parent in process_tools.worker_of(running)  # its worker
