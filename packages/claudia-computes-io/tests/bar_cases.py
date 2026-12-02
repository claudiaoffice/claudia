"""The bar charts whose figure and files are recorded (D1866), each said in a flat form of its own, so that the cases
stay as they are when the stored format of a chart changes."""

from __future__ import annotations

from claudia_computes import (
    CellAnchor,
    CellRef,
    ChartSource,
    ChartSpec,
    NamedRange,
    ObjectBody,
    RangeRef,
    Sheet,
    SheetId,
    Subplot,
    VisualObject,
    WorkbookModel,
)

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
}


def a_spec(case: str) -> ChartSpec:
    cells, said = CASES[case]
    f = {**DEFAULTS, **said}
    where = {"name": "Sales"} if cells is None else {"range": _range(*cells)}
    source = ChartSource(**where, series_in=f["series_in"], header_row=f["header_row"])
    options, titles = {"gridlines": f["gridlines"]}, {"x": f["x_title"], "y": f["y_title"]}
    return ChartSpec("c1", (Subplot(source, "bar", options, titles),), f["title"], f["legend"])


def said_by(spec: ChartSpec) -> dict:
    """A definition in the flat form of the cases."""
    one = spec.subplot
    area = one.source.range
    return {
        "cells": None if area is None else [area.first.row, area.first.col, area.last.row, area.last.col],
        "source": one.source.name,
        "series_in": one.source.series_in,
        "header_row": one.source.header_row,
        "title": spec.title,
        "x_title": one.axis_titles["x"],
        "y_title": one.axis_titles["y"],
        "legend": spec.legend,
        "gridlines": one.options["gridlines"],
    }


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
    model.calculate_loaded()
    if CASES[case][0] is None:
        model.names.put(NamedRange("Sales", None, _range(0, 0, 3, 2), header=True))
    model.charts.define(a_spec(case))
    body = ObjectBody("o1", "chart", 480, 300, "plain-image", ref="c1", description="")
    model.insert_object(VisualObject(body, CellAnchor(S1, 10, 1)))
    return model
