"""The scatter chart (E6.33 slice B, D1880, D1882): one measure against another. X is the first column of numbers or
dates; a row without a number has no point; rows of one X are nothing to warn about; a split keeps each row to its own
series."""

from __future__ import annotations

import pytest
from chart_helpers import DAYS, SALES, date_format, drawing, layout, left_out, put, said, trace, traces
from names_helpers import define, fill

from claudia_computes.chart_kinds import CATALOGUE


@pytest.fixture
def sales(doc):
    fill(doc, SALES)
    define(doc, "Sales", "A1:D4", header=True, grows=True)
    return doc


def scatter(doc, source: str = "Sales", **flat) -> None:
    put(doc, source, kind="scatter", **flat)


def points(doc, name: str) -> list[tuple]:
    one = trace(doc, name)
    return list(zip(one["x"], one["y"], strict=True))


def test_the_first_column_of_numbers_is_x_and_the_others_are_y(sales):
    scatter(sales, x_title=None, y_title=None)
    assert points(sales, "Costs") == [(300, 200), (120, 90), (70, 60)]
    assert left_out(sales) == ["Region", "Manager"]
    assert (layout(sales)["xaxis"]["title"]["text"], layout(sales)["yaxis"]["title"]["text"]) == ("Amount", "Costs")
    assert layout(sales)["xaxis"]["type"] == "linear" and trace(sales, "Costs")["mode"] == "markers"


def test_x_takes_no_column_of_texts(sales):
    scatter(sales)
    described = drawing(sales).bound.channels["x"]
    assert [column.header for column in described] == ["Amount"]
    assert CATALOGUE["scatter"].described()["channels"][0]["accepts"] == ["date", "number"]


def test_several_y_columns_are_several_series_over_the_same_x(sales):
    fill(sales, {"E1": "Staff", "E2": 4, "E3": 2, "E4": 1})
    define(sales, "Sales", "A1:E4", header=True, grows=True)
    scatter(sales)
    assert [one["name"] for one in traces(sales)] == ["Costs", "Staff"]
    assert points(sales, "Staff") == [(300, 4), (120, 2), (70, 1)]


def test_a_row_without_a_number_in_x_or_y_has_no_point_and_that_is_said(sales):
    fill(sales, {"C3": "n/a"})
    scatter(sales)
    assert points(sales, "Costs") == [(300, 200), (70, 60)]
    assert said(sales) == ["Rows without a number have no point: 1"]


def test_two_points_with_the_same_x_are_nothing_to_warn_about(sales):
    fill(sales, {"C3": 300})
    scatter(sales)
    assert points(sales, "Costs") == [(300, 200), (300, 90), (70, 60)]
    assert said(sales) == []


def test_split_by_makes_a_series_of_each_manager_each_with_only_its_own_rows(sales):
    scatter(sales, channels={"split": ("#2",), "y": ("#4",)})
    assert points(sales, "Kim") == [(300, 200), (70, 60)]
    assert points(sales, "Lee") == [(120, 90)]
    assert said(sales) == []


def test_lines_join_the_points_in_the_order_of_the_rows(sales):
    scatter(sales, options={"lines": True})
    assert trace(sales, "Costs")["mode"] == "lines+markers"
    assert points(sales, "Costs") == [(300, 200), (120, 90), (70, 60)]


def test_dates_as_x_are_spaced_by_time_and_read_as_the_cells_do(doc):
    fill(doc, DAYS)
    define(doc, "Days", "J1:K4", header=True, grows=True)
    date_format(doc, "J2:J4", "d mmm")
    scatter(doc, "Days")
    amount = trace(doc, "Amount")
    assert amount["x"] == [46083, 46084, 46090] and amount["text"] == ["2 Mar", "3 Mar", "9 Mar"]
    assert layout(doc)["xaxis"]["ticktext"] == ["2 Mar", "3 Mar", "9 Mar"]


def test_gridlines_in_both_directions(sales):
    scatter(sales)
    assert layout(sales)["xaxis"]["showgrid"] is True and layout(sales)["yaxis"]["showgrid"] is True


def test_a_source_without_numbers_or_dates_for_x_has_nothing_to_draw(doc):
    fill(doc, {"A1": "Name", "B1": "Town", "A2": "Ann", "B2": "Ulm"})
    scatter(doc, range="A1:B2")
    assert said(doc)[0] == "“X” needs a column of numbers or dates"
    assert drawing(doc).figure["data"] == []
