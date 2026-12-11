"""Offloading slow or CPU-bound work off the event loop (E3.5; D37 specified this and it was not built; placed here
rather than in ``claudia-core`` by D134).

Every document on a running server is served from the same single thread (``hub.py``): ``Connection.handle`` is
synchronous and runs inside the event-loop coroutine, so anything slow in one request stalls every document that
server holds, not only the one that asked (QA review 2026-11-06, PERF-02, and the open half of D37 — "the worker
tier is not: everything runs on the event loop"). A ``WorkerPool`` runs such work in separate OS processes instead —
true parallelism, which the GIL would otherwise take back from a thread — and bridges the result into an ``await``.

Deliberately generic: this module knows nothing about cells, formulas or typesetting. It submits a function and its
arguments and returns what the function returns. ``Hub`` owns one instance per running server (D134: one process per
``--model``, not a pool shared across process boundaries) and calls :meth:`WorkerPool.stop` when the server stops.

A worker process can die outright (killed, a segfault inside a C extension) rather than raise an exception; that
breaks the ``ProcessPoolExecutor`` underneath, not just the one task. :meth:`WorkerPool.submit` replaces the broken
executor transparently on the next call, so the failure is isolated to the task that caused it — the caller sees an
ordinary exception, and every other document's work on this server, before and after it, is unaffected.

``max_waiting`` bounds how many submissions may be in flight at once, the same way ``Ai.max_waiting`` bounds
its own queue: every document this server holds shares the one pool, so without a bound a server under load would
pile up an ever-growing, invisible queue of pending work behind it rather than failing anything fast. Past the bound,
:meth:`WorkerPool.submit` raises :class:`PoolBusy` immediately, before it ever reaches the executor — never queued,
never run inline instead.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import multiprocessing
import multiprocessing.connection
import os
import pickle
import threading
from collections.abc import Callable
from concurrent.futures import Executor, ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from typing import ParamSpec, TypeVar

log = logging.getLogger(__name__)

P = ParamSpec("P")
R = TypeVar("R")

DEFAULT_WORKERS = 4
DEFAULT_MAX_WAITING = 2 * DEFAULT_WORKERS  # room for a short burst to queue past the workers actually running


class PoolBusy(RuntimeError):
    """Refused: ``max_waiting`` submissions are already in flight. Never queued, never run inline instead — the
    caller decides what to do (tell the person, or fall back to running inline itself)."""


def end_with_parent() -> None:
    """Runs in each worker process as it starts: end it as soon as the process that started it is gone, even in the
    middle of a job (E3.15 S6, #744 Q2). A worker running a job would otherwise outlive a document process that was
    killed, with nobody left to stop it at its time limit. Every start method gives a worker its parent's sentinel
    (Windows too, where a document process spawns its worker, D1964)."""
    parent = multiprocessing.parent_process()
    if parent is None or parent.sentinel is None:
        return

    def watch() -> None:
        multiprocessing.connection.wait([parent.sentinel])
        os._exit(1)

    threading.Thread(target=watch, name="claudia-end-with-parent", daemon=True).start()


def _make_pool(workers: int) -> Executor:
    return ProcessPoolExecutor(max_workers=workers, initializer=end_with_parent)


class JobFailed(Exception):
    """A job failed in a worker with an error that cannot go back as itself because it cannot be pickled (lxml's
    ``XMLSyntaxError`` holds an error log that cannot): the error's type, by its full name, and its message
    (CODE-159)."""

    def __init__(self, kind: str, message: str):
        super().__init__(kind, message)
        self.kind = kind
        self.message = message

    def __str__(self) -> str:
        return f"{self.kind}: {self.message}"


def travelling(error: BaseException) -> BaseException:
    """``error`` as it can go back from a worker: itself if it survives pickling, else a :class:`JobFailed` that names
    it. Both pools send a job's error back this way (``WorkerPool`` and ``document_worker.LinkedWorkerPool``)."""
    try:
        pickle.loads(pickle.dumps(error))
    except Exception:  # noqa: BLE001 - whatever pickling raises, the error cannot go back as itself
        kind = type(error)
        return JobFailed(f"{kind.__module__}.{kind.__qualname__}", str(error))
    return error


def run_job(fn: Callable, args: tuple, kwargs: dict):  # noqa: ANN201 - what the job returns
    """Runs in the worker process: ``fn``'s result, or its error as it can go back (:func:`travelling`). Keyword
    arguments come as a plain dict, since ``ProcessPoolExecutor.submit`` pickles the call as it is."""
    try:
        return fn(*args, **kwargs)
    except Exception as error:
        sent = travelling(error)
        if sent is error:
            raise
        raise sent from None


class WorkerPool:
    """A process pool reachable from the event loop. No process is started until the first :meth:`submit`."""

    def __init__(
        self,
        *,
        max_workers: int = DEFAULT_WORKERS,
        max_waiting: int | None = None,
        make_executor: Callable[[int], Executor] = _make_pool,
    ):
        """``make_executor(max_workers)`` makes the pool of processes, the first time and again after one broke; a
        test gives one whose crashes it can time (CODE-106)."""
        self.max_workers = max_workers
        self.max_waiting = max_waiting
        self._make_executor = make_executor
        self._executor: Executor | None = None
        self._waiting = 0

    def _ensure(self) -> Executor:
        if self._executor is None:
            self._executor = self._make_executor(self.max_workers)
        return self._executor

    async def submit(self, fn: Callable[P, R], /, *args: P.args, **kwargs: P.kwargs) -> R:
        """Run ``fn(*args, **kwargs)`` in a worker process and await its result.

        ``fn`` and everything passed to it must be importable at module level and picklable: a plain function, not a
        closure, a lambda or a bound method of something holding a lock, a socket or an open file.

        Raises :class:`PoolBusy` at once, before anything is submitted, once ``max_waiting`` other submissions are
        already in flight."""
        if self.max_waiting is not None and self._waiting >= self.max_waiting:
            raise PoolBusy(f"the worker pool already has {self._waiting} submission(s) in flight")
        executor = self._ensure()
        self._waiting += 1
        try:
            # handed over in a thread: a pool starts its processes in ``submit``, which may take a while (E3.15 S5:
            # in a document process a worker's start would hold up its loop and every person in the document)
            future = await asyncio.to_thread(executor.submit, run_job, fn, args, kwargs)
            return await asyncio.wrap_future(future)
        except BrokenProcessPool:
            log.warning("a worker process died; the pool will be replaced on the next submission")
            self._discard(executor)
            raise
        finally:
            self._waiting -= 1

    def _discard(self, executor: Executor) -> None:
        """Shut the given (broken) executor down, and clear it from ``self`` only if it is still the current one.

        Two tasks can break the same pool at once; each reaches here with its own reference to the executor that
        broke. If one of them has already been handled and a fresh pool created in the meantime, a second, slower
        handler must not null that fresh, working pool out from under it — it discards only what it was given.
        """
        executor.shutdown(wait=False, cancel_futures=True)
        if self._executor is executor:
            self._executor = None

    def kill(self) -> None:
        """Stop the worker processes now, whatever they are doing (E3.15 S5, #709): a job past its time limit, or one
        whose result nobody wants any more (a person's function cannot be interrupted from inside). What was running
        or waiting fails with ``BrokenProcessPool``; the next :meth:`submit` starts new workers."""
        executor = self._executor
        if executor is None:
            return
        if isinstance(executor, ProcessPoolExecutor):
            with contextlib.suppress(Exception):  # it may have broken already
                executor.kill_workers()
        self._discard(executor)

    def pids(self) -> list[int]:
        """The worker processes running now (none before the first :meth:`submit` and after :meth:`stop`)."""
        executor = self._executor
        processes = getattr(executor, "_processes", None) or {}
        return sorted(pid for pid, process in processes.items() if process.is_alive())

    async def stop(self) -> None:
        """Let the worker processes go. Safe to call when nothing was ever submitted, and safe to call twice."""
        executor, self._executor = self._executor, None
        if executor is not None:
            await asyncio.get_running_loop().run_in_executor(None, executor.shutdown, True)
