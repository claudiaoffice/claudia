"""The journal is written off the event loop (PERF-02, D2010 to D2015).

A document's journal records are sealed on the loop and written by a small pool of threads, one ``fsync`` per batch.
Nothing that carries an edit's content leaves the server before the edit is durable: the gate of each connection holds
such frames until the durable mark reaches them. Most tests here run a real event loop with a store whose ``fsync`` is
slow, latched or failing; the existing synchronous tests of the server are the proof of the inline mode (test 11 of
the implementation note).
"""

import asyncio
import json
import os
import threading
import time

import pytest

from claudia_core.testing import ListModel
from claudia_server.auth import Account
from claudia_server.filestore import FileProvider
from claudia_server.hub import Hub

ANN = Account("ann", "owner")
BEN = Account("ben", "editor")
DEADLINE = 5.0


def insert(value, index=0):
    return {"command": {"k": "list.Insert", "s": 1, "d": {"index": index, "value": value}}}


class Client:
    """A connected person on a running loop: requests are sent without waiting, answers are awaited."""

    def __init__(self, hosted, account):
        self.frames: list[dict] = []
        self.connection = hosted.connect(account, lambda text: self.frames.append(json.loads(text)))
        self._next = 0

    def send(self, method, params=None):
        self._next += 1
        self.connection.handle(json.dumps({"id": self._next, "method": method, "params": params}))
        return self._next

    def answered(self, request_id):
        return next((f for f in self.frames if f.get("id") == request_id), None)

    async def answer(self, request_id):
        give_up = time.monotonic() + DEADLINE
        while (frame := self.answered(request_id)) is None:
            assert time.monotonic() < give_up, f"no answer to request {request_id}"
            await asyncio.sleep(0.001)
        return frame


class Latch:
    """An ``fsync`` that waits until the test lets it go, and counts how often it was called."""

    def __init__(self):
        self.go = threading.Event()
        self.entered = threading.Event()
        self.calls = 0
        self._real = os.fsync

    def __call__(self, fd):
        self.calls += 1
        self.entered.set()
        self.go.wait(DEADLINE)
        self._real(fd)

    async def holding(self):
        """Return once a sync has started and is being held."""
        give_up = time.monotonic() + DEADLINE
        while not self.entered.is_set():
            assert time.monotonic() < give_up, "no sync started"
            await asyncio.sleep(0.001)


@pytest.fixture
def latch(monkeypatch):
    """Arm it with ``latch.arm()`` once the documents are open; it is let go at the end in any case."""
    fake = Latch()
    fake.arm = lambda: monkeypatch.setattr(os, "fsync", fake)
    yield fake
    fake.go.set()


async def settle():
    """Let the loop run the callbacks that are due (the durable mark posted by a journal thread)."""
    for _ in range(3):
        await asyncio.sleep(0)


# --- 1. the acceptance of PERF-02 ------------------------------------------------------------------------------------


def test_a_slow_disk_under_one_document_does_not_hold_up_another(tmp_path, monkeypatch):
    """With a store whose sync takes 50 ms, a ping in another document is answered in under 20 ms."""
    real = os.fsync
    never = threading.Event()

    def slow(fd):
        never.wait(0.05)  # work: a disk that takes 50 ms to sync
        real(fd)

    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel))
        writer = Client(await hub.open("slow", create=True), ANN)
        asker = Client(await hub.open("quick", create=True), ANN)
        monkeypatch.setattr(os, "fsync", slow)
        loop = asyncio.get_running_loop()
        started = time.perf_counter()
        loop.call_soon(writer.send, "apply", insert(5))
        loop.call_soon(asker.send, "ping")
        await asker.answer(1)
        latency = time.perf_counter() - started
        assert latency < 0.020, f"the ping took {latency * 1000:.1f} ms"
        assert (await writer.answer(1))["ok"]
        await hub.stop()

    asyncio.run(scenario())


# --- 2., 3. the gate ---------------------------------------------------------------------------------------------------


def test_the_authors_answer_waits_for_the_sync(tmp_path, latch):
    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel))
        ann = Client(await hub.open("plan", create=True), ANN)
        latch.arm()
        ann.send("apply", insert(5))
        await latch.holding()
        await settle()
        assert ann.answered(1) is None, "answered before the edit was on disk"
        latch.go.set()
        assert (await ann.answer(1))["ok"]
        await hub.stop()

    asyncio.run(scenario())


def test_the_others_hear_of_an_edit_after_its_sync_in_order_and_presence_at_once(tmp_path, latch):
    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel))
        hosted = await hub.open("plan", create=True)
        ann, ben = Client(hosted, ANN), Client(hosted, BEN)
        latch.arm()
        ann.send("apply", insert(5))
        await latch.holding()
        ann.send("apply", insert(6))
        ann.send("presence", {"regions": []})
        await settle()
        assert [f["event"] for f in ben.frames] == ["ephemeral"], "only the presence has reached Ben"
        latch.go.set()
        await ann.answer(3)
        assert [f["data"]["revision"] for f in ben.frames if f.get("event") == "command"] == ["main:1", "main:2"]
        await hub.stop()

    asyncio.run(scenario())
