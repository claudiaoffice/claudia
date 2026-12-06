"""The pie chart (E6.33 #607, D1940, D1943, D1944): the scenarios of ``chart-kinds-pie-histogram-box-heatmap.feature``
that need no page. One column of values, slices in the order of the rows, a slice only for a positive number, the
colours of the categories' name cells, "Other" after eight."""

from __future__ import annotations

import pytest
from chart_helpers import drawing, layout, put, said, traces
from names_helpers import define, fill
from test_chart_series_colours import give, style

from claudia_computes.chart_colours import SERIES_COLOURS
from claudia_computes.chart_kinds import CATALOGUE
from claudia_computes.chart_kinds.pie import OTHER_COLOUR
from claudia_computes.charts import ChartError
from claudia_computes.testing import a_chart

SHARE = {
    "E1": "Product", "F1": "Sales", "G1": "Costs",
    "E2": "Tea", "F2": 500, "G2": 300,
    "E3": "Coffee", "F3": 300, "G3": 200,
    "E4": "Juice", "F4": 150, "G4": 90,
    "E5": "Water", "F5": 50, "G5": 20,
}  # fmt: skip


@pytest.fixture
def share(doc):
    fill(doc, SHARE)
    define(doc, "Share", "E1:G5", header=True, grows=True)
    return doc


def pie(doc, **flat) -> dict:
    put(doc, "Share", kind="pie", **flat)
    found = traces(doc)
    return found[0] if found else {}


def test_a_pie_of_the_first_column_of_numbers_in_the_order_of_the_rows(share):
    one = pie(share)
    assert one["type"] == "pie"
    assert one["labels"] == ["Tea", "Coffee", "Juice", "Water"]
    assert one["values"] == [500, 300, 150, 50]
    assert one["sort"] is False and one["direction"] == "clockwise" and one["rotation"] == 0


def test_tea_is_half_of_the_pie(share):
    one = pie(share)
    assert one["values"][0] / sum(one["values"]) == 0.5


def test_a_second_column_of_values_is_refused_in_words(share):
    pie(share, channels={"value": ("#2", "#3")})
    assert drawing(share).bound.blocked
    assert said(share) == ["A pie shows one column of values: choose Sales or Costs"]


@pytest.mark.parametrize("what", [-150, 0, None, "n/a"], ids=["negative", "zero", "nothing", "a text"])
def test_what_gives_no_slice(share, what):
    fill(share, {"F4": what})
    one = pie(share)
    assert one["labels"] == ["Tea", "Coffee", "Water"]
    assert said(share) == ["Rows without a slice, since a slice needs a positive number: 1"]


def test_names_and_percents_only_on_slices_of_10_percent_or_more(share):
    one = pie(share)
    assert one["texttemplate"] == ["%{label}<br>%{percent}"] * 3 + [""]
    assert layout(share)["showlegend"] is True  # (the small slices are named there)


@pytest.mark.parametrize(("hole", "drawn"), [(False, 0), (True, 0.5)])
def test_a_hole_makes_a_donut(share, hole, drawn):
    assert pie(share, options={"hole": hole})["hole"] == drawn


def test_split_by_is_not_offered_for_a_pie():
    assert "split" not in [channel["id"] for channel in CATALOGUE["pie"].described()["channels"]]
    with pytest.raises(ChartError, match="split"):
        a_chart(kind="pie", source="Share", channels={"split": ("#1",)})


# --------------------------------------------------------------------------------------------------- colours
def test_a_styled_category_colours_its_slice_and_the_others_go_by_position(share):
    style(share, "coffee", "Coffee", "#6F4E37")
    give(share, "E3", "coffee")
    colours = pie(share)["marker"]["colors"]
    assert colours[1] == "#6F4E37"
    assert [colours[0], colours[2], colours[3]] == list(SERIES_COLOURS[:3])


def test_ten_categories_give_the_seven_largest_and_other(doc):
    names = [f"P{n}" for n in range(10)]
    rows = {"E1": "Product", "F1": "Sales"} | {f"E{n + 2}": name for n, name in enumerate(names)}
    rows |= {f"F{n + 2}": 100 - n for n in range(10)}  # (P0 the largest, P9 the smallest)
    fill(doc, rows)
    define(doc, "Share", "E1:F11", header=True, grows=True)
    one = pie(doc)
    assert one["labels"] == [*names[:7], "Other"]
    assert one["values"][-1] == 93 + 92 + 91
    assert one["marker"]["colors"][-1] == OTHER_COLOUR
    assert "P7" in one["hovertext"][-1] and "P9" in one["hovertext"][-1] and "276" in one["hovertext"][-1]
