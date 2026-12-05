"""The box chart: how the values of each group spread (E6.33 #607, D1940, D1943, D1944).

Raw values, grouped by a column: one box per group, in the order the groups first appear. Quartiles by Excel's
inclusive method and whiskers at 1.5 times the box's height, so that Excel's box and whisker chart draws the same box
(D1941); a value beyond a whisker is a dot. One column of values: a box takes its group's colour as a pie slice does;
several: a box takes its column's, the columns side by side within each group."""

from __future__ import annotations

from collections.abc import Mapping

from claudia_core import N_

from ..chart_colours import OUTLINE, NameCell, colouring
from .base import AxisDef, ChannelDef, ChartKind, OptionDef, OptionValue, Traces
from .binder import Bound
from .columns import columns_of


def _box(name: str, values: list[float | None], colour: str, outline: bool, x: list[str] | None = None) -> dict:
    places: list[str | None] = list(x) if x is not None else [None] * len(values)
    kept = [(value, at) for value, at in zip(values, places, strict=True) if value is not None]
    trace: dict = {
        "type": "box",
        "name": name,
        "y": [value for value, _ in kept],
        "boxpoints": "outliers",
        "quartilemethod": "inclusive",
        "marker": {"color": colour},
        "line": {"color": OUTLINE if outline else colour, "width": 1.5},
    }
    if x is not None:
        trace["x"] = [at for _, at in kept]
    return trace


def groups_of(bound: Bound) -> tuple[list[str], list[tuple[str, NameCell | None]]]:
    """The group of each row, and the name cell of each group in the order the groups first appear."""
    (column,) = bound.channels.get("group", ()) or (None,)
    if column is None:
        return [], []
    names = [column.text_at(index) or "" for index in range(len(column.values))]
    cells = column.cells or (None,) * len(names)
    first: dict[str, NameCell | None] = {}
    for name, cell in zip(names, cells, strict=True):
        first.setdefault(name, cell)
    return names, list(first.items())


def _draw(bound: Bound, options: Mapping[str, OptionValue], axis_titles: Mapping[str, str]) -> Traces:
    if not bound.series:
        return Traces([], {}, legend=False)
    rows, groups = groups_of(bound)
    traces: list[dict] = []
    if rows and len(bound.series) == 1:  # (a box for each group, in the group's colour)
        (one,) = bound.series
        looks = colouring([cell for _, cell in groups]).looks
        for (name, _), look in zip(groups, looks, strict=True):
            values = [value if group == name else None for group, value in zip(rows, one.values, strict=True)]
            traces.append(_box(name, values, look.colour, look.outline))
    else:
        for one, look in zip(bound.series, bound.looks, strict=True):
            traces.append(_box(one.name, list(one.values), look.colour, look.outline, rows or None))
    layout = {
        "xaxis": {"title": {"text": axis_titles["x"]}, "showgrid": False},
        "yaxis": {"title": {"text": axis_titles["y"]}, "showgrid": bool(options["gridlines"]), "zeroline": False},
        "boxmode": "group",
    }
    return Traces(traces, layout, legend=len(traces) > 1 and not (rows and len(bound.series) == 1))


BOX = ChartKind(
    id="box",
    purpose=N_("See a distribution"),
    name=N_("Box"),
    channels=(
        ChannelDef("value", N_("Value"), many=True, accepts=frozenset({"number"}), missing="gap"),
        ChannelDef("group", N_("Group"), required=False, accepts=frozenset({"category"}), same_as="category"),
    ),
    options=(OptionDef("gridlines", N_("Gridlines"), default=True),),
    axes=(AxisDef("x", N_("X axis"), "group"), AxisDef("y", N_("Y axis"), "value")),
    colours="categorical",
    files={"xlsx": "native", "ods": "picture"},
    print_as="svg",
    module="basic",
    sample=columns_of(("1", "number", (2.0, 3.0, 3.5, 4.0, 4.2, 5.0, 5.5, 6.0, 7.5, 12.0))),
    draw=_draw,
    pictures=("xlsx", "ods"),
    same_colour=N_("{series} has the same colour as {first}"),
)
