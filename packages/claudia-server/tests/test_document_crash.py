"""The test of E3.15 that must not break (#708, D1880, D1886): a spreadsheet's process is killed with SIGSEGV while
edits stream in. Another document goes on answering at once, the spreadsheet's window is told to connect again (4512),
and when it does every edit the server had acknowledged is there.

Over real sockets: the server runs in uvicorn on a port of its own, as ``python -m claudia_server`` runs it, and the
client is a plain WebSocket client, as the apps are.
"""

import asyncio
import json
import socket
import threading
import time

import process_tools
import pytest
import uvicorn
import websockets

from claudia_server.cli import make_plan
from claudia_server.protocol import PROTOCOL_VERSION, RESTARTED_CLOSE

PASSWORD = "Correct-Horse-9"
EDITS = 300
KILL_AFTER = 40  # acknowledged edits before the process is killed
DEADLINE = 30


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class Running:
    """A server in uvicorn, in a thread of the test."""

    def __init__(self, tmp_path):
        self.port = free_port()
        self.plan = make_plan(
            [
                "--no-tls",
                "--port",
                str(self.port),
                "--state-dir",
                str(tmp_path / "state"),
                "--document-processes",
                "--plain-dir",
                str(tmp_path / "documents"),
            ]
        )
        self.server = uvicorn.Server(
            uvicorn.Config(self.plan.app, host="127.0.0.1", port=self.port, log_level="warning")
        )
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def __enter__(self):
        self.thread.start()
        deadline = time.monotonic() + DEADLINE
        while not self.server.started:
            assert time.monotonic() < deadline, "the server did not start"
            time.sleep(0.01)
        return self

    def __exit__(self, *_exc):
        self.server.should_exit = True
        self.thread.join(DEADLINE)
        self.plan.close()

    def url(self, app, doc_id):
        return f"ws://127.0.0.1:{self.port}/api/{app}/docs/{doc_id}/ws"

    def pid_of(self, app, doc_id):
        return self.plan.app.state.suite.module(app).processes.running(app, doc_id).process.pid


async def enter(running, app, doc_id, create=False):
    """A window on the document, as the apps open one: the hello again while the document is being started again."""
    deadline = time.monotonic() + DEADLINE
    while True:
        ws = await websockets.connect(running.url(app, doc_id), origin=f"http://127.0.0.1:{running.port}")
        params = {"user": "ann", "password": PASSWORD, "create": create, "protocol": PROTOCOL_VERSION}
        await ws.send(json.dumps({"id": 0, "method": "hello", "params": params}))
        answer = json.loads(await ws.recv())
        if answer["ok"]:
            return ws
        await ws.close()
        assert answer["error"]["code"] == "restarted" and time.monotonic() < deadline, answer
        await asyncio.sleep(0.05)  # the pace of the apps' tries


async def answer_to(ws, request_id, method, params=None):
    await ws.send(json.dumps({"id": request_id, "method": method, "params": params or {}}))
    while True:
        frame = json.loads(await ws.recv())
        if frame.get("id") == request_id:
            return frame


def edit(row):
    return {"sheet": "s1", "cells": [{"row": row, "col": 0, "input": str(row * 7)}]}


@pytest.mark.must_not_break("E3.15")
def test_a_spreadsheet_killed_during_edits_takes_no_other_document_with_it_and_keeps_every_acknowledged_edit(tmp_path):
    async def scenario(running):
        budget = await enter(running, "computes", "budget", create=True)
        other = await enter(running, "composes", "other", create=True)
        for row in range(EDITS):  # a burst, as a person pasting: the answers come back while more are sent
            await budget.send(json.dumps({"id": row + 1, "method": "set_cells", "params": edit(row)}))
        acknowledged, killed = set(), False
        try:
            while True:
                frame = json.loads(await budget.recv())
                if "id" in frame and frame["ok"]:
                    acknowledged.add(frame["id"] - 1)
                if len(acknowledged) == KILL_AFTER and not killed:
                    process_tools.crash(running.pid_of("computes", "budget"))
                    killed = True
                    asked = time.perf_counter()
                    assert (await answer_to(other, 1, "ping"))["ok"]
                    assert time.perf_counter() - asked < 0.1  # the other document did not notice
        except websockets.ConnectionClosed as closed:
            assert closed.rcvd.code == RESTARTED_CLOSE
        assert killed and KILL_AFTER <= len(acknowledged) < EDITS
        again = await enter(running, "computes", "budget")
        window = {"sheet": "s1", "row0": 0, "row1": EDITS - 1, "col0": 0, "col1": 0}
        cells = (await answer_to(again, 1, "cells", window))["result"]["cells"]
        kept = {row for row, _col, content in cells if content.get("v") == row * 7}
        assert acknowledged <= kept
        assert (await answer_to(other, 2, "ping"))["ok"]
        for ws in (again, other):
            await ws.close()

    with Running(tmp_path) as running:
        asyncio.run(scenario(running))
