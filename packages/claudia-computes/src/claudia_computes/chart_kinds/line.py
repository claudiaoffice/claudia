"""The line chart: how values change over time (E6.33 slice B, D1920, D1924, D1925)."""

from __future__ import annotations

from collections.abc import Mapping

from claudia_core import N_

from ..chart_colours import OUTLINE
from .along import end_names, hover_dates, lone, x_axis, x_of
from .base import AxisDef, ChannelDef, ChartKind, OptionDef, OptionValue, Traces
from .binder import Bound
from .columns import columns_of

#: The purpose line and area share.
OVER_TIME = N_("Show change over time")


def _draw(bound: Bound, options: Mapping[str, OptionValue], axis_titles: Mapping[str, str]) -> Traces:
    x = x_of(bound)
    traces: list[dict] = []
    for one, look in zip(bound.series, bound.looks, strict=True):
        colour = look.colour
        trace: dict = {
            "type": "scatter",
            "name": one.name,
            "x": x,
            "y": list(one.values),
            "mode": "lines",
            "connectgaps": False,
            "line": {"color": colour, "width": 2} | ({"dash": look.dash} if look.mark else {}),
        }
        if look.outline:  # (a dark edge each side: a wider dark line under it, D1928)
            edge = {"line": {"color": OUTLINE, "width": 4}, "showlegend": False, "hoverinfo": "skip"}
            traces.append({**trace, **edge})
        alone = lone(one.values)
        if options["markers"] or any(alone):  # (a value without a neighbour is a dot, or nothing at all)
            sizes = 6 if options["markers"] else [6 if dot else 0 for dot in alone]
            trace |= {"mode": "lines+markers", "marker": {"color": colour, "size": sizes}}
        hover_dates(bound, trace)
        traces.append(trace)
    layout: dict = {
        "xaxis": x_axis(bound, axis_titles["x"], padded=True),
        "yaxis": {"title": {"text": axis_titles["y"]}, "showgrid": options["gridlines"]},
    }
    named = options["end_names"] and bool(bound.series)
    if named:
        layout["annotations"], layout["margin"] = end_names(bound, x)
    return Traces(traces, layout, legend=len(bound.series) > 1 and not named)


LINE = ChartKind(
    id="line",
    purpose=OVER_TIME,
    name=N_("Line"),
    channels=(
        ChannelDef("category", N_("Category"), leads=True, along="time"),
        ChannelDef("value", N_("Value"), many=True, accepts=frozenset({"number"}), missing="gap"),
    ),
    options=(
        OptionDef("gridlines", N_("Gridlines"), default=True),
        OptionDef("markers", N_("Markers"), default=False),
        OptionDef(
            "end_names", N_("Names at the ends of lines"), default=None, automatic=lambda bound: len(bound.series) > 1
        ),
    ),
    axes=(AxisDef("x", N_("X axis"), "category"), AxisDef("y", N_("Y axis"), "value")),
    colours="categorical",
    files={"xlsx": "native", "ods": "native"},
    print_as="svg",
    module="basic",
    sample=columns_of(
        ("", "category", ("A", "B", "C", "D")),
        ("1", "number", (12.0, 18.0, 15.0, 24.0)),
        ("2", "number", (20.0, 14.0, 22.0, 19.0)),
    ),
    draw=_draw,
    same_colour=N_("{series} has the same colour as {first} and is dashed"),
)
