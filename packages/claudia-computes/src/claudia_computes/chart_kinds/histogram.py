"""The histogram: how the values of a column spread (E6.33 #607, D1940, D1941, D1944).

The values are counted in bins of one width, automatic or chosen, the same bins for every column. claudia works the
bins out itself and draws them as bars, so that every file gets the same bins: xlsx Excel's histogram with this width,
ods a bar chart of these counts (D1941). Dates are counted in bins of time, days, weeks, months or years."""

from __future__ import annotations

import bisect
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from claudia_core import N_

from ..chart_colours import OUTLINE
from .base import AxisDef, ChannelDef, ChartKind, OptionDef, OptionValue, Traces
from .binder import Bound, Problem
from .columns import columns_of

#: The day a sheet's date 0 is (the 1900 date system as every spreadsheet keeps it).
DAY_ZERO = date(1899, 12, 30)
type Unit = Literal["number", "day", "week", "month", "year"]
SHOW_AS = (("count", N_("Count")), ("percent", N_("Percent")), ("density", N_("Density")))
NOT_COUNTED = N_("Cells without a number are not counted: {count}")


@dataclass(frozen=True)
class Bins:
    """The bins of a histogram: their ``edges`` (one more than there are bins; numbers, or the days of a sheet's dates),
    what each column counts in them, and the ``unit`` of a bin: a number's width, or a time."""

    edges: tuple[float, ...]
    counts: tuple[tuple[int, ...], ...]
    unit: Unit
    #: How many numbers each column has.
    totals: tuple[int, ...]
    #: How many cells of all columns hold no number.
    left_out: int

    @property
    def width(self) -> float:
        """The width of a bin of numbers or of days and weeks; a month's or a year's is that of the first."""
        return self.edges[1] - self.edges[0] if len(self.edges) > 1 else 1.0


def nice_width(spread: float, count: int) -> float:
    """A round width for ``count`` values over ``spread``: Sturges' number of bins, then the next width of 1, 2 or 5
    times a power of ten."""
    if spread <= 0 or count == 0:
        return 1.0
    raw = spread / (math.ceil(math.log2(count)) + 1)
    power = 10.0 ** math.floor(math.log10(raw))
    for step in (1, 2, 5, 10):
        if step * power >= raw * (1 - 1e-9):
            return round(step * power, 12)
    return 10 * power  # pragma: no cover (the loop ends at 10)


def bins(bound: Bound, options: Mapping[str, OptionValue]) -> Bins:
    """The bins of what ``bound`` holds, with the width ``options`` says (``None``: automatic)."""
    columns = [[value for value in one.values if value is not None] for one in bound.series]
    left_out = sum(len(one.values) for one in bound.series) - sum(len(values) for values in columns)
    found = [value for values in columns for value in values]
    dated = any(one.column.type == "date" for one in bound.series)
    chosen = options.get("bin_width")
    width = float(chosen) if isinstance(chosen, (int, float)) and not isinstance(chosen, bool) else None
    if not found:
        return Bins((), tuple(() for _ in columns), "number", tuple(0 for _ in columns), left_out)
    low, high = min(found), max(found)
    if dated and width is None:
        unit, edges = _time_edges(low, high)
    else:
        unit = "day" if dated else "number"
        step = width or nice_width(high - low, len(found))
        start = math.floor(low / step) * step
        edges = [start + index * step for index in range(int((high - start) // step) + 2)]
        edges = [round(edge, 12) for edge in edges]
    counts = tuple(_counted(values, edges) for values in columns)
    return Bins(tuple(edges), counts, unit, tuple(len(values) for values in columns), left_out)


def _counted(values: Sequence[float], edges: Sequence[float]) -> tuple[int, ...]:
    """How many values fall in each bin, a bin holding its lower edge and not its upper one."""
    counts = [0] * (len(edges) - 1)
    for value in values:
        counts[min(bisect.bisect_right(edges, value) - 1, len(counts) - 1)] += 1
    return tuple(counts)


def _time_edges(low: float, high: float) -> tuple[Unit, list[float]]:
    """Bins of time over the days ``low`` to ``high``: days up to a month, weeks (from Monday) up to half a year, months
    up to five years, else years."""
    span = high - low
    first = DAY_ZERO + timedelta(days=math.floor(low))
    last = DAY_ZERO + timedelta(days=math.floor(high))
    if span <= 31:
        return "day", [float(day) for day in range(math.floor(low), math.floor(high) + 2)]
    if span <= 7 * 26:
        start = math.floor(low) - first.weekday()
        return "week", [float(start + 7 * index) for index in range(int((math.floor(high) - start) // 7) + 2)]
    unit: Unit = "month" if span <= 365 * 5 else "year"
    edges, at = [], date(first.year, first.month if unit == "month" else 1, 1)
    while True:
        edges.append(float((at - DAY_ZERO).days))
        if at > last:
            return unit, edges
        monthly = unit == "month"
        at = date(at.year + (at.month == 12), at.month % 12 + 1, 1) if monthly else date(at.year + 1, 1, 1)


def iso(day: float) -> str:
    """A sheet's day as Plotly reads a date."""
    return (DAY_ZERO + timedelta(days=day)).isoformat()


def heights(found: Bins, show_as: OptionValue) -> list[list[float]]:
    """What each bar stands for: a count, a percent of its column's numbers, or a density (per unit of the axis)."""
    widths = [high - low for low, high in zip(found.edges, found.edges[1:], strict=False)]
    result = []
    for counts, total in zip(found.counts, found.totals, strict=True):
        if show_as == "percent":
            result.append([100 * count / (total or 1) for count in counts])
        elif show_as == "density":
            result.append([count / ((total or 1) * width) for count, width in zip(counts, widths, strict=True)])
        else:
            result.append([float(count) for count in counts])
    return result


def _draw(bound: Bound, options: Mapping[str, OptionValue], axis_titles: Mapping[str, str]) -> Traces:
    if not bound.series:
        return Traces([], {}, legend=False)
    found = bins(bound, options)
    dated = found.unit != "number"
    lows, highs = found.edges[:-1], found.edges[1:]
    centres = [(low + high) / 2 for low, high in zip(lows, highs, strict=True)]
    widths = [high - low for low, high in zip(lows, highs, strict=True)]
    if dated:  # (Plotly measures a bar on a date axis in milliseconds)
        x: list = [iso(low) + "T00:00:00" for low in lows]
        widths = [width * 86_400_000 for width in widths]
    else:
        x = centres
    traces = []
    for one, look, height in zip(bound.series, bound.looks, heights(found, options["show_as"]), strict=True):
        marker: dict = {"color": look.colour, "line": {"color": OUTLINE if look.outline else "#FFFFFF", "width": 1}}
        traces.append(
            {
                "type": "bar",
                "name": one.name,
                "x": x,
                "y": height,
                "width": widths if len(bound.series) == 1 else None,
                "offset": 0 if dated and len(bound.series) == 1 else None,
                "marker": marker,
            }
        )
    for trace in traces:  # (Plotly takes a missing key as "as it would be", not a null)
        for key in ("width", "offset"):
            if trace[key] is None:
                del trace[key]
    shown = dict(SHOW_AS)[str(options["show_as"])]
    ticks = [iso(edge) for edge in found.edges] if dated else list(found.edges)
    x_axis: dict = {"title": {"text": axis_titles["x"]}, "showgrid": False, "tickvals": ticks}
    if dated:
        x_axis["type"] = "date"
    layout = {
        "xaxis": x_axis,
        "yaxis": {"title": {"text": bound.translate(shown)}, "showgrid": bool(options["gridlines"])},
        "barmode": "group",
        "bargap": 0,
        "bargroupgap": 0,
    }
    said = (Problem(NOT_COUNTED, {"count": str(found.left_out)}),) if found.left_out else ()
    return Traces(traces, layout, legend=len(bound.series) > 1, problems=said)


HISTOGRAM = ChartKind(
    id="histogram",
    purpose=N_("See a distribution"),
    name=N_("Histogram"),
    channels=(ChannelDef("value", N_("Value"), many=True, accepts=frozenset({"number", "date"}), missing="gap"),),
    options=(
        OptionDef("gridlines", N_("Gridlines"), default=True),
        OptionDef("bin_width", N_("Bin width"), default=None, type="number"),
        OptionDef("show_as", N_("Show as"), default="count", type="choice", choices=SHOW_AS),
    ),
    axes=(AxisDef("x", N_("X axis"), "value"),),
    colours="categorical",
    files={"xlsx": "native", "ods": "bins"},
    print_as="svg",
    module="basic",
    sample=columns_of(("1", "number", (2.0, 3.0, 3.5, 4.0, 4.2, 5.0, 5.5, 6.0, 7.5, 9.0))),
    draw=_draw,
    pictures=("xlsx",),
    same_colour=N_("{series} has the same colour as {first}"),
)
