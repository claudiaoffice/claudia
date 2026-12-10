"""Packing a sealed document runs in a thread of its process, behind the queue of its writes (E3.15 S6, #615, D1969).

The pack every ``pack_every`` changes, the pack before a sealed copy and the renewal of the keys run as a *turn* of the
document's journal queue: on a thread of the journal pool, after every record queued before them, while the records
queued after them wait. Those are sealed only when they are written, so that they belong to the journal the turn left
behind. Meanwhile the document answers reads and presence; its changes are answered once they are on disk.
"""

import asyncio
import base64
import threading
import time

import pytest
from list_app import list_methods
from test_server_journal_writer import CHEAP, DEADLINE, EDITOR, OWNER, OWNER_PW, Client, insert

from claudia_core.testing import ListModel
from claudia_server import sealed as sealed_module
from claudia_server.auth import Account, Credentials
from claudia_server.hub import Hub
from claudia_server.journal_queue import JournalQueue, NotSaved, journal_threads
from claudia_server.sealed import SealedDocuments


class Sink:
    """Keeps what was written, in order, and fails the batch holding ``b"bad"``."""

    def __init__(self):
        self.written: list = []

    def write_synced(self, frames):
        if b"bad" in frames:
            raise OSError("the disk is gone")
        self.written += frames

    def drop_unsynced(self):
        pass


async def wait_for(condition, what):
    give_up = time.monotonic() + DEADLINE
    while not condition():
        assert time.monotonic() < give_up, what
        await asyncio.sleep(0.001)


# --- the queue's turns --------------------------------------------------------------------------------------------


def test_a_turn_runs_on_a_journal_thread_after_what_was_queued_and_before_what_comes_while_it_runs():
    sink, threads = Sink(), journal_threads()
    queue = JournalQueue(sink)
    queue.write_with(threads)
    go, ran_on = threading.Event(), []

    def turn():
        ran_on.append(threading.current_thread().name)
        sink.written.append("turn")
        go.wait(DEADLINE)
        return 42

    async def scenario():
        queue.submit(b"before")
        done = queue.in_turn(turn)
        await wait_for(lambda: ran_on, "the turn did not start")
        queue.submit(b"during")
        await asyncio.sleep(0.02)  # work: the record waits behind the turn
        assert sink.written == [b"before", "turn"]
        go.set()
        assert await asyncio.wrap_future(done) == 42
        await asyncio.to_thread(queue.drain)

    asyncio.run(scenario())
    threads.shutdown()
    assert ran_on[0].startswith("claudia-journal")
    assert sink.written == [b"before", "turn", b"during"]


def test_without_a_loop_a_turn_runs_at_once_where_it_was_asked_for():
    sink = Sink()
    queue = JournalQueue(sink)
    queue.submit(b"one")
    done = queue.in_turn(lambda: threading.current_thread())
    assert done.result(0) is threading.current_thread()
    assert sink.written == [b"one"]


class HeldSink(Sink):
    """A ``Sink`` whose writes wait until the test lets them go: the test, not the threads, decides what comes first."""

    def __init__(self):
        super().__init__()
        self.go = threading.Event()

    def write_synced(self, frames):
        self.go.wait(DEADLINE)
        super().write_synced(frames)


def test_a_failed_sync_fails_the_turns_that_wait_behind_it():
    """The turn is asked for while the bad batch is still being written (#902: the order is the test's, not the
    threads'), and a turn asked for after the failure is refused at once."""
    sink, threads = HeldSink(), journal_threads()
    queue = JournalQueue(sink)
    queue.write_with(threads)

    async def scenario():
        queue.submit(b"bad")
        done = queue.in_turn(lambda: "never")
        sink.go.set()
        with pytest.raises(NotSaved):
            await asyncio.wrap_future(done)
        with pytest.raises(NotSaved):
            queue.in_turn(lambda: "never")

    asyncio.run(scenario())
    threads.shutdown()


# --- the sealed store -------------------------------------------------------------------------------------------------


class Held:
    """Wraps a function of ``claudia_document_file`` as the sealed store calls it: notes the thread and holds it until
    the test lets it go."""

    def __init__(self, real):
        self.real = real
        self.threads: list[str] = []
        self.go = threading.Event()

    def __call__(self, *args, **kwargs):
        self.threads.append(threading.current_thread().name)
        self.go.wait(DEADLINE)
        return self.real(*args, **kwargs)


async def world(tmp_path, **options):
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP, **options)
    store.add_user("plan", OWNER, OWNER_PW, "owner")
    hub = Hub(store, methods=list_methods, directory=store)
    hosted = await hub.open("plan", create=True)
    store.add_user("plan", EDITOR, "Battery-Staple-7", "editor")
    return store, hub, hosted


def opened_again(tmp_path):
    again = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
    assert again.verify("plan", Credentials(OWNER, OWNER_PW)) is not None
    return list(again.open("plan").model.items)


def test_the_pack_every_few_changes_runs_in_a_journal_thread_while_the_document_goes_on_answering(
    tmp_path, monkeypatch
):
    pack = Held(sealed_module.pack_journal)
    monkeypatch.setattr(sealed_module, "pack_journal", pack)

    async def scenario():
        _, hub, hosted = await world(tmp_path, pack_every=3)
        owner, editor = Client(hosted, Account(OWNER, "owner")), Client(hosted, Account(EDITOR, "editor"))
        for value in (1, 2, 3):  # the third packs
            owner.send("insert", insert(value))
        await wait_for(lambda: pack.threads, "no pack started")
        assert (await owner.answer(3))["ok"], "the change before the pack is answered once it is on disk"
        assert (await editor.answer(editor.send("ping")))["ok"], "the document answers while it is packed"
        later = owner.send("insert", insert(4))
        await asyncio.sleep(0.02)  # work: the change waits behind the pack
        assert owner.answered(later) is None, "a change waits for the pack in front of it"
        pack.go.set()
        assert (await owner.answer(later))["ok"]
        expected = list(hosted.document.model.items)
        await hub.stop()
        return expected

    expected = asyncio.run(scenario())
    assert pack.threads[0].startswith("claudia-journal")
    assert opened_again(tmp_path) == expected, "what came during the pack is in the journal the pack left"


def test_a_sealed_copy_packs_in_a_journal_thread_and_the_loop_waits_for_none_of_it(tmp_path, monkeypatch):
    pack = Held(sealed_module.pack_journal)
    monkeypatch.setattr(sealed_module, "pack_journal", pack)

    async def scenario():
        _, hub, hosted = await world(tmp_path)
        owner, editor = Client(hosted, Account(OWNER, "owner")), Client(hosted, Account(EDITOR, "editor"))
        assert (await owner.answer(owner.send("insert", insert(7))))["ok"]
        copy = owner.send("download_claudia", {"password": OWNER_PW})
        await wait_for(lambda: pack.threads, "no pack started")
        assert (await editor.answer(editor.send("ping")))["ok"], "the document answers while its copy is made"
        pack.go.set()
        answer = await owner.answer(copy)
        await hub.stop()
        return answer

    answer = asyncio.run(scenario())
    assert answer["ok"], answer
    assert base64.b64decode(answer["result"]["data"])
    assert pack.threads[0].startswith("claudia-journal")


def test_a_renewal_of_the_keys_runs_in_a_journal_thread_and_what_comes_meanwhile_is_kept(tmp_path, monkeypatch):
    renew = Held(sealed_module.change_role)
    monkeypatch.setattr(sealed_module, "change_role", renew)

    async def scenario():
        _, hub, hosted = await world(tmp_path)
        owner, editor = Client(hosted, Account(OWNER, "owner")), Client(hosted, Account(EDITOR, "editor"))
        assert (await owner.answer(owner.send("insert", insert(1))))["ok"]
        lowered = owner.send("change_role", {"name": EDITOR, "role": "viewer"})
        await wait_for(lambda: renew.threads, "no renewal started")
        assert (await editor.answer(editor.send("ping")))["ok"], "the document answers while its keys are renewed"
        later = owner.send("insert", insert(2))
        await asyncio.sleep(0.02)  # work: the change waits behind the renewal
        assert owner.answered(later) is None
        renew.go.set()
        assert (await owner.answer(lowered))["result"]["renewed"] is True
        assert (await owner.answer(later))["ok"]
        expected = list(hosted.document.model.items)
        await hub.stop()
        return expected

    expected = asyncio.run(scenario())
    assert renew.threads[0].startswith("claudia-journal")
    assert opened_again(tmp_path) == expected, "a change sealed after the renewal opens with the new keys"
