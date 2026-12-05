"""The heatmap: a table of numbers at a glance (E6.33 #607, D1940, D1943, D1944).

The table as it stands: the first column names the rows, the header the columns, the rest are values. One colour from
light to dark, with a colour bar; two colours meeting at grey at 0 when the values have both signs. A missing value has
no colour. The values are written in the cells up to 100 of them."""

from __future__ import annotations

from collections.abc import Mapping

from claudia_core import N_

from .base import AxisDef, ChannelDef, ChartKind, OptionDef, OptionValue, Traces
from .binder import Bound
from .columns import columns_of

#: The sequential scale, light to dark in the teal of the first series colour (D1943).
SEQUENTIAL = ((0.0, "#E6F4F1"), (1.0, "#0B5C50"))
#: The diverging scale: blue below 0, rose above, a neutral grey at 0 (D1943).
DIVERGING = ((0.0, "#1F5FAD"), (0.5, "#D9D7DE"), (1.0, "#B03060"))
#: Above this many cells the values are not written in them unless a person asks (D1944, R8).
MOST_LABELLED = 100


def _cells(bound: Bound) -> int:
    return len(bound.categories) * len(bound.series)


def _draw(bound: Bound, options: Mapping[str, OptionValue], axis_titles: Mapping[str, str]) -> Traces:
    if not bound.series:
        return Traces([], {}, legend=False)
    rows = len(bound.categories)
    z = [[one.values[index] for one in bound.series] for index in range(rows)]
    known = [value for row in z for value in row if value is not None]
    both = bool(known) and min(known) < 0 < max(known)
    trace: dict = {
        "type": "heatmap",
        "x": [one.name for one in bound.series],
        "y": list(bound.categories),
        "z": z,
        "colorscale": [list(stop) for stop in (DIVERGING if both else SEQUENTIAL)],
        "colorbar": {"thickness": 12, "outlinewidth": 0},
        "hoverongaps": False,
        "xgap": 2,
        "ygap": 2,
    }
    if both:
        trace["zmid"] = 0
    if options["values"]:
        trace["texttemplate"] = "%{z}"
    layout = {
        "xaxis": {"title": {"text": axis_titles["x"]}, "showgrid": False, "side": "top", "type": "category"},
        "yaxis": {"title": {"text": axis_titles["y"]}, "showgrid": False, "autorange": "reversed", "type": "category"},
    }
    return Traces([trace], layout, legend=False)


HEATMAP = ChartKind(
    id="heatmap",
    purpose=N_("Compare categories"),
    name=N_("Heatmap"),
    channels=(
        ChannelDef("category", N_("Row"), leads=True),
        ChannelDef("value", N_("Value"), many=True, accepts=frozenset({"number"}), missing="gap"),
    ),
    options=(
        OptionDef(
            "values", N_("Values in the cells"), default=None, automatic=lambda bound: _cells(bound) <= MOST_LABELLED
        ),
    ),
    axes=(AxisDef("x", N_("X axis"), "value"), AxisDef("y", N_("Y axis"), "category")),
    colours="sequential",
    files={"xlsx": "picture", "ods": "picture"},
    print_as="svg",
    module="basic",
    sample=columns_of(
        ("", "category", ("A", "B", "C")),
        ("1", "number", (1.0, 4.0, 2.0)),
        ("2", "number", (3.0, 5.0, 6.0)),
    ),
    draw=_draw,
    pictures=("xlsx", "ods"),
    same_colour=N_("{series} has the same colour as {first}"),
    splits=False,
)
