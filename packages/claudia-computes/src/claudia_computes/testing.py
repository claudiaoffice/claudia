"""Chart definitions for the tests of every package, said flat: ``a_chart("c1", range=…, x_title="Region")`` and, as
plain data for the wire, ``chart_definition(source="Sales")``."""

from __future__ import annotations

from typing import Any

from .charts import ChartSource, ChartSpec, Subplot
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
    x_title: str = "",
    y_title: str = "",
    legend: bool = True,
    gridlines: bool = True,
) -> ChartSpec:
    """A chart of one subplot."""
    read = ChartSource(range, source, source_scope, series_in, header_row)
    subplot = Subplot(read, kind, {"gridlines": gridlines}, {"x": x_title, "y": y_title})
    return ChartSpec(spec_id, (subplot,), title, legend)


def chart_definition(kind: str = "bar", **flat: Any) -> dict:
    """What a client sends for a chart of one subplot: without id and format, and only what ``flat`` says."""
    renamed = {"source": "name", "source_scope": "scope"}
    reads = ("range", "source", "source_scope", "series_in", "header_row")
    subplot: dict = {"source": {renamed.get(key, key): flat[key] for key in reads if key in flat}, "kind": kind}
    if "gridlines" in flat:
        subplot["options"] = {"gridlines": flat["gridlines"]}
    titles = {key[0]: flat[key] for key in ("x_title", "y_title") if key in flat}
    if titles:
        subplot["axis_titles"] = titles
    return {"subplots": [subplot], **{key: flat[key] for key in ("title", "legend") if key in flat}}
