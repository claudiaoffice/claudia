"""The area chart: how a whole and its parts change over time (E6.33 slice B, D1880, D1883)."""

from __future__ import annotations

from collections.abc import Mapping

from claudia_core import N_

from ..chart_colours import series_fill
from .along import hover_dates, see_through, x_axis, x_of
from .base import AxisDef, ChannelDef, ChartKind, OptionDef, Traces
from .binder import Bound, BoundSeries, Problem
from .columns import columns_of
from .line import OVER_TIME

#: A stack has no hole: a hole would cut through the series above it as well (Q15).
ZERO_IN_A_STACK = N_("An empty cell counts as 0 in a stacked area")


def _stacked(bound: Bound, number: int, one: BoundSeries, x: list) -> list[dict]:
    colour = series_fill(number).colour
    trace = {
        "type": "scatter",
        "name": one.name,
        "x": x,
        "y": [0.0 if value is None else value for value in one.values],
        "mode": "lines+markers" if len(x) == 1 else "lines",
        "stackgroup": "one",
        "line": {"color": colour, "width": 1},
        "fillcolor": see_through(colour, 0.8),
    }
    hover_dates(bound, trace)
    return [trace]


def _runs(values: tuple[float | None, ...]) -> list[list[int]]:
    """The places of the values that follow each other without a gap."""
    runs: list[list[int]] = []
    for index, value in enumerate(values):
        if value is None:
            continue
        if runs and runs[-1][-1] == index - 1:
            runs[-1].append(index)
        else:
            runs.append([index])
    return runs


def _overlapping(bound: Bound, number: int, one: BoundSeries, x: list) -> list[dict]:
    """Each run of values its own area, so that nothing is filled across a gap (Plotly would); one entry in the
    legend for them all."""
    colour = series_fill(number).colour
    traces = []
    for turn, run in enumerate(_runs(one.values) or [[]]):
        trace = {
            "type": "scatter",
            "name": one.name,
            "x": [x[index] for index in run],
            "y": [one.values[index] for index in run],
            "mode": "lines+markers" if len(run) == 1 else "lines",
            "fill": "tozeroy",
            "line": {"color": colour, "width": 1.5},
            "fillcolor": see_through(colour, 0.35),
            "legendgroup": f"s{number}",
            "showlegend": turn == 0,
        }
        hover_dates(bound, trace, [bound.categories[index] for index in run])
        traces.append(trace)
    return traces


def _draw(bound: Bound, options: Mapping[str, bool], axis_titles: Mapping[str, str]) -> Traces:
    x = x_of(bound)
    way = _stacked if options["stacked"] else _overlapping
    traces = [trace for number, one in enumerate(bound.series) for trace in way(bound, number, one, x)]
    layout = {
        "xaxis": x_axis(bound, axis_titles["x"], padded=True),
        "yaxis": {"title": {"text": axis_titles["y"]}, "showgrid": options["gridlines"]},
    }
    gaps = options["stacked"] and any(value is None for one in bound.series for value in one.values)
    return Traces(traces, layout, legend=len(bound.series) > 1, problems=(Problem(ZERO_IN_A_STACK),) if gaps else ())


AREA = ChartKind(
    id="area",
    purpose=OVER_TIME,
    name=N_("Area"),
    channels=(
        ChannelDef("category", N_("Category"), leads=True, along="time"),
        ChannelDef("value", N_("Value"), many=True, accepts=frozenset({"number"}), missing="gap"),
    ),
    options=(OptionDef("gridlines", N_("Gridlines"), default=True), OptionDef("stacked", N_("Stacked"), default=True)),
    axes=(AxisDef("x", N_("X axis"), "category"), AxisDef("y", N_("Y axis"), "value")),
    colours="categorical",
    files={"xlsx": "native", "ods": "native"},
    print_as="svg",
    module="basic",
    sample=columns_of(
        ("", "category", ("A", "B", "C", "D")),
        ("1", "number", (12.0, 18.0, 15.0, 24.0)),
        ("2", "number", (8.0, 10.0, 12.0, 9.0)),
    ),
    draw=_draw,
)
