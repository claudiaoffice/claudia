"""The bar chart: categories side by side (E6.6)."""

from __future__ import annotations

from collections.abc import Mapping

from claudia_core import N_

from ..chart_colours import series_fill
from .base import AxisDef, ChannelDef, ChartKind, OptionDef, Traces
from .data import ChartSeries, SeriesData, read_series


def _draw(data: SeriesData, options: Mapping[str, bool], axis_titles: Mapping[str, str]) -> Traces:
    traces: list[dict] = [
        {
            "type": "bar",
            "name": one.name,
            "x": list(data.categories),
            "y": list(one.values),
            "marker": series_fill(i).plotly(),
        }
        for i, one in enumerate(data.series)
    ]
    layout = {
        "xaxis": {"title": {"text": axis_titles["x"]}, "showgrid": False},
        "yaxis": {"title": {"text": axis_titles["y"]}, "showgrid": options["gridlines"]},
        "barmode": "group",
        "bargap": 0.2,
        "bargroupgap": 0.1,
    }
    return Traces(traces, layout, legend=len(data.series) > 1)  # (a single series needs no legend box)


BAR = ChartKind(
    id="bar",
    purpose=N_("Compare categories"),
    name=N_("Bar"),
    channels=(ChannelDef("category", N_("Category")), ChannelDef("value", N_("Value"), many=True)),
    options=(OptionDef("gridlines", N_("Gridlines"), default=True),),
    axes=(AxisDef("x", N_("X axis")), AxisDef("y", N_("Y axis"))),
    colours="categorical",
    files={"xlsx": "native", "ods": "native"},
    print_as="svg",
    module="basic",
    sample=SeriesData(("A", "B", "C"), (ChartSeries("1", (30.0, 18.0, 24.0)), ChartSeries("2", (22.0, 26.0, 12.0)))),
    read=read_series,
    draw=_draw,
)
