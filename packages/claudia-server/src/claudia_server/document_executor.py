"""A document's executor of heavy jobs (E3.15 S5, #709; D1882, D1883; the owner's rounds of #739).

Every open document has one: its heavy jobs (an export, an import, a heavy formula; in S6 packing, render and what-if
outcomes) run in a worker of the document's own (a :class:`~claudia_server.workers.WorkerPool` of one, room for more
later), never on the document's event loop and never in another document's worker. The executor adds what the pool
does not know about:

* **Tokens.** At most so many heavy jobs run at once on the whole server (``JobSettings.heavy_jobs``). A job takes a
  token before it is handed to the worker and gives it back when it is done; a job that finds none free is refused at
  once with :class:`~claudia_server.workers.PoolBusy` (D1882), which the callers already answer with ``busy`` or a
  later try. Where documents run in processes of their own the tokens are the main process's
  (``document_calls.LinkedTokens``); in one process they are a :class:`LocalTokens` every document shares.
* **One job at a time, in turn.** The time limit of a job's kind (``JobSettings.limits``) counts from when it starts,
  not while it waits behind another; past it the worker is stopped and the job fails with ``TimeoutError``.
* **Results by their kind (D1883).** A *snapshot* (export, import; pack in S6) is valid for the revision it was made
  at and always lands, and nothing stops it. A *view* (a heavy formula; outcomes and render in S6) lands only if what
  it read is unchanged: ``inputs`` is read when it is asked for and again when its answer comes; if they differ the
  answer is dropped (:class:`Stale`). A view request first waits ``wait_seconds`` for further changes, and of each kind
  only the newest one waits: a newer one replaces it. A change while a view runs (:meth:`DocumentExecutor.changed`)
  stops its worker when its inputs differ, since a person's function cannot be interrupted from inside; the next job
  starts a new worker.
* **An idle end.** A worker without work for ``idle_seconds`` ends; the next job starts one again.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from .server_settings import JobSettings
from .workers import PoolBusy, WorkerPool

log = logging.getLogger("claudia_server")


class Tokens(Protocol):
    """Where a document's executor gets the right to run a heavy job (D1882)."""

    async def take(self) -> bool:
        """A token, if one is free (``True``); ``False`` at once otherwise. Never waits for one to come free."""
        ...

    def give_back(self) -> None:
        """Give back a token taken before."""
        ...


class LocalTokens:
    """The tokens of a server whose documents all run in one process, or the main process's for its document
    processes: ``count`` of them, taken and given back."""

    def __init__(self, count: int):
        self.count = count
        self.taken = 0

    async def take(self) -> bool:
        """See :meth:`Tokens.take`."""
        return self.take_now()

    def take_now(self) -> bool:
        """:meth:`take`, for a caller that is not a coroutine."""
        if self.taken >= self.count:
            return False
        self.taken += 1
        return True

    def give_back(self) -> None:
        """See :meth:`Tokens.give_back`."""
        self.taken = max(0, self.taken - 1)


class HeldTokens:
    """The tokens one document process holds of the main process's (``RunningDocument``): all of them are given back
    when the process ends or dies, and a late "give back" from it changes nothing then."""

    def __init__(self, tokens: LocalTokens):
        self._tokens = tokens
        self.held = 0

    def take(self) -> bool:
        """A token for the process, if one is free."""
        if not self._tokens.take_now():
            return False
        self.held += 1
        return True

    def give_back(self) -> None:
        """The process gives one back."""
        if self.held > 0:
            self.held -= 1
            self._tokens.give_back()

    def give_all(self) -> None:
        """The process is gone: everything it held comes back."""
        while self.held:
            self.give_back()


class Stale(Exception):
    """A view's answer that does not land: what it read changed, or a newer request of its kind replaced it."""


@dataclass(eq=False)
class _View:
    kind: str
    inputs: Callable[[], object]
    seen: object
    replaced: bool = False
    worker: bool = field(default=False)  # whether it runs in the worker now

    def unchanged(self) -> bool:
        try:
            return self.inputs() == self.seen
        except Exception:  # what it read is gone (a sheet deleted, the formula changed): not unchanged
            return False


class DocumentExecutor:
    """The heavy jobs of one document (see the module docstring). ``tokens`` are the server's; ``settings`` may be
    replaced while it runs (the settings pages); ``pool`` makes the document's worker pool."""

    def __init__(
        self,
        tokens: Tokens,
        settings: JobSettings | None = None,
        *,
        pool: Callable[[], WorkerPool] = lambda: WorkerPool(max_workers=1, max_waiting=None),
    ):
        self.tokens = tokens
        self.settings = settings or JobSettings()
        self._pool = pool()
        self._turns = asyncio.Semaphore(self._pool.max_workers)  # one job per worker at a time
        self._waiting: dict[tuple[str, object], _View] = {}  # the newest request of each kind of view, while it waits
        self._views: set[_View] = set()  # the views asked for and not answered yet
        self.running = 0  # jobs in the worker now
        self._jobs = 0  # jobs asked for and not done, waiting ones included
        self._idle: asyncio.TimerHandle | None = None
        self._stopped = False

    # -- the two kinds of job -----------------------------------------------------------------------------------------
    async def snapshot(self, kind: str, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        """Run ``fn(*args, **kwargs)`` in the document's worker and return what it returns: a job whose result always
        lands (an export, an import). :class:`PoolBusy` at once without a token; ``TimeoutError`` past the time limit
        of ``kind``; ``BrokenProcessPool`` if the worker died."""
        return await self._run(kind, None, fn, args, kwargs)

    async def view(
        self,
        kind: str,
        fn: Callable[..., Any],
        /,
        *args: Any,  # noqa: ANN401
        inputs: Callable[[], object],
        of: object = None,
        **kwargs: Any,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        """Run ``fn(*args, **kwargs)`` as a view of the document: its answer, if ``inputs()`` is still what it was when
        it was asked for; :class:`Stale` otherwise, or if a newer request of ``kind`` for the same ``of`` (a formula's
        cell, say) replaced this one. The rest as :meth:`snapshot`."""
        view = _View(kind, inputs, inputs())
        slot = (kind, of)
        older = self._waiting.get(slot)
        if older is not None:
            older.replaced = True
        self._waiting[slot] = view
        self._views.add(view)
        try:
            await asyncio.sleep(self.settings.wait_seconds)  # further changes come in a burst: only the last runs
            if self._waiting.get(slot) is view:
                del self._waiting[slot]
            if view.replaced or not view.unchanged():
                raise Stale(f"a newer {kind} was asked for")
            result = await self._run(kind, view, fn, args, kwargs)
            if not view.unchanged():
                raise Stale(f"what the {kind} read has changed")
            return result
        finally:
            self._views.discard(view)
            if self._waiting.get(slot) is view:
                del self._waiting[slot]

    def changed(self) -> None:
        """Something in the document changed: a view that runs now and read something that changed is stopped, with
        its worker; one that waits is dropped when its turn comes."""
        for view in list(self._views):
            if view.worker and not view.unchanged():
                view.replaced = True
                log.info("a %s stopped: what it read has changed", view.kind)
                self._pool.kill()

    # -- running ------------------------------------------------------------------------------------------------------
    async def _run(self, kind: str, view: _View | None, fn: Callable[..., Any], args: tuple, kwargs: dict) -> Any:  # noqa: ANN401
        if self._stopped:
            raise RuntimeError("the document's executor has stopped")
        if not await self.tokens.take():
            raise PoolBusy("every heavy job the server may run at once is running")
        self._jobs += 1
        self._not_idle()
        try:
            async with self._turns:
                if view is not None and (view.replaced or not view.unchanged()):
                    raise Stale(f"what the {kind} read changed while it waited")
                self.running += 1
                if view is not None:
                    view.worker = True
                try:
                    return await self._in_worker(kind, view, fn, args, kwargs)
                finally:
                    self.running -= 1
                    if view is not None:
                        view.worker = False
        finally:
            self.tokens.give_back()
            self._jobs -= 1
            if not self._jobs:
                self._idle_later()

    async def _in_worker(self, kind: str, view: _View | None, fn: Callable[..., Any], args: tuple, kwargs: dict) -> Any:  # noqa: ANN401
        limit = self.settings.limit(kind)
        try:
            async with asyncio.timeout(limit):
                return await self._pool.submit(fn, *args, **kwargs)
        except TimeoutError:
            log.warning("a %s took longer than %g s: its worker is stopped", kind, limit)
            self._pool.kill()
            raise
        except Exception:
            if view is not None and view.replaced:
                raise Stale(f"what the {kind} read has changed") from None
            raise

    # -- the worker's life --------------------------------------------------------------------------------------------
    def worker_pids(self) -> list[int]:
        """The document's worker processes running now."""
        return self._pool.pids()

    def _not_idle(self) -> None:
        if self._idle is not None:
            self._idle.cancel()
            self._idle = None

    def _idle_later(self) -> None:
        self._not_idle()
        if not self._stopped:
            loop = asyncio.get_running_loop()
            self._idle = loop.call_later(self.settings.idle_seconds, lambda: loop.create_task(self._end_if_idle()))

    async def _end_if_idle(self) -> None:
        self._idle = None
        if not self._jobs:
            await self._pool.stop()

    async def stop(self) -> None:
        """End the worker (the document is let go of). Jobs still running fail."""
        self._stopped = True
        self._not_idle()
        if self._jobs:
            self._pool.kill()
        with contextlib.suppress(Exception):
            await self._pool.stop()
