"""What S5 must never break (E3.15 S5, #709, round 1 Q10), over real sockets with document processes: a heavy formula
runs in its document's worker while the people in that document go on editing, and a worker that dies takes only its
own job with it."""

import os
import signal
import time

import pytest
from starlette.testclient import TestClient

from claudia_server import suite
from claudia_server.cli import make_plan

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
    return {"id": 1, "method": "hello", "params": {"user": "ann", "password": PASSWORD, "create": create}}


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


def worker_of(client, doc_id):
    """The pids of the document's worker: grandchildren of its document process (whose child is the forkserver the
    worker is forked from), found in /proc."""
    running = client.app.state.suite.module("computes").processes.running("computes", doc_id)
    parent = running.process.pid
    children = {}
    for entry in os.listdir("/proc"):
        if entry.isdigit():
            try:
                with open(f"/proc/{entry}/stat") as stat:
                    children.setdefault(int(stat.read().rsplit(")", 1)[1].split()[1]), []).append(int(entry))
            except OSError:
                continue
    return [grand for child in children.get(parent, []) for grand in children.get(child, [])]


@pytest.mark.must_not_break("E3.15")
@pytest.mark.skipif(not os.path.isdir("/proc"), reason="finds processes in /proc")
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
@pytest.mark.skipif(not os.path.isdir("/proc"), reason="kills a worker found in /proc")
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
            os.kill(pid, signal.SIGKILL)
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
