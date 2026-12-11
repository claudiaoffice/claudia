"""The command that puts back what charts read before a structural edit (E6.33, D1874)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import ClassVar, cast

from claudia_core import AssetsChanged, Command, Context, Footprint
from claudia_core.asset_store import CHART

from .charts import ChartSpec, Subplot, moved, moved_in
from .commands import Structure, register
from .model import WorkbookModel
from .refs import StructuralEdit


@dataclass(frozen=True)
class ChartReads:
    """What a chart reads, to put back (a definition without its titles, which are none of it), and how it must read for
    that to happen, so that a colleague's other cells stay."""

    chart: str
    before: ChartSpec
    expected: ChartSpec

    def put_back(self, now: ChartSpec) -> ChartSpec:
        """``now`` with what it read before, or as it is when somebody made it read something else (D1874)."""
        if [_read(one) for one in now.subplots] != [_read(one) for one in self.expected.subplots]:
            return now
        pairs = zip(now.subplots, self.before.subplots, strict=True)
        return replace(now, subplots=tuple(replace(n, source=b.source, channels=b.channels) for n, b in pairs))

    @classmethod
    def of(cls, before: ChartSpec, expected: ChartSpec) -> ChartReads:
        """What ``before`` reads, to put back when ``expected`` is what is read."""
        return cls(before.id, _untitled(before), _untitled(expected))


def _untitled(spec: ChartSpec) -> ChartSpec:
    """The definition without anybody's words (D720)."""
    return ChartSpec.from_data(WorkbookModel.blank_chart(spec.to_data()))


def _taken_back(model: WorkbookModel, chart: str, back: StructuralEdit) -> ChartSpec:
    """What the chart will read when ``back`` is done."""
    spec = moved(cast(ChartSpec, model.charts[chart]), back)
    for one in spec.subplots:
        named = model.name_with_id(one.source.named)
        if named is not None and named.range is not None:
            after = named.range.adjusted(back, named.sheet)
            spec = moved_in(spec, named.id, back, named.range, after)
    return spec


def _read(one: Subplot) -> tuple:
    return one.source, one.kind, one.channels


@register
@dataclass(frozen=True)
class RestoreCharts(Command):
    """Give charts back the cells and the channels they had before a structural edit; everything else somebody has said
    of them since stays, and a chart that has been given other cells or channels since keeps those."""

    kind: ClassVar[str] = "computes.RestoreCharts"
    entries: tuple[ChartReads, ...]

    @classmethod
    def after(cls, back: StructuralEdit, charts: Iterable[ChartSpec], model: WorkbookModel) -> RestoreCharts:
        """What puts ``charts`` back after the edit ``back`` has taken back the one that changed them."""
        return cls(tuple(ChartReads.of(was, _taken_back(model, was.id, back)) for was in charts))

    @property
    def label(self) -> str:
        return "Restore charts"

    def apply(self, ctx: Context[WorkbookModel]) -> Command:
        undo = []
        for entry in self.entries:
            now = ctx.model.charts.get(entry.chart)
            if now is None:
                continue  # (its chart was deleted since)
            before = cast(ChartSpec, now)
            after = entry.put_back(before)
            if after != before:
                ctx.model.charts.put(after)
                ctx.emit(AssetsChanged(CHART, after.id, after))
                undo.append(ChartReads.of(before, after))
        return RestoreCharts(tuple(undo))

    def to_data(self) -> dict:
        return {
            "entries": [
                {"before": entry.before.to_data(), "expected": entry.expected.to_data()} for entry in self.entries
            ]
        }

    @classmethod
    def from_data(cls, data, registry) -> RestoreCharts:
        read = (
            (ChartSpec.from_data(item["before"]), ChartSpec.from_data(item["expected"])) for item in data["entries"]
        )
        return cls(tuple(ChartReads(before.id, before, expected) for before, expected in read))

    def footprint(self) -> Footprint:
        """Nothing anybody could lose: it puts back only what a chart still reads as the edit left it, and passes over a
        chart a colleague gave other cells or took away (D1874)."""
        return Footprint()

    def through(self, other: Command) -> Command | None:
        """What each chart reads moves with a structural edit."""
        if not isinstance(other, Structure):
            return self
        edit = other.edit
        return RestoreCharts(
            tuple(ChartReads(e.chart, moved(e.before, edit), moved(e.expected, edit)) for e in self.entries)
        )

    def redacted(self) -> Command:
        return self


__all__ = ["RestoreCharts"]
