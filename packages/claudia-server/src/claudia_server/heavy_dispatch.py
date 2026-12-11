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

**What-if outcomes (E3.15 S6, #616, D1967).** The dispatcher sets the workbook's bound
(``Outcomes.defer_above = INLINE_WORK``): a component whose work is above it is not computed with the edit but waits in
``Outcomes.deferred``, keeping its last summaries. Each is computed from the component alone (``Outcomes.job``,
``outcome_jobs.compute_outcomes``) as a view of kind ``outcomes``; its answer lands (``Outcomes.land``) only if what the
component depends on is unchanged, and reaches the people in the document as an ordinary ``CellsChanged`` event, which
enters neither the log nor the history: outcomes are derived and never stored. A stale answer is computed again at
once (the change that made it stale came while it ran); with no token free, past the time limit or with its worker
dead, the component waits for the next change, as a heavy formula does.
"""

from __future__ import annotations

import asyncio
import logging
from concurrent.futures.process import BrokenProcessPool
from typing import TYPE_CHECKING, Any, Protocol

from claudia_computes import ApplyCalculated, WorkbookModel
from claudia_computes.calc import Key
from claudia_computes.events import CellsChanged
from claudia_computes.heavy import compute_heavy
from claudia_computes.outcome_jobs import compute_outcomes
from claudia_computes.outcomes import INLINE_WORK
from claudia_computes.values import TIMEOUT, ErrorValue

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
        self._outcomes_inflight: set[tuple[Key, ...]] = set()  # components sent, by their inputs
        self._running: set[asyncio.Task] = set()
        self.calc.outcomes.defer_above = INLINE_WORK  # large outcomes are computed here from now on (D1967)
        self._unsubscribe = document.subscribe(self._on_event)
        self._send_outcomes()  # what the document deferred before it had a worker

    async def idle(self) -> None:
        """Return when every formula sent so far has been answered and its answer landed or dropped (including the
        formulas those answers woke), as ``Ai.idle`` does for questions (PROC-69)."""
        while self._running:
            await asyncio.gather(*self._running, return_exceptions=True)

    def close(self) -> None:
        """Stop watching (the document is being let go). Formulas in flight finish on their own; their ``execute``
        lands harmlessly if the document is no longer in use -- nobody awaits :meth:`close`."""
        self._unsubscribe()
        self.calc.outcomes.defer_above = None

    # -- noticing work ------------------------------------------------------------------------------------------------
    def _on_event(self, event: object) -> None:
        self.executor.changed()  # a formula running on inputs that just changed is stopped
        for key in list(self.calc.pending_heavy):
            if key not in self._inflight:
                self._inflight.add(key)
                self._start(key)
        self._send_outcomes()

    def _send_outcomes(self) -> None:
        for inputs in list(self.calc.outcomes.deferred):
            if inputs not in self._outcomes_inflight:
                self._outcomes_inflight.add(inputs)
                if not self._spawn(self._run_outcomes(inputs)):
                    self._outcomes_inflight.discard(inputs)

    def _start(self, key: Key) -> None:
        if not self._spawn(self._run(key)):
            self._inflight.discard(key)

    def _spawn(self, work: Any) -> bool:  # noqa: ANN401 - a coroutine
        """Run ``work`` as a task of the dispatcher's; ``False`` without an event loop (a test without one: left
        waiting, nobody is waiting on an answer yet)."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            work.close()
            return False
        task = loop.create_task(work)
        self._running.add(task)
        task.add_done_callback(self._running.discard)
        return True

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
        except TimeoutError:
            if job.inputs != self.calc.heavy_inputs(key):  # what it read changed meanwhile: try with the new values
                self.calc.discard_heavy(key)
                return
            # Given up until what it reads changes (PERF-26): the answer is #TIMEOUT!, which the calculation keeps as
            # it keeps any answer, so the formula is sent again only when a cell it reads changes -- not on every
            # change to the document, each time holding its worker for the whole time limit.
            log.warning("the heavy formula at %s was given up: it ran past its time limit", key)
            value = ErrorValue(TIMEOUT, "this formula took longer than the server allows")
        except BrokenProcessPool:
            log.warning("the heavy formula at %s was not computed: its worker died", key)
            self.calc.discard_heavy(key)
            return
        sheet, row, col = key
        self.document.execute(ApplyCalculated(sheet, row, col, value), author="ai")

    # -- what-if outcomes (D1967) -------------------------------------------------------------------------------------
    async def _run_outcomes(self, inputs: tuple[Key, ...]) -> None:
        again = False
        try:
            again = await self._resolve_outcomes(inputs)
        except Exception:
            log.exception("the what-if outcomes of %s failed", inputs)
        finally:
            self._outcomes_inflight.discard(inputs)
        if again:
            self._send_outcomes()

    async def _resolve_outcomes(self, inputs: tuple[Key, ...]) -> bool:
        """Compute the deferred component of ``inputs`` in the worker and land its summaries. Whether it is to be
        sent again at once (its answer was stale, and it still waits)."""
        outcomes = self.calc.outcomes
        if inputs not in outcomes.deferred:
            return False
        job = outcomes.job(inputs)
        try:
            found = await self.executor.view(
                "outcomes", compute_outcomes, job, inputs=lambda: outcomes.job_inputs(inputs), of=("outcomes", inputs)
            )
        except PoolBusy:
            return False  # not an error: it waits for the next change, as a heavy formula does
        except Stale:
            return inputs in outcomes.deferred  # what it depends on changed while it ran: computed again
        except (TimeoutError, BrokenProcessPool):
            log.warning("the what-if outcomes of %s were not computed: too long, or their worker died", inputs)
            return False
        changed = outcomes.land(inputs, job.inputs, found)
        sheets = self.calc.model.sheets
        for sheet_id, positions in changed.items():
            sheet = sheets.get(sheet_id)
            if sheet is not None:
                cells = tuple((r, c, sheet.view((r, c))) for r, c in sorted(positions))
                self.document.bus.emit(CellsChanged(sheet_id, frozenset(positions), cells))  # no step: derived
        return inputs in outcomes.deferred  # an edit after the answer was taken may have deferred it again
