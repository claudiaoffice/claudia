"""The bar chart: categories side by side (E6.6)."""

from __future__ import annotations

from collections.abc import Mapping

from claudia_core import N_

from ..chart_colours import OUTLINE, SeriesLook
from .base import AxisDef, ChannelDef, ChartKind, OptionDef, OptionValue, Traces
from .binder import Bound
from .columns import columns_of


def marker(look: SeriesLook) -> dict:
    """A bar's fill as Plotly's ``marker`` says it: its colour, its hatch and its dark outline (D1928)."""
    found: dict = {"color": look.colour}
    if look.pattern:
        found["pattern"] = {"shape": look.pattern}
    if look.outline:
        found["line"] = {"color": OUTLINE, "width": 1}
    return found


def _draw(bound: Bound, options: Mapping[str, OptionValue], axis_titles: Mapping[str, str]) -> Traces:
    traces: list[dict] = [
        {
            "type": "bar",
            "name": one.name,
            "x": list(bound.categories),
            "y": list(one.values),
            "marker": marker(look),
        }
        for one, look in zip(bound.series, bound.looks, strict=True)
    ]
    x_axis: dict = {"title": {"text": axis_titles["x"]}, "showgrid": False}
    if bound.dated:  # (as the sheet writes it: Plotly would read some of them as dates of its own)
        x_axis["type"] = "category"
    layout = {
        "xaxis": x_axis,
        "yaxis": {"title": {"text": axis_titles["y"]}, "showgrid": options["gridlines"]},
        "barmode": "group",
        "bargap": 0.2,
        "bargroupgap": 0.1,
    }
    return Traces(traces, layout, legend=len(bound.series) > 1)  # (a single series needs no legend box)


BAR = ChartKind(
    id="bar",
    purpose=N_("Compare categories"),
    name=N_("Bar"),
    channels=(
        ChannelDef("category", N_("Category"), leads=True),
        ChannelDef("value", N_("Value"), many=True, accepts=frozenset({"number"})),
    ),
    options=(OptionDef("gridlines", N_("Gridlines"), default=True),),
    axes=(AxisDef("x", N_("X axis"), "category"), AxisDef("y", N_("Y axis"), "value")),
    colours="categorical",
    files={"xlsx": "native", "ods": "native"},
    print_as="svg",
    module="basic",
    sample=columns_of(
        ("", "category", ("A", "B", "C")),
        ("1", "number", (30.0, 18.0, 24.0)),
        ("2", "number", (22.0, 26.0, 12.0)),
    ),
    draw=_draw,
    same_colour=N_("{series} has the same colour as {first} and is hatched"),
)
