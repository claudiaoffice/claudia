"""The line chart (E6.33 slice B, D1920, D1924, D1925): the scenarios of ``chart-kinds-line-area-scatter.feature`` that
need no page. A gap is never drawn as 0; dates lie by time; the names at the ends of the lines."""

from __future__ import annotations

import pytest
from chart_helpers import DAYS, MONTHLY, date_format, drawing, layout, put, said, series, trace, traces
from names_helpers import define, fill

from claudia_computes.chart_kinds.along import END_NAME_GAP
from claudia_core import UpdateAsset


@pytest.fixture
def monthly(doc):
    fill(doc, MONTHLY)
    define(doc, "Monthly", "F1:H5", header=True, grows=True)
    return doc


def line(doc, source: str = "Monthly", **flat) -> None:
    put(doc, source, kind="line", **flat)


# ------------------------------------------------------------------------------------------------------------ gaps
@pytest.mark.must_not_break("E6.33")
def test_an_empty_cell_is_a_gap_and_never_a_fall_to_0(monthly):
    """The key risk of a line: a missing value drawn as 0 says something that is not in the sheet."""
    line(monthly)
    east = trace(monthly, "East")
    assert east["y"] == [300, 120, None, 90] and east["connectgaps"] is False
    assert east["x"] == ["Jan", "Feb", "Mar", "Apr"]


@pytest.mark.parametrize("what", ["–", "=1/0"], ids=["a text", "an error"])
def test_what_else_is_missing_is_a_gap(monthly, what):
    fill(monthly, {"G4": what})
    line(monthly)
    assert series(monthly)["East"] == [300, 120, None, 90]


def test_a_truth_value_is_1_or_0_as_in_a_bar_chart(monthly):
    fill(monthly, {"G4": True})
    line(monthly)
    assert series(monthly)["East"] == [300, 120, 1, 90]


def test_a_point_between_two_gaps_is_a_dot(monthly):
    fill(monthly, {"G3": None, "G5": None})
    line(monthly)
    east = trace(monthly, "East")
    assert east["mode"] == "lines+markers" and east["marker"]["size"] == [6, 0, 0, 0]
    assert trace(monthly, "West")["mode"] == "lines"


def test_a_line_chart_of_one_row_is_a_dot_for_each_series(monthly):
    line(monthly, range="F1:H2")
    assert series(monthly) == {"East": [300], "West": [100]}
    assert [one["marker"]["size"] for one in traces(monthly)] == [[6], [6]]


def test_markers_on_every_point(monthly):
    line(monthly, options={"markers": True})
    assert {one["marker"]["size"] for one in traces(monthly)} == {6}


# ----------------------------------------------------------------------------------------------- names at the ends
def names(doc) -> dict[str, tuple]:
    return {note["hovertext"]: (note["x"], note["y"], note["text"]) for note in layout(doc).get("annotations", [])}


def test_two_lines_are_named_where_they_end_and_the_legend_goes(monthly):
    line(monthly)
    assert names(monthly) == {"East": ("Apr", 90, "East"), "West": ("Apr", 150, "West")}
    assert layout(monthly)["showlegend"] is False
    assert drawing(monthly).options["end_names"] is True


def test_one_line_needs_no_name_at_its_end_and_the_option_is_off(monthly):
    line(monthly, channels={"value": ("#2",)})
    assert names(monthly) == {} and drawing(monthly).options["end_names"] is False


def test_turning_the_names_off_brings_the_legend_back(monthly):
    line(monthly, options={"end_names": False})
    assert names(monthly) == {} and layout(monthly)["showlegend"] is True


def test_a_line_that_ends_in_a_gap_is_named_at_its_last_value(monthly):
    fill(monthly, {"H5": None})
    line(monthly)
    assert names(monthly)["West"][:2] == ("Mar", 180)


def test_names_that_would_lie_on_each_other_are_moved_apart(monthly):
    fill(monthly, {"G5": 150})
    line(monthly)
    east, west = names(monthly)["East"][1], names(monthly)["West"][1]
    assert abs(east - west) >= END_NAME_GAP * (300 - 100) - 1e-9


def test_a_long_name_is_shortened_at_the_end_of_its_line_and_whole_when_pointed_at(monthly):
    fill(monthly, {"G1": "East and all the islands"})
    line(monthly)
    assert names(monthly)["East and all the islands"][2] == "East and all th…"
    assert trace(monthly, "East and all the islands")["name"] == "East and all the islands"
    assert layout(monthly)["margin"]["r"] > 16


def test_a_second_series_added_later_turns_the_names_on(monthly):
    line(monthly, channels={"value": ("#2",)})
    assert names(monthly) == {}
    spec = monthly.model.charts["c1"]
    data = spec.to_data()
    data["subplots"][0]["channels"] = {"value": ["#2", "#3"]}
    monthly.execute(UpdateAsset("chart", "c1", data), author="ana")
    assert set(names(monthly)) == {"East", "West"}


def test_names_go_in_the_words_and_no_markup(monthly):
    fill(monthly, {"G1": "<b>East</b>"})
    line(monthly)
    assert "&lt;b&gt;East&lt;/b&gt;" in {note["text"] for note in layout(monthly)["annotations"]}


# ------------------------------------------------------------------------------------------------------------ dates
@pytest.fixture
def days(doc):
    fill(doc, DAYS)
    define(doc, "Days", "J1:K4", header=True, grows=True)
    date_format(doc, "J2:J4", "d mmm")
    return doc


def test_six_days_lie_between_the_second_and_the_third_point(days):
    line(days, "Days")
    amount = trace(days, "Amount")
    x = amount["x"]
    assert x[2] - x[1] == 6 * (x[1] - x[0])
    axis = layout(days)["xaxis"]
    assert axis["type"] == "linear" and axis["ticktext"] == ["2 Mar", "3 Mar", "9 Mar"] and axis["tickvals"] == x
    assert amount["text"] == ["2 Mar", "3 Mar", "9 Mar"]


def test_a_line_is_drawn_in_the_order_of_the_rows_and_the_panel_says_so(days):
    fill(days, {"J3": 46093})
    line(days, "Days")
    assert trace(days, "Amount")["x"] == [46083, 46093, 46090]
    assert said(days) == ["The dates are not in order"]
    assert drawing(days).problems[0].hint == "Sorting the table by them draws the line from left to right"


def test_many_dates_are_thinned_under_the_axis(doc):
    fill(
        doc,
        {"A1": "Day", "B1": "N", **{f"A{r}": 46000 + r for r in range(2, 32)}, **{f"B{r}": r for r in range(2, 32)}},
    )
    date_format(doc, "A2:A31", "d mmm")
    line(doc, range="A1:B31")
    assert len(layout(doc)["xaxis"]["tickvals"]) <= 12


def test_months_as_texts_are_one_step_each(monthly):
    line(monthly)
    assert layout(monthly)["xaxis"]["type"] == "category"


def test_years_as_numbers_are_one_step_each_as_in_a_bar_chart(monthly):
    fill(monthly, {"F2": 2022, "F3": 2023, "F4": 2025, "F5": 2026})
    line(monthly)
    assert trace(monthly, "East")["x"] == ["2022", "2023", "2025", "2026"]
    assert layout(monthly)["xaxis"]["type"] == "category"


# -------------------------------------------------------------------------------------------------------- split by
def test_split_by_makes_a_line_of_each_value_with_gaps_where_a_value_has_no_row(doc):
    fill(doc, {
        "M1": "Month", "N1": "Region", "O1": "Amount",
        "M2": "Jan", "N2": "East", "O2": 300, "M3": "Jan", "N3": "West", "O3": 120,
        "M4": "Feb", "N4": "East", "O4": 70, "M5": "Mar", "N5": "West", "O5": 90,
    })  # fmt: skip
    define(doc, "Long", "M1:O5", header=True, grows=True)
    line(doc, "Long", channels={"category": ("#1",), "value": ("#3",), "split": ("#2",)})
    assert series(doc) == {"East": [300, 70, None], "West": [120, None, 90]}
    assert names(doc) == {"East": ("Feb", 70, "East"), "West": ("Mar", 90, "West")}
