"""The bar charts whose figure and files are recorded (D1866), each said in a flat form of its own, so that the cases
stay as they are when the stored format of a chart changes."""

from __future__ import annotations

from claudia_computes import (
    CellAnchor,
    CellRef,
    ChartSource,
    ChartSpec,
    NamedRange,
    NumberFormat,
    ObjectBody,
    PivotDefinition,
    PivotEntry,
    RangeRef,
    Sheet,
    SheetId,
    Subplot,
    ValueField,
    VisualObject,
    WorkbookModel,
    content_of,
)
from claudia_computes.names import id_of
from claudia_core import StyleDef

S1 = SheetId("s1")
DEFAULTS = {
    "source": "",
    "series_in": "columns",
    "header_row": True,
    "title": "",
    "x_title": "",
    "y_title": "",
    "legend": True,
    "gridlines": True,
}


def _range(r0: int, c0: int, r1: int, c1: int) -> RangeRef:
    return RangeRef(CellRef(r0, c0, S1), CellRef(r1, c1, S1))


#: The name of a case, the cells (or ``None``: the table "Sales") and what it says beyond :data:`DEFAULTS`.
CASES: dict[str, tuple[tuple[int, int, int, int] | None, dict]] = {
    "one_series": ((0, 0, 3, 1), {}),
    "four_series_with_titles": (
        (0, 0, 3, 4),
        {"title": "Sales & more", "x_title": "Region <x>", "y_title": "Euro €"},
    ),
    "series_in_rows": ((0, 0, 3, 3), {"series_in": "rows"}),
    "series_in_rows_without_a_header": ((1, 0, 3, 3), {"series_in": "rows", "header_row": False}),
    "no_header_row": ((1, 0, 3, 2), {"header_row": False}),
    "no_legend_no_gridlines": ((0, 0, 3, 2), {"legend": False, "gridlines": False}),
    "one_row": ((1, 0, 1, 3), {}),
    "one_column": ((0, 1, 3, 1), {}),
    "one_cell": ((1, 1, 1, 1), {}),
    "text_error_truth_and_empty_cells": ((0, 0, 7, 2), {}),
    "a_named_table": (None, {"title": "Sales"}),
    "five_series": ((0, 0, 3, 5), {}),
    "nine_series": ((0, 0, 3, 9), {}),
    # what the first recordings had none of (slice A): a column of texts, dates as categories and as values, a pivot
    "a_column_of_texts": ((20, 0, 23, 3), {}),
    "dates_as_categories": ((30, 0, 32, 1), {}),
    "dates_as_values": ((30, 1, 32, 3), {}),
    "a_pivot_table": (None, {"source": "ByManager"}),
}
#: The cases that need more than the regions and their measures.
DEALS_AND_DAYS = {"a_column_of_texts", "dates_as_categories", "dates_as_values", "a_pivot_table"}


def a_spec(case: str) -> ChartSpec:
    cells, said = CASES[case]
    f = {**DEFAULTS, **said}
    where = {"named": id_of(None, f["source"] or "Sales")} if cells is None else {"range": _range(*cells)}
    source = ChartSource(**where, series_in=f["series_in"], header_row=f["header_row"])
    options, titles = {"gridlines": f["gridlines"]}, {"x": f["x_title"], "y": f["y_title"]}
    return ChartSpec("c1", (Subplot(source, "bar", options, titles),), f["title"], f["legend"])


def said_by(spec: ChartSpec) -> dict:
    """A definition in the flat form of the cases."""
    one = spec.subplot
    area = one.source.range
    return {
        "cells": None if area is None else [area.first.row, area.first.col, area.last.row, area.last.col],
        "source": next((name for name in ("Sales", "ByManager") if one.source.named == id_of(None, name)), ""),
        "series_in": one.source.series_in,
        "header_row": one.source.header_row,
        "title": spec.title,
        "x_title": one.axis_titles["x"] or "",
        "y_title": one.axis_titles["y"] or "",
        "legend": spec.legend,
        "gridlines": one.options["gridlines"],
    }


def _put(model: WorkbookModel, sheet: Sheet, row: int, rows: list[list]) -> None:
    for r, line in enumerate(rows, start=row):
        for c, value in enumerate(line):
            model.store(sheet, r, c, content_of(value))


def _deals_and_days(model: WorkbookModel, sheet: Sheet) -> None:
    """The table Deals with a column of texts, a pivot table of it, and days shown as dates beside numbers."""
    deals = [["East", "Kim", 300, 200], ["West", "Lee", 120, 90], ["North", "Kim", 70, 60]]
    _put(model, sheet, 20, [["Region", "Manager", "Amount", "Costs"], *deals])
    model.names.put(NamedRange("Deals", None, _range(20, 0, 23, 3), header=True))
    _put(model, sheet, 30, [["Day", "Amount", "Costs", "Paid"], [46082, 3, 2, 46090], [46083, 4, 1, 46091]])
    model.number_formats.add(NumberFormat("date", "Day", "dd.mm.yyyy"))
    model.styles.add(StyleDef("day", "Day", "Shows a day.", "body-text", {}, number_format="date"))
    for col in (0, 3):
        model.sheets[S1].cell_styles.replace("words", "range", (31, col, 32, col), [((31, col, 32, col), "day")])
    definition = PivotDefinition("Deals", ("Region",), ("Manager",), (ValueField("Amount"),))
    model.pivots.put("ByManager", PivotEntry("ByManager", definition))
    model.store(sheet, 40, 0, {"t": "formula", "v": 'PIVOT("ByManager")'})
    model.names.put(NamedRange("ByManager", None, anchor=(S1, 40, 0), header=True))


def a_workbook(case: str) -> WorkbookModel:
    """Regions down, nine measures across; below them a text, an error, a truth value and an empty row."""
    model = WorkbookModel()
    sheet = Sheet(S1, "Data")
    model.add_sheet(sheet, None)
    for column in range(1, 10):
        model.store(sheet, 0, column, {"t": "text", "v": f"M{column}"})
    model.store(sheet, 0, 0, {"t": "text", "v": "Region"})
    for row, region in enumerate(("North", "Süd & <East>", "West"), start=1):
        model.store(sheet, row, 0, {"t": "text", "v": region})
        for column in range(1, 10):
            model.store(sheet, row, column, {"t": "int", "v": row * 100 + column})
    model.store(sheet, 4, 1, {"t": "text", "v": "n/a"})
    model.store(sheet, 5, 1, {"t": "formula", "v": "1/0"})
    model.store(sheet, 6, 1, {"t": "bool", "v": True})
    model.store(sheet, 7, 2, {"t": "float", "v": 2.5})
    if case in DEALS_AND_DAYS:
        _deals_and_days(model, sheet)
    model.calculate_loaded()
    if CASES[case][0] is None:
        model.names.put(NamedRange("Sales", None, _range(0, 0, 3, 2), header=True))
    model.charts.define(a_spec(case))
    body = ObjectBody("o1", "chart", 480, 300, "plain-image", ref="c1", description="")
    model.insert_object(VisualObject(body, CellAnchor(S1, 10, 1)))
    return model
