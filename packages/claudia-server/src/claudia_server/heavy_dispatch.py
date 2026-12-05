"""Computes a document's deferred heavy formulas (``Calculator.pending_heavy``, see ``claudia_computes.calc``) in the
document's worker, and lands or drops each answer when it comes back (PERF review 2026-11-08, D37, D1314, D1884;
E3.15 S5, #709).

One :class:`HeavyDispatcher` per workbook, built the same way :class:`~claudia_server.ai.Ai` is: it subscribes to the
document's events and, for every formula newly waiting in ``pending_heavy`` that it has not already sent, makes a job
of the **whole formula** (``Calculator.heavy_job``: the formula and a frozen copy of everything it reads, D1884) and
runs it as a *view* of the document's executor (``DocumentExecutor.view``, D1883). The answer lands through
``ApplyCalculated`` only if what the formula reads is unchanged (``Calculator.heavy_inputs``, compared by value, not by
the document's revision); a change while it runs stops it, and the formula is tried again.

With no token free the formula stays deferred and is tried again on the document's next change. One past the time
limit of a formula (``JobSettings.limits["formula"]``) or whose worker died is dropped and tried again in the same way.

No "calculating" indicator is shown yet, per D1314: a deferred cell keeps showing whatever it showed before until the
answer lands. The UI for that needs its own screens-first round.
"""

from __future__ import annotations

import asyncio
import logging
from concurrent.futures.process import BrokenProcessPool
from typing import TYPE_CHECKING, Any, Protocol

from claudia_computes import ApplyCalculated, WorkbookModel
from claudia_computes.calc import Key
from claudia_computes.heavy import compute_heavy

from .document_executor import Stale
from .workers import PoolBusy

if TYPE_CHECKING:
    from collections.abc import Callable

    from claudia_computes.calc import Calculator
    from claudia_core import Document

log = logging.getLogger(__name__)


class Viewing(Protocol):
    """What :class:`HeavyDispatcher` needs of the document's executor (``DocumentExecutor``): views, and to hear of
    changes, so that a test can stand in a fake one without a real process."""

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
        """Run ``fn(*args, **kwargs)`` in the document's worker; its answer if ``inputs()`` is unchanged, ``Stale``
        otherwise (``DocumentExecutor.view``)."""
        ...

    def changed(self) -> None:
        """Something in the document changed (``DocumentExecutor.changed``)."""
        ...


class HeavyDispatcher:
    """Watches one workbook's deferred heavy formulas and computes each, whole, in the document's worker
    (``executor``), landing or dropping each answer as it comes back. For workbook documents only."""

    def __init__(self, document: Document, executor: Viewing):
        assert isinstance(document.model, WorkbookModel), "HeavyDispatcher is for workbook documents only"
        self.document = document
        self.calc: Calculator = document.model.calc
        self.executor = executor
        self._inflight: set[Key] = set()
        self._running: set[asyncio.Task] = set()
        self._unsubscribe = document.subscribe(self._on_event)

    async def idle(self) -> None:
        """Return when every formula sent so far has been answered and its answer landed or dropped (including the
        formulas those answers woke), as ``Ai.idle`` does for questions (PROC-69)."""
        while self._running:
            await asyncio.gather(*self._running, return_exceptions=True)

    def close(self) -> None:
        """Stop watching (the document is being let go). Formulas in flight finish on their own; their ``execute``
        lands harmlessly if the document is no longer in use -- nobody awaits :meth:`close`."""
        self._unsubscribe()

    # -- noticing work ------------------------------------------------------------------------------------------------
    def _on_event(self, event: object) -> None:
        self.executor.changed()  # a formula running on inputs that just changed is stopped
        for key in list(self.calc.pending_heavy):
            if key not in self._inflight:
                self._inflight.add(key)
                self._start(key)

    def _start(self, key: Key) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self._inflight.discard(key)
            return  # no event loop (a test without one): left pending, nobody is waiting on an answer yet
        task = loop.create_task(self._run(key))
        self._running.add(task)
        task.add_done_callback(self._running.discard)

    # -- computing and landing the answer -----------------------------------------------------------------------------
    async def _run(self, key: Key) -> None:
        try:
            await self._resolve(key)
        except Exception:
            log.exception("a deferred heavy formula failed")
            self.calc.discard_heavy(key)
        finally:
            self._inflight.discard(key)

    async def _resolve(self, key: Key) -> None:
        if key not in self.calc.pending_heavy:
            return  # computed inline meanwhile, or its formula is gone
        job = self.calc.heavy_job(key)
        try:
            value = await self.executor.view(
                "formula", compute_heavy, job, inputs=lambda: self.calc.heavy_inputs(key), of=key
            )
        except PoolBusy:
            return  # not an error: left pending, tried again the next time something wakes this document
        except Stale:
            self.calc.discard_heavy(key)  # what it read changed: computed again from the new values (D1883)
            return
        except (TimeoutError, BrokenProcessPool):
            log.warning("the heavy formula at %s was not computed: too long, or its worker died", key)
            self.calc.discard_heavy(key)
            return
        sheet, row, col = key
        self.document.execute(ApplyCalculated(sheet, row, col, value), author="ai")
