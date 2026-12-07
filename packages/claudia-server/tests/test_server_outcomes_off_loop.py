"""What-if outcomes too large for an edit are computed in the document's worker (E3.15 S6, #616, D1967, PERF-10).

The edit is answered at once with the cell's value at the first alternatives; the component keeps its last summaries
until the worker's answer lands, which reaches the people in the document as an ordinary ``cells`` event and enters
neither the document's log nor its history. Most tests use ``FakeExecutor`` (``test_server_heavy_dispatch.py``); one
runs the real worker."""

from __future__ import annotations

import asyncio
import time

from test_server_heavy_dispatch import S1, FakeExecutor, _doc, at, fill, run

from claudia_computes.events import CellsChanged
from claudia_server.document_executor import DocumentExecutor, LocalTokens
from claudia_server.heavy_dispatch import HeavyDispatcher
from claudia_server.server_settings import JobSettings

THIRTY = "{" + ", ".join(str(n) for n in range(1, 31)) + "}"


def large(doc, cells=400):
    """One input of 30 alternatives and ``cells`` formulas reading it: 30 x 401 cell computations, above the bound."""
    fill(doc, {"A1": THIRTY})
    fill(doc, {f"B{row}": f"=A1*{row}" for row in range(1, cells + 1)})


def out(doc, address):
    return doc.model.sheet(S1).view(at(address)).get("out")


def test_a_large_component_is_computed_in_the_worker_and_lands_as_a_cells_event_without_a_log_entry():
    async def scenario():
        doc = _doc()
        executor = FakeExecutor()
        dispatcher = HeavyDispatcher(doc, executor)
        large(doc)
        await dispatcher.idle()
        assert out(doc, "B2")["min"] == 2
        heard: list[CellsChanged] = []
        doc.subscribe(lambda event: heard.append(event) if isinstance(event, CellsChanged) else None)
        executor.gate = asyncio.Event()
        logged = len(doc.log)
        fill(doc, {"A1": THIRTY.replace("{1, ", "{5, ")})  # the first alternative is 5 now
        assert out(doc, "B2")["min"] == 2  # answered at once: its last summary stays meanwhile
        assert doc.model.value(S1, *at("B2")) == 10  # its value at the first alternative is new at once
        executor.gate.set()
        await dispatcher.idle()
        assert out(doc, "B2")["min"] == 4
        assert len(doc.log) == logged + 1  # the edit only: the outcomes are no step of their own
        assert any(at("B2") in event.positions for event in heard[1:])  # after the edit's own event
        assert [kind for kind, *_ in executor.calls] == ["outcomes", "outcomes"]

    run(scenario())


def test_an_answer_whose_component_changed_meanwhile_is_computed_again():
    async def scenario():
        doc = _doc()
        executor = FakeExecutor()
        dispatcher = HeavyDispatcher(doc, executor)
        large(doc)
        await dispatcher.idle()
        executor.gate = asyncio.Event()
        fill(doc, {"A1": THIRTY.replace("{1, ", "{5, ")})
        await executor.submitted.wait()
        fill(doc, {"A1": THIRTY.replace("{1, ", "{7, ")})  # while the worker computes
        executor.gate.set()
        await dispatcher.idle()
        assert out(doc, "B1")["min"] == 2  # 2 is the least of 7, 2, 3, ... 30
        assert out(doc, "B1")["n"] == 30
        assert doc.model.calc.outcomes.deferred == {}

    run(scenario())


def test_a_small_component_is_still_computed_with_the_edit():
    async def scenario():
        doc = _doc()
        executor = FakeExecutor()
        dispatcher = HeavyDispatcher(doc, executor)
        fill(doc, {"A1": "{1, 2, 3}", "B1": "=A1*10"})
        assert out(doc, "B1")["max"] == 30
        await dispatcher.idle()
        assert executor.calls == []

    run(scenario())


def test_without_a_free_token_the_outcomes_wait_for_the_next_change():
    class Busy(FakeExecutor):
        async def view(self, kind, fn, /, *args, inputs, of=None, **kwargs):
            from claudia_server.workers import PoolBusy  # noqa: PLC0415

            self.calls.append((kind, fn, args, of))
            raise PoolBusy("no token")

    async def scenario():
        doc = _doc()
        executor = Busy()
        dispatcher = HeavyDispatcher(doc, executor)
        large(doc)
        await dispatcher.idle()
        assert list(doc.model.calc.outcomes.deferred)  # still waiting, tried again with the next change
        tries = len(executor.calls)
        fill(doc, {"Z99": "a change elsewhere"})
        await dispatcher.idle()
        assert len(executor.calls) == tries + 1

    run(scenario())


def test_an_edit_of_perf_10s_model_is_answered_at_once_and_the_outcomes_follow_from_the_real_worker():
    """PERF-10: three inputs of 30 alternatives and 1,000 formulas reading them took 9 s per edit on the loop."""

    async def scenario():
        doc = _doc()
        executor = DocumentExecutor(LocalTokens(2), JobSettings(wait_seconds=0.01))
        dispatcher = HeavyDispatcher(doc, executor)
        try:
            fill(doc, {"A1": THIRTY, "A2": THIRTY, "A3": THIRTY})
            fill(doc, {f"B{row}": f"=A1*{row}+A2-A3" for row in range(1, 1001)})
            await dispatcher.idle()
            started = time.perf_counter()
            fill(doc, {"A1": THIRTY.replace("{1, ", "{5, ")})
            assert time.perf_counter() - started < 0.2, "the edit waited for the outcomes"
            await dispatcher.idle()
            assert out(doc, "B1")["sampled"]
            assert doc.model.calc.outcomes.deferred == {}
        finally:
            await executor.stop()

    run(scenario())
