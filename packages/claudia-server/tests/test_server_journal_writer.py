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
from list_app import list_methods
from starlette.testclient import TestClient
from test_server_app import Peer

from claudia_core.testing import Insert, ListModel
from claudia_document_file import KdfParams
from claudia_server import sealed as sealed_module
from claudia_server.ai import Ai, Call
from claudia_server.ai_mode import ACT
from claudia_server.app import _Live, create_app
from claudia_server.apps.computes.standin import ScriptedEngine
from claudia_server.auth import Account, Credentials, ScryptDirectory
from claudia_server.filestore import FileProvider
from claudia_server.hub import Hub
from claudia_server.journal_queue import BOUND_BYTES, BOUND_RECORDS, JournalQueue, NotSaved, journal_threads
from claudia_server.protocol import NOT_SAVED_CLOSE, Effect, RequestError
from claudia_server.sealed import SealedDocuments, SealedStore
from claudia_server.wire import done

ANN = Account("ann", "owner")
BEN = Account("ben", "editor")
DEADLINE = 5.0


def insert(value, index=0):
    return {"index": index, "value": value}


class Client:
    """A connected person on a running loop: requests are sent without waiting, answers are awaited."""

    def __init__(self, hosted, account):
        self.frames: list[dict] = []
        self.closed_with: int | None = None
        self.connection = hosted.connect(
            account, lambda text: self.frames.append(json.loads(text)), hang_up=self._hang_up
        )
        self._next = 0

    def _hang_up(self, code):
        self.closed_with = code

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
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        writer = Client(await hub.open("slow", create=True), ANN)
        asker = Client(await hub.open("quick", create=True), ANN)
        monkeypatch.setattr(os, "fsync", slow)
        loop = asyncio.get_running_loop()
        started = time.perf_counter()
        loop.call_soon(writer.send, "insert", insert(5))
        loop.call_soon(asker.send, "ping")
        await asker.answer(1)
        latency = time.perf_counter() - started
        assert latency < 0.020, f"the ping took {latency * 1000:.1f} ms"
        assert (await writer.answer(1))["ok"]
        await hub.stop()

    asyncio.run(scenario())


# --- 2., 3. the gate --------------------------------------------------------------------------------------------------


@pytest.mark.must_not_break("E3.15")
def test_the_authors_answer_waits_for_the_sync(tmp_path, latch):
    """The key risk of writing the journal off the event loop (E3.15, PERF-02): an edit is acknowledged before it is
    durable, so a crash loses an edit its author was told was made (D106, D2010)."""

    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        ann = Client(await hub.open("plan", create=True), ANN)
        latch.arm()
        ann.send("insert", insert(5))
        await latch.holding()
        await settle()
        assert ann.answered(1) is None, "answered before the edit was on disk"
        latch.go.set()
        assert (await ann.answer(1))["ok"]
        await hub.stop()

    asyncio.run(scenario())


def test_the_others_hear_of_an_edit_after_its_sync_in_order_and_presence_at_once(tmp_path, latch):
    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        hosted = await hub.open("plan", create=True)
        ann, ben = Client(hosted, ANN), Client(hosted, BEN)
        latch.arm()
        ann.send("insert", insert(5))
        await latch.holding()
        ann.send("insert", insert(6))
        ann.send("presence", {"regions": []})
        await settle()
        assert [f["event"] for f in ben.frames] == ["ephemeral"], "only the presence has reached Ben"
        latch.go.set()
        await ann.answer(3)
        assert [f["data"]["revision"] for f in ben.frames if f.get("event") == "command"] == ["main:1", "main:2"]
        await hub.stop()

    asyncio.run(scenario())


# --- 4. one sync per batch --------------------------------------------------------------------------------------------


def test_edits_queued_during_one_sync_are_written_with_the_next_one(tmp_path, latch):
    """Five edits: the first starts a sync, the four sent while it runs share the second."""

    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        ann = Client(await hub.open("plan", create=True), ANN)
        latch.arm()
        ann.send("insert", insert(1))
        await latch.holding()
        for value in (2, 3, 4, 5):
            ann.send("insert", insert(value))
        latch.go.set()
        assert all([(await ann.answer(n))["ok"] for n in range(1, 6)])
        assert latch.calls == 2
        await hub.stop()

    asyncio.run(scenario())


# --- 5. reads and the welcome wait for what they show -----------------------------------------------------------------


def test_a_read_waits_for_the_edit_before_it_and_does_not_wait_without_one(tmp_path, latch):
    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        hosted = await hub.open("plan", create=True)
        ann, ben = Client(hosted, ANN), Client(hosted, BEN)
        latch.arm()
        ann.send("insert", insert(5))
        await latch.holding()
        asked = ben.send("ping")
        await settle()
        assert ben.answered(asked) is None, "Ben would see a revision that is not on disk"
        latch.go.set()
        assert (await ben.answer(asked))["result"]["revision"] == "main:1"
        again = ben.send("ping")
        assert ben.answered(again) is not None, "nothing pending: answered at once"
        await hub.stop()

    asyncio.run(scenario())


def test_a_window_that_opens_while_an_edit_is_not_on_disk_is_welcomed_after_it(tmp_path, latch):
    hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
    with TestClient(create_app(hub, ScryptDirectory(cost=2**4))) as client:
        windows = [Peer(client, create=True)]
        welcomed = threading.Event()
        opening = threading.Thread(target=lambda: (windows.append(Peer(client)), welcomed.set()))
        try:
            latch.arm()
            windows[0].socket.send_text(json.dumps({"id": 2, "method": "insert", "params": insert(5)}))
            assert latch.entered.wait(DEADLINE)
            opening.start()
            early = welcomed.wait(0.2)  # must not happen: a welcome that tells a revision not on disk
            latch.go.set()
            opening.join(DEADLINE)
            assert not early, "welcomed before the edit was on disk"
            assert windows[1].hello["result"]["revision"] == "main:1"
        finally:
            latch.go.set()
            for peer in windows:
                peer.close()


# --- 6. a removed person is still told --------------------------------------------------------------------------------

CHEAP = KdfParams(iterations=1, memory_kib=64, lanes=1)
OWNER, OWNER_PW = "Annabelle", "Correct-Horse-9"
EDITOR, EDITOR_PW = "Bertram", "Battery-Staple-7"


async def sealed_world(tmp_path, idle_unload=120.0, **options):
    """A hub over a sealed store with one document, its owner and an editor."""
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP, **options)
    store.add_user("plan", OWNER, OWNER_PW, "owner")
    hub = Hub(store, methods=list_methods, directory=store, idle_unload=idle_unload)
    hosted = await hub.open("plan", create=True)
    store.add_user("plan", EDITOR, EDITOR_PW, "editor")
    return store, hub, hosted


def kinds(client, kind):
    return [f for f in client.frames if f.get("event") == "ephemeral" and f["data"]["kind"] == kind]


def test_a_person_removed_while_an_edit_waits_for_its_sync_is_still_told(tmp_path):
    async def scenario():
        _, hub, hosted = await sealed_world(tmp_path)
        owner, editor = Client(hosted, Account(OWNER, "owner")), Client(hosted, Account(EDITOR, "editor"))
        owner.send("insert", insert(5))
        removal = owner.send("remove_person", {"name": EDITOR})
        assert not kinds(editor, "person_removed"), "held: the edit before it is not reported durable yet"
        assert editor.connection.removed
        assert (await owner.answer(removal))["ok"]
        assert kinds(editor, "person_removed"), "a held person_removed reaches the person it removed"
        await hub.stop()

    asyncio.run(scenario())


# --- 7. a failed sync -------------------------------------------------------------------------------------------------


class FailsOnce:
    """An ``fsync`` that fails the next time it is called, once it is armed, and works again after that."""

    def __init__(self, monkeypatch):
        self._real = os.fsync
        self._armed = False
        monkeypatch.setattr(os, "fsync", self)

    def arm(self):
        self._armed = True

    def __call__(self, fd):
        if self._armed:
            self._armed = False
            raise OSError("the disk is full")
        self._real(fd)


def test_a_failed_sync_tells_the_author_closes_the_windows_and_evicts_the_document(tmp_path, monkeypatch):
    disk = FailsOnce(monkeypatch)
    packed = []
    real_pack = sealed_module.pack_journal
    monkeypatch.setattr(sealed_module, "pack_journal", lambda *a, **k: (packed.append(1), real_pack(*a, **k))[1])

    async def scenario():
        _, hub, hosted = await sealed_world(tmp_path)
        owner, editor = Client(hosted, Account(OWNER, "owner")), Client(hosted, Account(EDITOR, "editor"))
        assert (await owner.answer(owner.send("insert", insert(5))))["ok"]
        editor.frames.clear()
        disk.arm()
        lost = await owner.answer(owner.send("insert", insert(6)))
        assert not lost["ok"] and lost["error"]["code"] == "not_saved"
        assert not [f for f in editor.frames if f.get("event") == "command"], "nobody else hears of it"
        assert not [f for f in editor.frames if "id" in f], "nor is anybody else told"
        assert owner.closed_with == editor.closed_with == NOT_SAVED_CLOSE
        assert not hub.is_loaded("plan")
        assert packed == [], "evicted without packing: the document in memory was ahead of the disk"
        await hub.stop()

    asyncio.run(scenario())
    again = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
    assert again.verify("plan", Credentials(OWNER, OWNER_PW)) is not None
    assert again.open("plan").model.items == [5], "the batch that was not synced does not come back"


def test_the_ai_does_not_fall_over_when_what_it_says_cannot_be_saved(tmp_path, monkeypatch):
    disk = FailsOnce(monkeypatch)

    async def scenario():
        _, hub, hosted = await sealed_world(tmp_path)
        ai = Ai(ScriptedEngine(), pause=0)
        ai.attach(hosted)
        owner = Client(hosted, Account(OWNER, "owner"))
        disk.arm()
        assert (await owner.answer(owner.send("chat", {"text": "hello"})))["error"]["code"] == "not_saved"
        ai._say(OWNER, "an answer the disk cannot keep")  # the edit is not saved; the ai goes on
        await hub.stop()

    asyncio.run(scenario())


# --- 8. the bound -----------------------------------------------------------------------------------------------------


def test_a_writing_request_over_the_bound_is_refused_before_it_is_handled_and_only_in_its_document(tmp_path, latch):
    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        busy_doc = await hub.open("busy", create=True)
        busy, calm = Client(busy_doc, ANN), Client(await hub.open("calm", create=True), ANN)
        latch.arm()
        busy.send("insert", insert(0))
        await latch.holding()
        for value in range(1, BOUND_RECORDS):
            busy.send("insert", insert(value))
        at_the_bound = busy.send("insert", insert(BOUND_RECORDS))  # 64 wait: at the bound, not over it
        refused = busy.send("insert", insert(99))
        assert 99 not in busy_doc.document.model.items, "refused before it was handled"
        asked = busy.send("ping")
        elsewhere = calm.send("insert", insert(7))
        latch.go.set()
        assert (await busy.answer(at_the_bound))["ok"]
        answer = await busy.answer(refused)
        assert answer["error"]["code"] == "busy" and "try again" in answer["error"]["message"]
        assert (await busy.answer(asked))["ok"], "a request that writes nothing is not refused"
        assert (await calm.answer(elsewhere))["ok"], "another document is not held up"
        assert busy.send("insert", insert(100)) and (await busy.answer(busy._next))["ok"], "admitted again once written"
        await hub.stop()

    asyncio.run(scenario())


@pytest.mark.must_not_break("E11.11")
def test_the_ais_write_over_the_bound_is_refused_before_it_is_handled_as_a_persons_is(tmp_path, latch):
    """AR-28: the ai built its own request context and skipped the check of the bound (D2014), so its edits went on
    piling up behind a journal that could not keep up."""

    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        hosted = await hub.open("busy", create=True)
        person = Client(hosted, ANN)
        ai = Ai(ScriptedEngine(), pause=0, allowed_methods=("insert",))
        ai.attach(hosted)
        latch.arm()
        person.send("insert", insert(0))
        await latch.holding()
        for value in range(1, BOUND_RECORDS + 1):
            person.send("insert", insert(value))
        with pytest.raises(RequestError) as refused:
            ai._call("insert", insert(99))
        assert refused.value.code == "busy"
        assert 99 not in hosted.document.model.items, "refused before it was handled"
        latch.go.set()
        await person.answer(person._next)
        await hub.stop()

    asyncio.run(scenario())


@pytest.mark.must_not_break("E11.12")
def test_over_the_bound_every_request_that_writes_the_journal_is_refused_and_a_persons_own_is_not(tmp_path, latch):
    """D2026: the bound is checked by what a request does, not by whether it needs a role that may write. A change of
    role renews the keys and rewrites the journal (D1969), so it waits as an edit does; a person's own note does not
    touch the journal and goes through."""
    table = list_methods.extended()
    jotted = []

    def jot(ctx, *, text):
        """Keep `text` for the person asking only."""
        jotted.append(text)
        return {"ok": True}

    table.method("jot", "text:str", write=True, effect=Effect.PRIVATE)(jot)

    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=table)
        ann = Client(await hub.open("busy", create=True), ANN)
        latch.arm()
        ann.send("insert", insert(0))
        await latch.holding()
        for value in range(1, BOUND_RECORDS + 1):
            ann.send("insert", insert(value))
        role = ann.send("change_role", {"name": "ben", "role": "viewer"})
        own = ann.send("jot", {"text": "later"})
        latch.go.set()
        assert (await ann.answer(role))["error"]["code"] == "busy", "a change of role writes the journal"
        assert (await ann.answer(own))["ok"] and jotted == ["later"], "a person's own things do not wait"
        await hub.stop()

    asyncio.run(scenario())


def test_an_empty_queue_admits_a_record_larger_than_the_bound(tmp_path, latch):
    table = list_methods.extended()

    def insert_large(ctx, *, index, value):
        """Put `value`, however large, in front of the item at `index` (`insert` takes whole numbers only)."""
        return done(ctx, Insert(index, value), None)

    table.method("insert_large", "index:int value:any", write=True, effect=Effect.COMMAND)(insert_large)

    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=table)
        ann = Client(await hub.open("plan", create=True), ANN)
        latch.arm()
        large = ann.send("insert_large", insert("x" * (BOUND_BYTES + 1)))  # one record may be up to 16 MiB
        await latch.holding()
        after = ann.send("insert", insert(1))
        latch.go.set()
        assert (await ann.answer(large))["ok"]
        assert (await ann.answer(after))["error"]["code"] == "busy", "the large record alone is over the bound"
        await hub.stop()

    asyncio.run(scenario())


# --- 9. barriers ------------------------------------------------------------------------------------------------------


def seen(document):
    """What an acknowledged edit leaves: the revision the document is at and its content."""
    return document.revision, list(document.model.items)


def redact_latest(owner, hosted):
    latest = hosted.document.log.steps_of(hosted.document.branch)[-1].rev.to_data()
    owner.send("redact", {"revisions": [latest], "dependents": []})  # writes the journal anew


def renew_keys(owner, _hosted):
    owner.send("change_role", {"name": EDITOR, "role": "viewer"})  # renews the keys and replaces the journal
    owner.send("change_role", {"name": EDITOR, "role": "editor"})


def nothing_more(_owner, _hosted):
    """Packing alone (every third change)."""


@pytest.mark.parametrize("barrier", [nothing_more, redact_latest, renew_keys])
def test_barriers_drain_first_and_every_acknowledged_edit_survives(tmp_path, monkeypatch, barrier):
    """With ``pack_every=3`` and a slow sync, so that a barrier always finds records waiting: positions never go back,
    no edit is told before its record is synced, and the document opens again with everything that was answered.
    One barrier mixed in per run: a redaction or a renewal writes the journal anew from memory and would hide what an
    earlier barrier lost."""
    synced = []  # how many records each sync that returned held
    queued_at: dict[str, int] = {}  # revision -> the position of its record
    real_write, real_append = SealedStore.write_synced, SealedStore.append_entry

    def slow_and_counted(self, frames):
        time.sleep(0.02)  # work: a disk that needs a moment, so that records wait at every barrier
        real_write(self, frames)
        synced.append(len(frames))

    def noted(self, entry):
        real_append(self, entry)
        queued_at[entry.rev.to_data()] = self.queue.position

    monkeypatch.setattr(SealedStore, "write_synced", slow_and_counted)
    monkeypatch.setattr(SealedStore, "append_entry", noted)
    told_early = []

    def watch(client):
        """Every revision a frame tells of must be on disk when the frame is sent."""

        def told(text):
            frame = json.loads(text)
            client.frames.append(frame)
            revision = frame.get("data", {}).get("revision") or (frame.get("result") or {}).get("revision")
            if queued_at.get(revision, 0) > sum(synced):
                told_early.append(frame)

        client.connection._send = told

    async def scenario():
        _, hub, hosted = await sealed_world(tmp_path, pack_every=3)
        owner, editor = Client(hosted, Account(OWNER, "owner")), Client(hosted, Account(EDITOR, "editor"))
        watch(owner)
        watch(editor)
        positions, values = [hosted.journal_position()], iter(range(1, 100))
        for _ in range(3):  # each barrier meets a record that waits for its sync
            for _ in range(4):
                owner.send("insert", insert(next(values)))  # the third packs
            barrier(owner, hosted)
            positions.append(hosted.journal_position())
        for request_id in range(1, owner._next + 1):
            assert (await owner.answer(request_id))["ok"], owner.answered(request_id)
        assert positions == sorted(positions), "a position never goes back, whatever the journal file went through"
        assert told_early == []
        expected = seen(hosted.document)
        await hub.stop()
        return expected

    expected = asyncio.run(scenario())
    again = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
    assert again.verify("plan", Credentials(OWNER, OWNER_PW)) is not None
    assert seen(again.open("plan")) == expected


def test_the_plain_store_writes_what_is_queued_before_a_redaction_writes_its_journal_anew(tmp_path, monkeypatch):
    real = os.fsync

    def slow(fd):
        time.sleep(0.02)  # work: a disk that needs a moment, so that a record waits for the redaction
        real(fd)

    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        hosted = await hub.open("plan", create=True)
        ann = Client(hosted, ANN)
        monkeypatch.setattr(os, "fsync", slow)
        ann.send("insert", insert(1))
        ann.send("insert", insert(2))
        redact_latest(ann, hosted)
        assert (await ann.answer(3))["ok"]
        expected = seen(hosted.document)
        await hub.stop()
        return expected

    expected = asyncio.run(scenario())
    assert seen(FileProvider(tmp_path, ListModel).open("plan")) == expected


def test_a_document_whose_only_edit_still_waits_for_its_sync_is_not_taken_for_empty(tmp_path, monkeypatch):
    """Removing the only person of an empty document deletes it (a creation that failed); one with an edit, even an
    edit not on disk yet, is kept."""
    real = SealedStore.write_synced

    def slow(self, frames):
        time.sleep(0.02)  # work: a disk that needs a moment before anything is written
        real(self, frames)

    async def scenario():
        store, hub, hosted = await sealed_world(tmp_path)
        store.remove_user("plan", EDITOR)
        monkeypatch.setattr(SealedStore, "write_synced", slow)
        Client(hosted, Account(OWNER, "owner")).send("insert", insert(5))
        with pytest.raises(ValueError):
            store.remove_user("plan", OWNER)
        await hub.stop()

    asyncio.run(scenario())
    assert (tmp_path / "docs" / "plan.claudia").exists()


# --- 10. shutdown -----------------------------------------------------------------------------------------------------


def test_stopping_the_server_writes_every_queue_and_leaves_no_thread(tmp_path, monkeypatch):
    real = os.fsync
    thread_errors = []
    monkeypatch.setattr(threading, "excepthook", thread_errors.append)

    def slow(fd):
        time.sleep(0.01)  # work: a disk that needs a moment, so that the stop finds records waiting
        real(fd)

    async def scenario():
        loop_errors = []
        asyncio.get_running_loop().set_exception_handler(lambda _loop, context: loop_errors.append(context))
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        documents = {name: await hub.open(name, create=True) for name in ("one", "two")}
        monkeypatch.setattr(os, "fsync", slow)
        for hosted in documents.values():
            ann = Client(hosted, ANN)
            for value in range(5):
                ann.send("insert", insert(value))
        expected = {name: seen(hosted.document) for name, hosted in documents.items()}
        await hub.stop()
        assert loop_errors == []
        return expected

    others = set(threading.enumerate())  # the idle pools of hubs that earlier tests never stopped
    expected = asyncio.run(scenario())
    assert not [t for t in set(threading.enumerate()) - others if t.name.startswith("claudia-journal")]
    assert thread_errors == [], "no callback reached a closed loop"
    provider = FileProvider(tmp_path, ListModel)
    assert {name: seen(provider.open(name)) for name in expected} == expected


# --- 11. inline mode --------------------------------------------------------------------------------------------------
# The existing synchronous tests of the server are its proof. What they do not reach: a failed write, inline.


def plain_document(tmp_path):
    provider = FileProvider(tmp_path, ListModel)
    return provider.create("plan"), lambda: provider.open("plan")


def sealed_document(tmp_path):
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
    store.add_user("plan", OWNER, OWNER_PW, "owner")
    document = store.create("plan")

    def reopen():
        again = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
        assert again.verify("plan", Credentials(OWNER, OWNER_PW)) is not None
        return again.open("plan")

    return document, reopen


@pytest.mark.parametrize("make", [plain_document, sealed_document])
def test_without_a_loop_a_failed_write_raises_the_change_did_not_happen_and_the_next_one_is_kept(
    tmp_path, monkeypatch, make
):
    document, reopen = make(tmp_path)
    disk = FailsOnce(monkeypatch)
    document.execute(Insert(0, 1), author=OWNER)
    disk.arm()
    with pytest.raises(OSError, match="disk is full"):
        document.post_chat(OWNER, "the message that was not saved")
    assert document.chat == []
    document.execute(Insert(0, 3), author=OWNER)
    again = reopen()
    assert seen(again) == seen(document)
    assert again.chat == [], "written but not synced, it would come back after a restart"


def test_a_record_queued_after_the_pool_stopped_is_written_where_it_was_made(tmp_path):
    """A window still open while the server stops may send one more edit: the stopped pool cannot take it, so it is
    written at once, and nothing is left waiting for a batch that never runs."""

    async def scenario():
        stopped = journal_threads()
        stopped.shutdown()
        document = FileProvider(tmp_path, ListModel).create("plan")
        document.store.queue.write_with(stopped)
        document.execute(Insert(0, 1), author=OWNER)
        document.store.queue.drain()
        return seen(document)

    expected = asyncio.run(scenario())
    assert seen(FileProvider(tmp_path, ListModel).open("plan")) == expected


def test_a_failure_heard_after_the_document_was_let_go_and_opened_again_leaves_the_new_one_alone(tmp_path):
    async def scenario():
        store, hub, stale = await sealed_world(tmp_path, idle_unload=0)
        await hub.housekeeping()  # let go of: nobody is in it
        assert store.verify("plan", Credentials(OWNER, OWNER_PW)) is not None
        fresh = await hub.open("plan")
        hub._lose("plan", stale)  # the old copy's failure, heard late
        owner = Client(fresh, Account(OWNER, "owner"))
        assert (await owner.answer(owner.send("insert", insert(1))))["ok"]
        assert hub.is_loaded("plan")
        await hub.stop()

    asyncio.run(scenario())


# --- found in review -------------------------------------------------------------------------------------------------


class OneWriterSink:
    """A sink that notices two writers at once, keeps what was written in order, and holds the record ``b"held"`` until
    the test lets it go."""

    def __init__(self):
        self.written: list[bytes] = []
        self.overlapped = False
        self.holding = threading.Event()
        self.go = threading.Event()
        self._active = 0
        self._lock = threading.Lock()

    def write_synced(self, frames):
        with self._lock:
            self._active += 1
            self.overlapped |= self._active > 1
        if b"held" in frames:
            self.holding.set()
            self.go.wait(DEADLINE)
        self.written += frames
        with self._lock:
            self._active -= 1

    def drop_unsynced(self):
        """Nothing to cut back: no write fails here."""


async def while_held_inline(queue, sink, during):
    """Write ``b"held"`` inline from a thread with no loop, run ``during()`` on the loop while it is held, let it go."""
    writer = threading.Thread(target=queue.submit, args=(b"held",))
    writer.start()
    give_up = time.monotonic() + DEADLINE
    while not sink.holding.is_set():
        assert time.monotonic() < give_up, "the inline write did not start"
        await asyncio.sleep(0.001)
    during()
    await asyncio.sleep(0.05)  # must not happen: a second writer starting meanwhile
    sink.go.set()
    await asyncio.to_thread(writer.join, DEADLINE)
    await asyncio.to_thread(queue.drain)


def test_an_inline_write_and_the_pool_never_write_one_journal_at_once_and_keep_the_order():
    sink, threads = OneWriterSink(), journal_threads()
    queue = JournalQueue(sink)
    queue.write_with(threads)

    async def scenario():
        await while_held_inline(queue, sink, lambda: queue.submit(b"queued"))

    asyncio.run(scenario())
    threads.shutdown()
    assert not sink.overlapped, "two threads wrote the same journal at once"
    assert sink.written == [b"held", b"queued"]


def test_the_durable_mark_is_heard_on_the_loops_thread_and_never_goes_back(tmp_path):
    async def scenario():
        hub = Hub(FileProvider(tmp_path, ListModel), methods=list_methods)
        hosted = await hub.open("plan", create=True)
        ann = Client(hosted, ANN)
        assert (await ann.answer(ann.send("insert", insert(1))))["ok"]  # the queue knows its loop now
        heard_on = []
        hosted.journal.on_durable(lambda _mark: heard_on.append(threading.current_thread()))
        await asyncio.to_thread(hosted.document.execute, Insert(0, 2), author="ann")  # inline: no loop there
        await settle()
        assert heard_on and set(heard_on) == {threading.current_thread()}, "the gate is touched on the loop only"
        hosted._durable(5)
        hosted._durable(3)  # an older mark that was posted before a newer one was heard
        assert hosted.durable_mark == 5
        await hub.stop()

    asyncio.run(scenario())


def test_a_request_handled_after_a_failed_sync_and_before_the_eviction_is_told_it_was_not_saved(
    tmp_path, monkeypatch, caplog
):
    disk = FailsOnce(monkeypatch)

    async def scenario():
        _, hub, hosted = await sealed_world(tmp_path)
        owner = Client(hosted, Account(OWNER, "owner"))
        disk.arm()
        owner.send("insert", insert(5))
        with pytest.raises(NotSaved):
            hosted.journal.drain()  # the sync has failed; the loop has not heard of it yet
        late = owner.send("insert", insert(6))
        assert not [r for r in caplog.records if r.getMessage().startswith("request failed")], "not an internal error"
        assert (await owner.answer(late))["error"]["code"] == "not_saved"
        await hub.stop()

    asyncio.run(scenario())


class GoneSocket:
    """A WebSocket whose client is gone: sending fails; closing is noted."""

    def __init__(self):
        self.closed_with = None

    async def send_text(self, _text):
        raise RuntimeError("the client is gone")

    async def close(self, code):
        self.closed_with = code


def test_a_window_whose_socket_failed_while_sending_is_still_closed_with_its_code():
    async def scenario():
        socket = GoneSocket()
        live = _Live(socket, None, 1)
        live.send("a frame the client will never get")
        live.pump = asyncio.create_task(live._pump())
        await settle()
        live._hang_up(NOT_SAVED_CLOSE)
        await asyncio.wait_for(asyncio.gather(*live.background), DEADLINE)
        assert socket.closed_with == NOT_SAVED_CLOSE

    asyncio.run(scenario())


def test_the_ai_stops_its_plan_quietly_when_its_edit_cannot_be_saved(tmp_path, monkeypatch, caplog):
    disk = FailsOnce(monkeypatch)

    async def scenario():
        _, hub, hosted = await sealed_world(tmp_path)
        ai = Ai(ScriptedEngine(), pause=0, allowed_methods={"save_checkpoint"})
        ai.attach(hosted)
        disk.arm()
        owner = Client(hosted, Account(OWNER, "owner"))
        owner.send("insert", insert(5))
        with pytest.raises(NotSaved):
            hosted.journal.drain()  # the sync failed
        stopped = ai._run(Call("save_checkpoint", {"label": "lost"}), OWNER, mode=ACT)
        assert stopped is False, "the rest of the plan is dropped"
        assert not [r for r in caplog.records if r.name == "claudia_server.ai" and r.levelname == "ERROR"]
        await hub.stop()

    asyncio.run(scenario())
