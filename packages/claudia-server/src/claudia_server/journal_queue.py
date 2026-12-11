"""The journal is written off the event loop (PERF-02, D2010 to D2015).

Every change of an open document is one journal record. The store seals it on the loop (the keys never leave the
process) and hands the bytes to the document's :class:`JournalQueue`. A thread of the hub's journal pool takes the queue
when it has bytes, writes everything queued, ``fsync``\\ s once and reports how far the journal is durable; records that
arrive meanwhile form the next batch. There is no timer (D2011).

Words: a queue's **position** is one more for every record queued and never resets (not the journal's own sequence
number, which packing starts again); the **durable mark** is the highest position that is on disk. The hub holds every
frame that carries content until the mark reaches it (the gate, ``hub.py``, D2010, D2012).

**Inline mode.** Without a pool, or when the record is queued outside a running event loop (most tests, a store used on
its own, ``Hub.sweep``), the record is written and synced at once, as before, the way ``hub.py`` and
``heavy_dispatch.py`` fall back without a loop. A failed inline write raises, so the change did not happen.

**Barriers** (D2015): a step that reads, swaps or replaces the journal file first calls :meth:`JournalQueue.drain`.

**Turns** (D1969): a step that rewrites the document's file and its journal (packing, the renewal of keys) runs as a
*turn* of the queue, :meth:`JournalQueue.in_turn`: on the queue's writing thread, after every record queued before it,
while the records queued after it wait. Inline (see above) it runs where it is asked for, as the queue's only writer.

**A failed sync** (D2013) fails its batch and everything queued after it: the store cuts the journal back to what was
durable, the queue refuses every later record (:class:`NotSaved`) and tells its listeners, and the hub evicts the
document.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import threading
from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any, Protocol

log = logging.getLogger(__name__)

JOURNAL_THREADS = 4
"""Threads of a hub's journal pool, shared by every document it holds (D2011; to be measured on the owner's disks)."""
BOUND_RECORDS = 64
"""Records of one document that may wait for their sync before a writing request is refused (D2014, soft)."""
BOUND_BYTES = 4 * 1024 * 1024
"""Bytes of one document that may wait for their sync before a writing request is refused (D2014, soft)."""


class NotSaved(OSError):
    """The document's journal could not be written: this change, and every change since the last durable one, did not
    happen on disk."""


class JournalSink(Protocol):
    """Where a queue writes: the store of one document."""

    def write_synced(self, frames: Sequence[Any]) -> None:
        """Write the records and return when they are on disk (one ``fsync``)."""

    def drop_unsynced(self) -> None:
        """A write failed: cut the journal back to the end of the last batch that was synced."""


class _Turn:
    """A job run in its turn, and the future that has its answer."""

    def __init__(self, job: Callable[[], Any]):
        self.job = job
        self.future: Future = Future()

    def run(self) -> None:
        if not self.future.set_running_or_notify_cancel():
            return
        try:
            self.future.set_result(self.job())
        except BaseException as error:  # the caller hears of it through the future
            self.future.set_exception(error)

    def refuse(self) -> None:
        if self.future.set_running_or_notify_cancel():
            self.future.set_exception(NotSaved("the journal of this document could not be written"))


def journal_threads() -> ThreadPoolExecutor:
    """The pool a hub writes its documents' journals with; its threads start with the first batch."""
    return ThreadPoolExecutor(max_workers=JOURNAL_THREADS, thread_name_prefix="claudia-journal")


class JournalQueue:
    """The ordered queue of one document's journal records (see the module text)."""

    def __init__(self, sink: JournalSink):
        self._sink = sink
        self._threads: ThreadPoolExecutor | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._state = threading.Condition()
        self._waiting: list[tuple[int, Any, int] | _Turn] = []  # records (position, record, size), turns; in order
        self._writing = False
        self._failed = False
        self._pending_bytes = 0
        self._durable = 0  # under ``_state``: the durable mark as the writing thread knows it
        self.position = 0
        """How many records were queued, ever (changed under the queue's lock, by whoever queues)."""
        self._on_durable: list[Callable[[int], None]] = []
        self._on_failure: list[Callable[[], None]] = []

    # -- set up by the hub -----------------------------------------------------------------
    def write_with(self, threads: ThreadPoolExecutor) -> None:
        """Write batches on ``threads`` from now on, whenever a record is queued inside a running event loop."""
        self._threads = threads

    def on_durable(self, listener: Callable[[int], None]) -> None:
        """Call ``listener(mark)`` on the loop each time the durable mark moves."""
        self._on_durable.append(listener)

    def on_failure(self, listener: Callable[[], None]) -> None:
        """Call ``listener()`` on the loop once, when a sync has failed."""
        self._on_failure.append(listener)

    # -- the store ---------------------------------------------------------------------------
    def submit(self, frame: Any, size: int | None = None) -> None:
        """Queue one record for the sink, of ``size`` bytes (``len(frame)`` if not given). Inline (see the module text)
        it is on disk when this returns, or this raises. :class:`NotSaved` once a sync has failed."""
        loop = self._running_loop()
        if loop is None:
            self._write_inline(frame)
            return
        with self._state:
            self._refuse_if_failed()
            self.position += 1
            size = len(frame) if size is None else size
            self._waiting.append((self.position, frame, size))
            self._pending_bytes += size
            if self._writing:
                return
            self._writing = True
        self._loop = loop
        self._start_batches()

    def in_turn(self, job: Callable[[], Any]) -> Future:
        """Run ``job`` in its turn (see the module text) and return the future of its answer; what it raises is in the
        future too. Inline the future is done when this returns. :class:`NotSaved` once a sync has failed, here or
        (for a turn that waited behind the failed sync) in the future."""
        turn = _Turn(job)
        loop = self._running_loop()
        if loop is None:
            self._run_inline(turn)
            return turn.future
        with self._state:
            self._refuse_if_failed()
            self._waiting.append(turn)
            if self._writing:
                return turn.future
            self._writing = True
        self._loop = loop
        self._start_batches()
        return turn.future

    def drain(self) -> None:
        """Return when every record queued so far is on disk (a barrier, D2015). :class:`NotSaved` if a sync failed."""
        with self._state:
            self._state.wait_for(lambda: not self._writing)
            self._refuse_if_failed()

    def over_bound(self) -> bool:
        """Is more waiting than the soft bound (D2014)? An empty queue is never over it."""
        with self._state:
            records = self.position - self._durable
            return records > BOUND_RECORDS or self._pending_bytes > BOUND_BYTES

    # -- inside --------------------------------------------------------------------------------
    def _running_loop(self) -> asyncio.AbstractEventLoop | None:
        if self._threads is None:
            return None
        try:
            return asyncio.get_running_loop()
        except RuntimeError:
            return None

    def _refuse_if_failed(self) -> None:
        if self._failed:
            raise NotSaved("the journal of this document could not be written")

    def _run_inline(self, turn: _Turn) -> None:
        """Run a turn here and now, as the queue's only writer (as :meth:`_write_inline`)."""
        with self._state:
            self._state.wait_for(lambda: not self._writing)
            self._refuse_if_failed()
            self._writing = True
        try:
            turn.run()
        finally:
            with self._state:
                self._writing = more = bool(self._waiting)
                self._state.notify_all()
            if more:
                self._start_batches()

    def _write_inline(self, frame: Any) -> None:
        """Write one record here and now, as the queue's only writer: after what a loop queued before it, and before
        what a loop queues while it is written (that waits, then goes to the pool)."""
        with self._state:
            self._state.wait_for(lambda: not self._writing)
            self._refuse_if_failed()
            self._writing = True
            self.position += 1
            mark = self.position
        try:
            self._sink.write_synced([frame])
        except BaseException:
            self._cut_back()
            raise
        finally:
            with self._state:
                self._durable = mark  # on disk, or cut back and refused: nothing of it is still to come
                self._writing = more = bool(self._waiting)
                self._state.notify_all()
            self._tell_durable_soon(mark)
            if more:
                self._start_batches()

    def _start_batches(self) -> None:
        """Let the pool write what is waiting (the caller made itself the writer)."""
        try:
            self._threads.submit(self._write_batches)  # type: ignore[union-attr]  # (only once a loop queued)
        except RuntimeError:  # the pool is stopped (the server is stopping): write here, never leave it waiting
            self._write_batches()

    def _write_batches(self) -> None:
        """On a thread of the pool: write what is waiting, one sync per batch, until nothing is; a turn ends a batch
        and runs before the records after it."""
        while True:
            with self._state:
                if not self._waiting:
                    self._writing = False
                    self._state.notify_all()
                    return
                first = self._waiting[0]
                if isinstance(first, _Turn):
                    del self._waiting[0]
                else:
                    cut = next((i for i, w in enumerate(self._waiting) if isinstance(w, _Turn)), len(self._waiting))
                    batch: list[tuple[int, Any, int]] = self._waiting[:cut]  # type: ignore[assignment]  # records only
                    del self._waiting[:cut]
            if isinstance(first, _Turn):
                first.run()
                continue
            try:
                self._sink.write_synced([frame for _, frame, _ in batch])
            except BaseException:
                self._fail()
                return
            mark = batch[-1][0]
            with self._state:
                self._durable = mark
                self._pending_bytes -= sum(size for _, _, size in batch)
                self._state.notify_all()
            self._post(self._tell_durable, mark)

    def _fail(self) -> None:
        log.exception("a journal sync failed; the changes since the last durable one were not saved")
        self._cut_back()
        with self._state:
            self._failed = True
            turns = [w for w in self._waiting if isinstance(w, _Turn)]
            self._waiting.clear()
            self._writing = False
            self._state.notify_all()
        for turn in turns:  # a turn behind the failed sync would write after changes that never happened
            turn.refuse()
        self._post(self._tell_failure)

    def _cut_back(self) -> None:
        try:
            self._sink.drop_unsynced()
        except Exception:
            log.exception("the journal could not be cut back to its last durable record")

    def _post(self, callback: Callable, *args) -> None:
        """Run ``callback`` on the loop the records came from, unless that loop is gone (shutdown)."""
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        with contextlib.suppress(RuntimeError):  # closed between the look and the call
            loop.call_soon_threadsafe(callback, *args)

    def _tell_durable_soon(self, mark: int) -> None:
        """Tell the listeners on their loop's thread, if a loop is running elsewhere; else (no loop at all) here."""
        loop = self._loop
        if loop is not None and loop.is_running():
            self._post(self._tell_durable, mark)
        else:
            self._tell_durable(mark)

    def _tell_durable(self, mark: int) -> None:
        for listener in list(self._on_durable):
            listener(mark)

    def _tell_failure(self) -> None:
        for listener in list(self._on_failure):
            listener()
