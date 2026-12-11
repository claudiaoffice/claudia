"""``HeavyDispatcher``: watches a document's deferred heavy formulas and computes each, whole, in the document's
worker (PERF review 2026-11-08, D37, D1314, D1884; E3.15 S5, #709).

Most tests use a ``FakeExecutor`` that runs the job inline -- the executor's own story (tokens, workers, time limits)
is ``test_document_executor.py``'s; this file is about the dispatcher's own decisions: what it sends, when an answer
is stale, when it is not pending any more. One slow test at the end runs the real executor end to end.
"""

from __future__ import annotations

import asyncio

from claudia_computes import AddSheet, SetCells, WorkbookModel, parse_input
from claudia_computes.functions.base import Example, UserFunction
from claudia_computes.functions.builtin import builtin_registry
from claudia_computes.functions.range import Range
from claudia_computes.refs import parse_cell_ref
from claudia_core import Document, MemoryStore
from claudia_core.testing import FakeClock
from claudia_server.document_executor import DocumentExecutor, LocalTokens, Stale
from claudia_server.heavy_dispatch import HeavyDispatcher
from claudia_server.server_settings import JobSettings

S1 = "s1"


class COUNT_HEAVY(UserFunction):
    description = "Counts the cells of a range (heavy above 3)"
    examples = (Example("=COUNT_HEAVY(A1:A1)", 1),)
    heavy = True
    heavy_above = 3

    def call(self, values: Range) -> int:
        return len(list(values.present()))


def _registry():
    registry = builtin_registry()
    registry.register(COUNT_HEAVY)
    return registry


def _doc():
    clock = FakeClock()
    d = Document(WorkbookModel(_registry()), store=MemoryStore(), clock=clock.time, lock_clock=clock.lock_time)
    d.execute(AddSheet(S1, "Sheet1"), author="ana")
    return d


def at(address):
    ref = parse_cell_ref(address)
    return ref.row, ref.col


def fill(doc, cells: dict, *, sheet=S1):
    items = tuple((*at(address), parse_input(str(text))) for address, text in cells.items())
    return doc.execute(SetCells(sheet, items), author="ana")


def shown(doc, address, sheet=S1):
    row, col = at(address)
    return doc.model.value(sheet, row, col)


class FakeExecutor:
    """A ``DocumentExecutor`` stand-in that runs the job inline and lands it only if its inputs are unchanged, as the
    real one does -- the test does not pay for a real process. ``gate`` makes a view wait until the test releases it."""

    def __init__(self):
        self.calls: list[tuple] = []
        self.submitted = asyncio.Event()  # set by the first call
        self.gate: asyncio.Event | None = None
        self.changes = 0

    async def view(self, kind, fn, /, *args, inputs, of=None, **kwargs):
        seen = inputs()
        self.calls.append((kind, fn, args, of))
        self.submitted.set()
        if self.gate is not None:
            await self.gate.wait()
        result = fn(*args, **kwargs)
        try:
            unchanged = inputs() == seen
        except Exception:
            unchanged = False
        if not unchanged:
            raise Stale("changed")
        return result

    def changed(self):
        self.changes += 1


def run(coro):
    asyncio.run(coro)


def test_a_bare_heavy_call_is_dispatched_and_its_answer_lands():
    async def scenario():
        doc = _doc()
        pool = FakeExecutor()
        dispatcher = HeavyDispatcher(doc, pool)
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)"})
        await dispatcher.idle()
        assert shown(doc, "B1") == 5
        assert doc.model.calc.pending_heavy == {}

    run(scenario())


def test_a_heavy_call_inside_a_larger_formula_is_computed_whole():
    """D1884: the whole formula is computed off the document, not only its heavy call."""

    async def scenario():
        doc = _doc()
        pool = FakeExecutor()
        dispatcher = HeavyDispatcher(doc, pool)
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)+1", "B2": "=COUNT_HEAVY(A1:A5)*COUNT_HEAVY(A1:A4)"})
        await dispatcher.idle()
        assert shown(doc, "B1") == 6
        assert shown(doc, "B2") == 20
        assert doc.model.calc.pending_heavy == {}

    run(scenario())


def test_a_resolved_calls_readers_are_woken():
    async def scenario():
        doc = _doc()
        pool = FakeExecutor()
        dispatcher = HeavyDispatcher(doc, pool)
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)"})
        fill(doc, {"C1": "=B1*10"})
        await dispatcher.idle()
        assert shown(doc, "C1") == 50

    run(scenario())


def test_a_stale_answer_is_discarded_not_applied():
    async def scenario():
        doc = _doc()
        pool = FakeExecutor()
        pool.gate = asyncio.Event()
        dispatcher = HeavyDispatcher(doc, pool)
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)"})
        await pool.submitted.wait()  # the dispatcher has submitted and is now waiting on the gate
        fill(doc, {"B1": "=1+1"})  # the document moves on while the worker is "still running"
        pool.gate.set()  # let the stale answer come back
        await dispatcher.idle()
        assert shown(doc, "B1") == 2  # the new formula's value, untouched by the late answer

    run(scenario())


def test_a_second_submission_for_the_same_cell_is_not_launched_twice():
    async def scenario():
        doc = _doc()
        pool = FakeExecutor()
        pool.gate = asyncio.Event()
        dispatcher = HeavyDispatcher(doc, pool)
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)"})
        await pool.submitted.wait()
        fill(doc, {"D9": 1})  # another event fires while the first submission is still in flight
        pool.gate.set()
        await dispatcher.idle()
        assert len(pool.calls) == 1  # D9 is not read by the formula: its answer still lands
        assert shown(doc, "B1") == 5

    run(scenario())


def test_a_call_whose_formula_is_removed_before_it_answers_is_discarded_quietly():
    async def scenario():
        doc = _doc()
        pool = FakeExecutor()
        pool.gate = asyncio.Event()
        dispatcher = HeavyDispatcher(doc, pool)
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)"})
        await pool.submitted.wait()
        fill(doc, {"B1": ""})  # the formula itself is gone before the worker answers
        pool.gate.set()
        await dispatcher.idle()
        assert shown(doc, "B1") is None

    run(scenario())


def test_close_stops_the_dispatcher_from_noticing_further_work():
    async def scenario():
        doc = _doc()
        pool = FakeExecutor()
        dispatcher = HeavyDispatcher(doc, pool)
        dispatcher.close()
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)"})
        await dispatcher.idle()
        assert pool.calls == []

    run(scenario())


def test_every_change_is_told_to_the_executor_so_that_it_can_stop_a_formula_whose_inputs_changed():
    async def scenario():
        doc = _doc()
        pool = FakeExecutor()
        HeavyDispatcher(doc, pool)
        fill(doc, {"A1": 1})
        before = pool.changes
        fill(doc, {"A2": 2})
        assert before > 0 and pool.changes > before

    run(scenario())


# -- the real thing, end to end (slow: spins up actual worker processes) ---------------------------------------
def test_a_heavy_formula_is_computed_whole_in_the_documents_own_worker():
    async def scenario():
        doc = _doc()
        executor = DocumentExecutor(LocalTokens(2), JobSettings(wait_seconds=0.01))
        dispatcher = HeavyDispatcher(doc, executor)
        try:
            fill(doc, {f"A{r + 1}": r for r in range(5)})
            fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)+1"})
            await dispatcher.idle()  # the real worker answers on its own schedule
            assert shown(doc, "B1") == 6
        finally:
            await executor.stop()

    run(scenario())


class OverrunningExecutor(FakeExecutor):
    """Every job runs past its time limit: the real executor kills the worker and raises ``TimeoutError``."""

    async def view(self, kind, fn, /, *args, inputs, of=None, **kwargs):
        inputs()
        self.calls.append((kind, fn, args, of))
        raise TimeoutError


def test_a_formula_that_runs_past_its_time_is_given_up_until_what_it_reads_changes():
    """PERF-26: a formula that always overran was dropped and sent again on every later change to the document, each
    time holding the document's turn and its worker for the whole time limit. It now shows #TIMEOUT! and is sent again
    only when a cell it reads changes."""

    async def scenario():
        doc = _doc()
        pool = OverrunningExecutor()
        dispatcher = HeavyDispatcher(doc, pool)
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)"})
        await dispatcher.idle()
        assert len(pool.calls) == 1
        assert str(shown(doc, "B1")) == "#TIMEOUT!"
        fill(doc, {"D9": "elsewhere"})
        await dispatcher.idle()
        assert len(pool.calls) == 1  # a change elsewhere does not send it again
        fill(doc, {"A2": 100})
        await dispatcher.idle()
        assert len(pool.calls) == 2  # a change to what it reads does

    run(scenario())


def test_a_formula_whose_inputs_changed_while_it_overran_is_tried_again_with_the_new_ones():
    """PERF-26, from the review: a timeout landed #TIMEOUT! against the inputs as they were when it came back, so a
    formula made fast by a change during its run was given up with the new values it was never tried with."""

    async def scenario():
        doc = _doc()
        pool = OverrunningExecutor()
        changed_once = []

        async def overrun_after_a_change(kind, fn, /, *args, inputs, of=None, **kwargs):
            pool.calls.append((kind, fn, args, of))
            if not changed_once:
                changed_once.append(True)
                fill(doc, {"A1": 50})  # a person changes what it reads while it runs
                raise TimeoutError
            return fn(*args, **kwargs)

        pool.view = overrun_after_a_change
        dispatcher = HeavyDispatcher(doc, pool)
        fill(doc, {f"A{r + 1}": r for r in range(5)})
        fill(doc, {"B1": "=COUNT_HEAVY(A1:A5)"})
        await dispatcher.idle()
        assert str(shown(doc, "B1")) != "#TIMEOUT!"  # not given up: dropped, as a stale answer is
        fill(doc, {"D9": "next"})  # the next change sends it again, as after a stale answer
        await dispatcher.idle()
        assert shown(doc, "B1") == 5
        assert len(pool.calls) == 2

    run(scenario())
