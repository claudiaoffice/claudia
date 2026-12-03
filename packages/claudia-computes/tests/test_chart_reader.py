"""The reader of charts (E6.33 slice A, D1870, D1872): typed columns of a source, whichever way the series are."""

from __future__ import annotations

import time

import pytest
from conftest import S1
from names_helpers import fill

from claudia_computes import NumberFormat, SetCellStyle
from claudia_computes.chart_kinds import Columns
from claudia_computes.charts import ChartSource
from claudia_computes.numformats import GERMAN, symbols_of
from claudia_computes.refs import SheetId, parse_range_ref
from claudia_core import StyleDef

CELLS = {
    "A1": "Region", "B1": "Manager", "C1": "Amount", "D1": "Costs",
    "A2": "East", "B2": "Kim", "C2": 300, "D2": 200,
    "A3": "West", "B3": "Lee", "C3": 120, "D3": 90,
}  # fmt: skip


def read(doc, area: str, *, series_in="columns", header_row=True, locale="en"):
    source = ChartSource(parse_range_ref(area).resolved(SheetId(S1)), series_in=series_in, header_row=header_row)
    columns = doc.model.chart_columns(source, symbols_of(locale))
    assert isinstance(columns, Columns)
    return columns


def date_format(doc, area: str, code: str, style: str = "day") -> None:
    """Show the cells of ``area`` through ``code``."""
    if style not in doc.model.styles:
        doc.model.number_formats.add(NumberFormat(style, style.title(), code))
        doc.model.styles.add(StyleDef(style, style.title(), "", "body-text", {}, number_format=style))
    cells = parse_range_ref(area)
    where = cells.first.row, cells.first.col, cells.last.row, cells.last.col
    doc.execute(SetCellStyle.put(SheetId(S1), "words", where, style), author="ana")


def test_a_source_is_read_as_columns_with_a_header_and_a_type(doc):
    fill(doc, CELLS)
    columns = read(doc, "A1:D3")
    assert [(c.header, c.type, c.values) for c in columns.columns] == [
        ("Region", "category", ("East", "West")),
        ("Manager", "category", ("Kim", "Lee")),
        ("Amount", "number", (300, 120)),
        ("Costs", "number", (200, 90)),
    ]
    assert columns.cells_of(columns.columns[2]) == ((1, 2), (2, 2)) and columns.header_of(columns.columns[2]) == (0, 2)


def test_series_in_rows_are_turned_once_and_know_their_cells(doc):
    fill(doc, CELLS)
    columns = read(doc, "B1:D3", series_in="rows")
    assert [(c.header, c.values) for c in columns.columns] == [
        ("Manager", ("Amount", "Costs")),
        ("Kim", (300, 200)),
        ("Lee", (120, 90)),
    ]
    assert columns.cells_of(columns.columns[1]) == ((1, 2), (1, 3)) and columns.header_of(columns.columns[1]) == (1, 1)


@pytest.mark.parametrize(
    ("cells", "expected"),
    [
        ({"B2": 1, "B3": "n/a"}, "number"),  # a column with some numbers in it
        ({}, "number"),  # an empty one: its numbers are yet to come
        ({"B2": "=1/0"}, "number"),  # nothing says it is anything else
        ({"B2": "TRUE"}, "number"),
        ({"B2": "x", "B3": "=1/0"}, "category"),
    ],
)
def test_the_type_of_a_column(doc, cells, expected):
    fill(doc, {"B1": "Amount", **cells})
    assert read(doc, "B1:B4").columns[0].type == expected


# ---------------------------------------------------------------------------------------------------- dates (D1872)
DAYS = {"F1": "Day", "G1": "Amount", "F2": 46082, "G2": 3, "F3": 46083, "G3": 4}


@pytest.fixture
def days(doc):
    fill(doc, DAYS)
    return doc


def test_a_column_is_dates_when_all_its_numbers_are_shown_as_dates(days):
    date_format(days, "F2:F3", "dd.mm.yyyy")
    day, amount = read(days, "F1:G3").columns
    assert (day.type, day.shown) == ("date", ("01.03.2026", "02.03.2026"))
    assert (amount.type, amount.shown) == ("number", None)
    assert day.values == (46082, 46083)


def test_one_number_that_is_not_shown_as_a_date_makes_it_numbers(days):
    date_format(days, "F2", "dd.mm.yyyy")
    assert read(days, "F1:G3").columns[0].type == "number"


def test_empty_cells_texts_and_the_header_do_not_decide(days):
    date_format(days, "F2", "dd.mm.yyyy")
    fill(days, {"F3": "soon", "F1": 12})
    assert read(days, "F1:G4").columns[0].shown == ("01.03.2026", "soon", None)


@pytest.mark.parametrize("code", ["hh:mm", "[h]:mm", "0.0%", "General"])
def test_a_time_of_day_is_a_number(days, code):
    date_format(days, "F2:F3", code)
    assert read(days, "F1:G3").columns[0].type == "number"


def test_a_date_with_a_time_is_a_date(days):
    date_format(days, "F2:F3", "d mmm hh:mm")
    assert read(days, "F1:G3").columns[0].type == "date"


def test_dates_read_as_the_reader_writes_them(days):
    date_format(days, "F2:F3", "m/d/yyyy")  # the short date
    assert read(days, "F1:G3").columns[0].shown == ("3/1/2026", "3/2/2026")
    assert read(days, "F1:G3", locale="de-AT").columns[0].shown == ("01.03.2026", "02.03.2026")
    assert symbols_of("de") is GERMAN


def test_dates_of_a_row_are_dates_too(doc):
    fill(doc, {"A1": "", "B1": 46082, "C1": 46083, "A2": "East", "B2": 1, "C2": 2})
    date_format(doc, "B1:C1", "d mmm")
    assert read(doc, "A1:C2", series_in="rows").columns[0].shown == ("1 Mar", "2 Mar")


def test_a_bar_chart_shows_dates_as_the_sheet_does(days):
    date_format(days, "F2:F3", "yyyy-mm-dd")
    definition = {
        "subplots": [{"source": {"range": parse_range_ref("F1:G3").resolved(SheetId(S1)).to_dict()}, "kind": "bar"}]
    }
    figure = days.model.draft_drawing(definition).figure
    assert figure["data"][0]["x"] == ["2026-03-01", "2026-03-02"]
    assert figure["layout"]["xaxis"]["type"] == "category"  # or Plotly makes an axis of dates of them


def test_many_style_ranges_do_not_make_a_long_column_slow(days):
    """Only the ranges that meet the source are asked: measured 0.06 s for these 20,000 rows on 2026-12-04."""
    for row in range(400):
        date_format(days, f"J{2 * row + 1}", "dd.mm.yyyy")
    date_format(days, "F2:F20001", "dd.mm.yyyy")
    fill(days, {f"F{row}": 46000 for row in range(2, 20002)})
    start = time.perf_counter()
    assert read(days, "F1:G20001").columns[0].type == "date"
    assert time.perf_counter() - start < 5
