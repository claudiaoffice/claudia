"""The histogram (E6.33 #607, D1940, D1944): the scenarios of ``chart-kinds-pie-histogram-box-heatmap.feature`` that
need no page. Bins of one width, automatic or chosen, shared by several columns; count, percent or density; dates in
bins of time; cells without a number left out and said."""

from __future__ import annotations

from datetime import datetime

import pytest
from chart_helpers import date_format, drawing, layout, put, said, traces
from names_helpers import define, fill

from claudia_computes.chart_kinds.histogram import bins, nice_width

#: Region, Minutes and Age of eight visits.
VISITS = {
    "A1": "Region", "B1": "Minutes", "C1": "Age",
    "A2": "East", "B2": 12, "C2": 34,
    "A3": "East", "B3": 15, "C3": 41,
    "A4": "East", "B4": 40, "C4": 29,
    "A5": "West", "B5": 8, "C5": 52,
    "A6": "West", "B6": 9, "C6": 47,
    "A7": "West", "B7": 11, "C7": 38,
    "A8": "North", "B8": 22, "C8": 61,
    "A9": "North", "B9": 25, "C9": 33,
}  # fmt: skip


@pytest.fixture
def visits(doc):
    fill(doc, VISITS)
    define(doc, "Visits", "A1:C9", header=True, grows=True)
    return doc


def histogram(doc, *, value=("#2",), **flat) -> list[dict]:
    put(doc, "Visits", kind="histogram", channels={"value": value}, **flat)
    return traces(doc)


def test_the_bars_count_every_value_and_touch(visits):
    (one,) = histogram(visits)
    assert one["type"] == "bar" and sum(one["y"]) == 8
    assert layout(visits)["bargap"] == 0


def test_the_axis_shows_the_edges_of_the_bins(visits):
    histogram(visits)
    found = bins(drawing(visits).bound, {"bin_width": None})
    assert layout(visits)["xaxis"]["tickvals"] == list(found.edges)


def test_a_bin_width_of_my_own(visits):
    (one,) = histogram(visits, options={"bin_width": 10})
    assert bins(drawing(visits).bound, {"bin_width": 10}).edges == (0, 10, 20, 30, 40, 50)
    assert one["y"] == [2, 3, 2, 0, 1]
    assert one["x"] == [5, 15, 25, 35, 45] and one["width"] == [10] * 5


@pytest.mark.parametrize(
    ("show", "height", "axis"), [("count", 2, "Count"), ("percent", 25, "Percent"), ("density", 0.025, "Density")]
)
def test_count_percent_or_density(visits, show, height, axis):
    (one,) = histogram(visits, options={"bin_width": 10, "show_as": show})
    assert one["y"][0] == pytest.approx(height)
    assert layout(visits)["yaxis"]["title"]["text"] == axis


def test_two_columns_share_the_bins_side_by_side(visits):
    minutes, age = histogram(visits, value=("#2", "#3"), options={"bin_width": 10})
    assert (minutes["name"], age["name"]) == ("Minutes", "Age")
    assert minutes["x"] == age["x"] == [5, 15, 25, 35, 45, 55, 65]
    assert sum(age["y"]) == 8 and layout(visits)["barmode"] == "group"


def test_cells_without_a_number_are_left_out_and_said(visits):
    fill(visits, {"B5": "n/a"})
    (one,) = histogram(visits)
    assert sum(one["y"]) == 7
    assert said(visits) == ["Cells without a number are not counted: 1"]


def test_dates_are_counted_in_bins_of_weeks_over_three_months(visits):
    days = [46023 + step for step in (0, 9, 20, 33, 41, 55, 70, 88)]  # (2026-01-01 on, over three months)
    fill(visits, {f"B{row}": day for row, day in zip(range(2, 10), days, strict=True)})
    date_format(visits, "B2:B9", "yyyy-mm-dd")
    (one,) = histogram(visits)
    found = bins(drawing(visits).bound, {"bin_width": None})
    assert found.unit == "week" and sum(one["y"]) == 8
    assert all(edge.endswith(tuple("0123456789")) for edge in layout(visits)["xaxis"]["tickvals"])
    assert layout(visits)["xaxis"]["type"] == "date"


def test_two_date_columns_stand_inside_their_bins(visits):
    days = [46023 + step for step in (0, 9, 20, 33, 41, 55, 70, 88)]
    fill(visits, {f"{column}{row}": day for column in "BC" for row, day in zip(range(2, 10), days, strict=True)})
    date_format(visits, "B2:C9", "yyyy-mm-dd")
    first, second = histogram(visits, value=("#2", "#3"))
    edges = [datetime.fromisoformat(edge) for edge in layout(visits)["xaxis"]["tickvals"]]
    middles = [datetime.fromisoformat(x) for x in first["x"]]
    assert first["x"] == second["x"] and "offset" not in first
    for middle, low, high in zip(middles, edges[:-1], edges[1:], strict=True):  # (a group of bars is centred on its x)
        assert middle - low == high - middle


@pytest.mark.parametrize(("spread", "width"), [(32, 10), (0.7, 0.2), (1500, 500), (0, 1)])
def test_an_automatic_width_is_a_round_number(spread, width):
    assert nice_width(spread, 8) == width
