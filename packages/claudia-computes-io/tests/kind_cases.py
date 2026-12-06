"""The charts of every kind but bar whose figure and files are recorded (E6.33 slice B, #607; D1866, D1921), as the bar
charts of ``bar_cases`` are: each case in a flat form of its own, so that the cases stay as they are when the stored
format of a chart changes. One sheet holds every table the cases read."""

from __future__ import annotations

from claudia_computes import (
    CellAnchor,
    CellRef,
    ChartSource,
    ChartSpec,
    NumberFormat,
    ObjectBody,
    RangeRef,
    Sheet,
    SheetId,
    Subplot,
    VisualObject,
    WorkbookModel,
    content_of,
)
from claudia_computes.chart_kinds import CATALOGUE
from claudia_core import StyleDef

S1 = SheetId("s1")
DEFAULTS = {"series_in": "columns", "header_row": True, "title": "", "x_title": "", "y_title": "", "legend": True}

#: The tables, each at its corner: its rows, the first the headers. A date is a number shown as "d mmm".
TABLES: dict[str, tuple[tuple[int, int], list[list]]] = {
    "Monthly": ((0, 0), [["Month", "East", "West"], ["Jan", 300, 100], ["Feb", 120, 200], ["Mar", None, 180],
                         ["Apr", 90, 150]]),
    "Odd": ((0, 4), [["Month", "East", "West"], ["Jan", 300, 100], ["Feb", "–", 200], ["Mar", "=1/0", 180],
                     ["Apr", True, 150], ["May", None, 120]]),
    "Lone": ((0, 8), [["Month", "East", "West"], ["Jan", 300, 100], ["Feb", None, 200], ["Mar", 50, 180],
                      ["Apr", None, 150]]),
    "Days": ((10, 0), [["Day", "Amount"], [46083, 300], [46084, 120], [46090, 90]]),
    "Unsorted": ((10, 3), [["Day", "Amount"], [46083, 300], [46093, 120], [46090, 90]]),
    "Sales": ((10, 6), [["Region", "Manager", "Amount", "Costs"], ["East", "Kim", 300, 200], ["West", "Lee", 120, 90],
                        ["North", "Kim", 70, 60]]),
    "Measures": ((20, 0), [["Size", "Weight", "Price"], [1.5, 20, 300], [2, 26, 330], [3.5, 31, 410], [5, 30, 520]]),
    "Gappy": ((20, 4), [["Amount", "Costs"], [300, 200], ["n/a", 90], [70, 60]]),
    "Long": ((20, 7), [["Month", "Region", "Amount"], ["Jan", "East", 300], ["Jan", "West", 120], ["Feb", "East", 70],
                       ["Mar", "West", 90]]),
    # (slice C: names with styles of their own, and more series than colours)
    "Coloured": ((0, 12), [["Month", "Revenue", "Cost", "Profit", "Tax"], ["Jan", 300, 200, 100, 40],
                           ["Feb", 180, 120, 60, 25], ["Mar", 240, 150, 90, 30]]),
    "Ten": ((40, 0), [["Month", *(f"S{n}" for n in range(1, 11))], ["Jan", *range(10, 110, 10)],
                      ["Feb", *range(15, 115, 10)]]),
    # (#607: pie, histogram, box and heatmap)
    "Share": ((50, 0), [["Product", "Sales", "Costs"], ["Tea", 500, 300], ["Coffee", 300, 200], ["Juice", 150, 90],
                        ["Water", 50, 20]]),
    "Shares": ((50, 4), [["Product", "Sales"], *([f"P{n}", 100 - n] for n in range(10))]),
    "Negative": ((50, 7), [["Product", "Sales"], ["Tea", 500], ["Coffee", -300], ["Juice", 150]]),
    "Visits": ((62, 0), [["Region", "Minutes", "Age"], ["East", 12, 34], ["East", 15, 41], ["East", 40, 29],
                         ["West", 8, 52], ["West", 9, 47], ["West", 11, 38], ["North", 22, 61], ["North", 25, 33]]),
    "Hours": ((62, 4), [["Day", "Morning", "Noon", "Evening"], ["Mon", 3, 8, 5], ["Tue", 4, None, 6],
                        ["Wed", 2, 9, 7]]),
    "Signed": ((62, 9), [["Day", "Morning", "Noon"], ["Mon", -4, 8], ["Tue", 0, 5]]),
    "Spread": ((62, 13), [["Minutes", "Age"], [12, 34], [15, 41], [40, 29], [8, 52], [9, 47], [11, 38], [22, 61],
                          [25, 33]]),
}  # fmt: skip
DATED = {"Days", "Unsorted"}
#: The styles the coloured cases give names (E6.33 slice C, D1878): two of one background, and one hard to see.
NAME_STYLES = {"money-in": "#2E7D32", "income": "#2E7D32", "sunny": "#FFF59D"}

#: The name of a case of each kind: the table, the cells of it if not all, and what it says beyond :data:`DEFAULTS`.
CASES: dict[str, dict[str, tuple[str, dict]]] = {
    "line": {
        "gaps": ("Monthly", {}),
        "text_error_truth_and_empty_cells": ("Odd", {}),
        "one_series": ("Monthly", {"columns": 2}),
        "one_row": ("Monthly", {"rows": 2}),
        "a_value_without_a_neighbour": ("Lone", {}),
        "dates": ("Days", {}),
        "dates_out_of_order": ("Unsorted", {}),
        "markers_and_a_legend_with_titles": (
            "Monthly",
            {"options": {"markers": True, "end_names": False}, "title": "Sales", "x_title": "Month", "y_title": "€"},
        ),
        "split_is_a_loss": ("Long", {"channels": {"category": (0,), "value": (2,), "split": (1,)}}),
    },
    "area": {
        "stacked_with_a_gap": ("Monthly", {}),
        "overlapping_with_a_gap": ("Monthly", {"options": {"stacked": False}}),
        "text_error_truth_and_empty_cells": ("Odd", {}),
        "one_row": ("Monthly", {"rows": 2}),
        "dates": ("Days", {}),
        "titles_without_gridlines_or_legend": (
            "Monthly",
            {"options": {"gridlines": False}, "legend": False, "title": "Sales", "x_title": "Month", "y_title": "€"},
        ),
        "split_is_a_loss": ("Long", {"channels": {"category": (0,), "value": (2,), "split": (1,)}}),
    },
    "scatter": {
        "texts_left_out": ("Sales", {}),
        "several_y": ("Measures", {}),
        "a_text_in_x": ("Gappy", {}),
        "dates_as_x": ("Days", {}),
        "lines_and_titles": ("Measures", {"options": {"lines": True}, "x_title": "Size", "y_title": "Weight"}),
        "no_header_row": ("Measures", {"header_row": False, "first": 1}),
        "split_is_a_loss": ("Sales", {"channels": {"y": (3,), "split": (1,)}}),
    },
    "pie": {
        "one_column": ("Share", {"columns": 2}),
        "donut": ("Share", {"columns": 2, "options": {"hole": True}}),
        "a_negative_value_has_no_slice": ("Negative", {}),
        "ten_rows_and_other": ("Shares", {}),
    },
    "histogram": {
        "automatic_bins": ("Spread", {"columns": 1}),
        "a_width_of_5_in_percent": (
            "Spread",
            {"columns": 1, "options": {"bin_width": 5, "show_as": "percent"}},
        ),
        "two_columns": ("Spread", {}),
    },
    "box": {
        "by_group": ("Visits", {"channels": {"value": (2,), "group": (0,)}}),
        "two_columns_by_group": ("Visits", {"channels": {"value": (1, 2), "group": (0,)}}),
        "without_a_group": ("Spread", {}),
    },
    "heatmap": {
        "a_table": ("Hours", {}),
        "both_signs": ("Signed", {}),
    },
}

#: The cases of the colours of series (E6.33 slice C, D1878, D1879, D1928), of every kind: Cost hard to see on white,
#: Profit and Tax with two styles of one background; and ten series by position, the ninth and tenth marked.
#: ``names`` gives the header of a column of the table (by its place in it) a style.
COLOUR_CASES: dict[str, dict[str, tuple[str, dict]]] = {
    kind: {
        "one_hard_to_see_and_two_of_one_background": (
            "Coloured",
            {"names": {2: "sunny", 3: "money-in", 4: "income"}},
        ),
        "ten_series_by_position": ("Ten", {}),
    }
    for kind in ("bar", "line", "area", "scatter")
}


def case_of(kind: str, name: str) -> tuple[str, dict]:
    """A case of a kind, of :data:`CASES` or :data:`COLOUR_CASES`."""
    return CASES.get(kind, {}).get(name) or COLOUR_CASES[kind][name]


def _cells(case: tuple[str, dict]) -> RangeRef:
    table, said = case
    (row, col), rows = TABLES[table]
    last_row = row + said.get("rows", len(rows)) - 1
    last_col = col + said.get("columns", len(rows[0])) - 1
    return RangeRef(CellRef(row + said.get("first", 0), col, S1), CellRef(last_row, last_col, S1))


def a_spec(kind: str, name: str) -> ChartSpec:
    table, said = case_of(kind, name)
    f = {**DEFAULTS, **said}
    source = ChartSource(_cells((table, said)), series_in=f["series_in"], header_row=f["header_row"])
    axes = {axis.id for axis in CATALOGUE[kind].axes}
    titles = {axis: title for axis, title in (("x", f["x_title"]), ("y", f["y_title"])) if axis in axes}
    subplot = Subplot(source, kind, f.get("options", {}), titles, f.get("channels", {}))
    return ChartSpec("c1", (subplot,), f["title"], f["legend"])


def said_by(spec: ChartSpec) -> dict:
    """A definition in the flat form of the cases."""
    one = spec.subplot
    area = one.source.range
    return {
        "kind": one.kind,
        "cells": None if area is None else [area.first.row, area.first.col, area.last.row, area.last.col],
        "series_in": one.source.series_in,
        "header_row": one.source.header_row,
        "title": spec.title,
        "x_title": one.axis_titles.get("x") or "",
        "y_title": one.axis_titles.get("y") or "",
        "legend": spec.legend,
        "options": dict(one.options),
    }


def a_workbook(kind: str, name: str, *, apart: bool = False) -> WorkbookModel:
    """Every table on the sheet Data, and the chart of the case below them; ``apart``: on a sheet of its own before
    Data, at its corner (for a picture of the first page)."""
    model = WorkbookModel()
    sheet = Sheet(S1, "Data")
    model.add_sheet(sheet, None)
    for (row, col), rows in TABLES.values():
        for r, line in enumerate(rows, start=row):
            for c, value in enumerate(line, start=col):
                if value is not None:
                    model.store(sheet, r, c, content_of(value))
    model.number_formats.add(NumberFormat("dm", "Day", "d mmm"))
    model.styles.add(StyleDef("day", "Day", "Shows a day.", "body-text", {}, number_format="dm"))
    for table in DATED:
        (row, col), rows = TABLES[table]
        cells = (row + 1, col, row + len(rows) - 1, col)
        sheet.cell_styles.replace("words", "range", cells, [(cells, "day")])
    table, said = case_of(kind, name)
    for style_id, colour in NAME_STYLES.items():
        model.styles.add(StyleDef(style_id, style_id.title(), "", "body-text", {"background-color": colour}))
    (row, col), _ = TABLES[table]
    for place, style_id in said.get("names", {}).items():
        cell = (row, col + place, row, col + place)
        sheet.cell_styles.replace("box", "range", cell, [(cell, style_id)])
    model.calculate_loaded()
    model.charts.define(a_spec(kind, name))
    body = ObjectBody("o1", "chart", 480, 300, "plain-image", ref="c1", description="")
    if apart:
        model.add_sheet(Sheet(SheetId("s0"), "Chart"), 0)
    model.insert_object(VisualObject(body, CellAnchor(SheetId("s0"), 0, 0) if apart else CellAnchor(S1, 30, 1)))
    return model


assert set(CASES) == set(CATALOGUE) - {"bar"}, "every kind but bar (bar_cases) has its cases"
