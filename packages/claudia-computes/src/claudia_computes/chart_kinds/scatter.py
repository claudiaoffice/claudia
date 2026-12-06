"""The scatter chart: how two measures of the same things relate (E6.33 slice B, D1920, D1922)."""

from __future__ import annotations

from collections.abc import Mapping

from claudia_core import N_

from ..chart_colours import OUTLINE, SeriesLook
from .along import x_axis
from .base import AxisDef, ChannelDef, ChartKind, OptionDef, OptionValue, Traces
from .binder import Bound
from .columns import columns_of


def marker(look: SeriesLook, size: int) -> dict:
    """A point as Plotly's ``marker`` says it: its colour, its shape and its dark outline (D1928). A bar, the last
    shape, is drawn by its stroke."""
    found: dict = {"color": look.colour, "size": size}
    if look.mark:
        found["symbol"] = look.shape
    if look.outline:
        found["line"] = {"color": OUTLINE, "width": 1}
    elif look.shape == "line-ew":
        found["line"] = {"color": look.colour, "width": 2}
    return found


def _draw(bound: Bound, options: Mapping[str, OptionValue], axis_titles: Mapping[str, str]) -> Traces:
    places = bound.places or ()
    traces = []
    for one, look in zip(bound.series, bound.looks, strict=True):
        colour = look.colour
        points = [
            (place, value, text)
            for place, value, text in zip(places, one.values, bound.categories, strict=False)
            if place is not None and value is not None
        ]
        trace: dict = {
            "type": "scatter",
            "name": one.name,
            "x": [place for place, _, _ in points],
            "y": [value for _, value, _ in points],
            "mode": "lines+markers" if options["lines"] else "markers",
            "marker": marker(look, 7),
        }
        if options["lines"]:  # (Plotly refuses a line where there is none to draw: "did not get coerced")
            trace["line"] = {"color": colour, "width": 1.5}
        if bound.dated:
            trace |= {"text": [text for _, _, text in points], "hovertemplate": "%{text}: %{y}"}
        traces.append(trace)
    layout = {
        "xaxis": x_axis(bound, axis_titles["x"], grid=bool(options["gridlines"])),
        "yaxis": {"title": {"text": axis_titles["y"]}, "showgrid": options["gridlines"]},
    }
    return Traces(traces, layout, legend=len(bound.series) > 1)


SCATTER = ChartKind(
    id="scatter",
    purpose=N_("Show how two measures relate"),
    name=N_("Scatter"),
    channels=(
        ChannelDef("x", N_("X"), leads=True, accepts=frozenset({"number", "date"}), along="value"),
        ChannelDef("y", N_("Y"), many=True, accepts=frozenset({"number"}), missing="gap", same_as="value"),
    ),
    options=(OptionDef("gridlines", N_("Gridlines"), default=True), OptionDef("lines", N_("Lines"), default=False)),
    axes=(AxisDef("x", N_("X axis"), "x"), AxisDef("y", N_("Y axis"), "y")),
    colours="categorical",
    files={"xlsx": "native", "ods": "native"},
    print_as="svg",
    module="basic",
    sample=columns_of(
        ("1", "number", (10.0, 14.0, 18.0, 23.0, 27.0, 31.0)),
        ("2", "number", (12.0, 15.0, 13.0, 21.0, 24.0, 22.0)),
    ),
    draw=_draw,
    same_colour=N_("{series} has the same colour as {first} and is drawn in another shape"),
)
