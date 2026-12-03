"""What the tests of charts share: a table, a chart of it, and what the chart draws and says."""

from __future__ import annotations

from conftest import S1

from claudia_computes import NumberFormat, SetCellStyle
from claudia_computes.charts import Reader
from claudia_computes.refs import SheetId, parse_range_ref
from claudia_computes.testing import a_chart
from claudia_core import DefineAsset, StyleDef

SALES = {
    "A1": "Region", "B1": "Manager", "C1": "Amount", "D1": "Costs",
    "A2": "East", "B2": "Kim", "C2": 300, "D2": 200,
    "A3": "West", "B3": "Lee", "C3": 120, "D3": 90,
    "A4": "North", "B4": "Kim", "C4": 70, "D4": 60,
}  # fmt: skip


def area(text: str):
    return parse_range_ref(text).resolved(SheetId(S1))


def put(doc, source="Sales", **flat) -> None:
    """Put the chart c1 into the document, of the table ``source`` unless ``range`` says some cells."""
    where = {"range": area(flat.pop("range"))} if "range" in flat else {"source": source}
    doc.execute(DefineAsset("chart", a_chart("c1", **where, **flat).to_data()), author="ana")


def drawing(doc, reader: Reader | None = None):
    return doc.model.chart_drawing("c1", reader or Reader())


def series(doc) -> dict:
    return {trace["name"]: trace["y"] for trace in drawing(doc).figure["data"]}


def categories(doc) -> list[str]:
    return drawing(doc).figure["data"][0]["x"]


def said(doc) -> list[str]:
    return [problem.said() for problem in drawing(doc).problems]


def left_out(doc) -> list[str | None]:
    return [column.header for column in drawing(doc).bound.left_out]


def date_format(doc, area: str, code: str, style: str = "day") -> None:
    """Show the cells of ``area`` through ``code``."""
    if style not in doc.model.styles:
        doc.model.number_formats.add(NumberFormat(style, style.title(), code))
        doc.model.styles.add(StyleDef(style, style.title(), "", "body-text", {}, number_format=style))
    cells = parse_range_ref(area)
    where = cells.first.row, cells.first.col, cells.last.row, cells.last.col
    doc.execute(SetCellStyle.put(SheetId(S1), "words", where, style), author="ana")
