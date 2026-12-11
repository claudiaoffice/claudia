"""Chart definitions for the tests of every package, said flat: ``a_chart("c1", range=…, x_title="Region")`` and, as
plain data for the wire, ``chart_definition(source="Sales")``."""

from __future__ import annotations

from typing import Any

from .chart_kinds import CATALOGUE, OptionValue, Pointer
from .charts import ChartSource, ChartSpec, Subplot
from .names import id_of
from .refs import RangeRef, SheetId


def a_chart(  # noqa: PLR0913 (a chart's definition, flat)
    spec_id: str = "c1",
    kind: str = "bar",
    *,
    range: RangeRef | None = None,
    source: str = "",
    source_scope: SheetId | None = None,
    series_in: str = "columns",
    header_row: bool = True,
    title: str = "",
    x_title: str | None = "",
    y_title: str | None = "",
    legend: bool = True,
    gridlines: bool = True,
    channels: dict[str, tuple[Pointer | None, ...]] | None = None,
    options: dict[str, OptionValue] | None = None,
) -> ChartSpec:
    """A chart of one subplot, without axis titles. ``source`` is a name that was given no id of its own; ``options``
    are those of the kind beside the gridlines, which go only to a kind that has them."""
    read = ChartSource(range, id_of(source_scope, source) if source else "", series_in, header_row)
    entry = CATALOGUE[kind]
    grid = {"gridlines": gridlines} if any(option.id == "gridlines" for option in entry.options) else {}
    titles = {axis: title for axis, title in (("x", x_title), ("y", y_title)) if any(a.id == axis for a in entry.axes)}
    subplot = Subplot(read, kind, {**grid, **(options or {})}, titles, channels or {})
    return ChartSpec(spec_id, (subplot,), title, legend)


def chart_definition(kind: str = "bar", **flat: Any) -> dict:
    """What a client sends for a chart of one subplot: without id and format, and only what ``flat`` says. ``named`` is
    the id of a name; ``source`` a name that was given no id of its own."""
    reads = ("range", "named", "series_in", "header_row")
    if "source" in flat:
        flat = {**flat, "named": id_of(None, flat["source"])}
    subplot: dict = {"source": {key: flat[key] for key in reads if key in flat}, "kind": kind}
    if "channels" in flat:
        subplot["channels"] = flat["channels"]
    if "gridlines" in flat or "options" in flat:
        subplot["options"] = {
            **({"gridlines": flat["gridlines"]} if "gridlines" in flat else {}),
            **flat.get("options", {}),
        }
    titles = {key[0]: flat[key] for key in ("x_title", "y_title") if key in flat}
    if titles:
        subplot["axis_titles"] = titles
    return {"subplots": [subplot], **{key: flat[key] for key in ("title", "legend") if key in flat}}
