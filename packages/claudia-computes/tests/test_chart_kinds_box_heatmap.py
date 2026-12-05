"""The box and the heatmap (E6.33 #607, D1940, D1943, D1944): the scenarios of
``chart-kinds-pie-histogram-box-heatmap.feature`` that need no page."""

from __future__ import annotations

import pytest
from chart_helpers import drawing, layout, put, said, traces
from names_helpers import define, fill
from test_chart_kinds_histogram import VISITS
from test_chart_series_colours import give, style

from claudia_computes.chart_colours import SERIES_COLOURS
from claudia_computes.chart_kinds import CATALOGUE

HOURS = {
    "I1": "Day", "J1": "Morning", "K1": "Noon", "L1": "Evening",
    "I2": "Mon", "J2": 3, "K2": 8, "L2": 5,
    "I3": "Tue", "J3": 4, "K3": None, "L3": 6,
    "I4": "Wed", "J4": 2, "K4": 9, "L4": 7,
}  # fmt: skip


@pytest.fixture
def visits(doc):
    fill(doc, VISITS)
    define(doc, "Visits", "A1:C9", header=True, grows=True)
    return doc


@pytest.fixture
def hours(doc):
    fill(doc, HOURS)
    define(doc, "Hours", "I1:L4", header=True, grows=True)
    return doc


def box(doc, **flat) -> list[dict]:
    put(doc, "Visits", kind="box", **flat)
    return traces(doc)


def heatmap(doc, **flat) -> dict:
    put(doc, "Hours", kind="heatmap", **flat)
    found = traces(doc)
    return found[0] if found else {}


# ---------------------------------------------------------------------------------------------------------- box
def test_one_box_per_group_in_the_order_of_the_rows(visits):
    drawn = box(visits, channels={"value": ("#3",), "group": ("#1",)})
    assert [one["name"] for one in drawn] == ["East", "West", "North"]
    assert all(one["type"] == "box" and one["boxpoints"] == "outliers" for one in drawn)
    assert drawn[0]["y"] == [34, 41, 29]


def test_the_quartiles_are_excels_inclusive_ones_and_the_whiskers_tukeys(visits):
    (one, *_) = box(visits, channels={"value": ("#3",), "group": ("#1",)})
    assert one["quartilemethod"] == "inclusive"
    assert "whiskerwidth" not in one or one.get("boxmean") in (None, False)  # (1.5 times the box: Plotly's own)


def test_a_box_takes_its_groups_colour(visits):
    style(visits, "west", "West", "#2E7D32")
    give(visits, "A5", "west")
    drawn = box(visits, channels={"value": ("#3",), "group": ("#1",)})
    assert [one["marker"]["color"] for one in drawn] == [SERIES_COLOURS[0], "#2E7D32", SERIES_COLOURS[1]]


def test_two_columns_give_two_boxes_per_group(visits):
    minutes, age = box(visits, channels={"value": ("#2", "#3"), "group": ("#1",)})
    assert (minutes["name"], age["name"]) == ("Minutes", "Age")
    assert minutes["x"] == ["East"] * 3 + ["West"] * 3 + ["North"] * 2
    assert layout(visits)["boxmode"] == "group"


def test_without_a_group_each_column_is_one_box(visits):
    minutes, age = box(visits)
    assert "x" not in minutes and len(minutes["y"]) == 8 and age["name"] == "Age"


def test_split_by_makes_one_box_per_value(visits):
    drawn = box(visits, channels={"value": ("#3",), "split": ("#1",)})
    assert [one["name"] for one in drawn] == ["East", "West", "North"]
    assert [one["y"] for one in drawn][2] == [61, 33]


# ------------------------------------------------------------------------------------------------------ heatmap
def test_a_table_of_numbers(hours):
    one = heatmap(hours)
    assert one["type"] == "heatmap"
    assert one["y"] == ["Mon", "Tue", "Wed"] and one["x"] == ["Morning", "Noon", "Evening"]
    assert one["z"] == [[3, 8, 5], [4, None, 6], [2, 9, 7]]
    assert one["texttemplate"] == "%{z}"
    assert one["colorbar"] and layout(hours)["yaxis"]["autorange"] == "reversed"


def test_one_colour_from_light_to_dark(hours):
    scale = heatmap(hours)["colorscale"]
    assert len(scale) == 2 and scale[0][0] == 0 and scale[1][0] == 1


def test_values_of_both_signs_meet_at_grey(hours):
    fill(hours, {"J2": -4})
    one = heatmap(hours)
    assert one["zmid"] == 0 and len(one["colorscale"]) == 3


def test_more_than_100_cells_show_no_values(doc):
    cells = {"A1": "Row"} | {f"{chr(66 + c)}1": f"C{c}" for c in range(10)}
    cells |= {f"{chr(65 + c)}{r}": (f"R{r}" if c == 0 else r * c) for r in range(2, 14) for c in range(11)}
    fill(doc, cells)
    define(doc, "Hours", "A1:K13", header=True, grows=True)
    one = heatmap(doc)
    assert "texttemplate" not in one
    assert drawing(doc).options["values"] is False


def test_split_by_is_not_offered_for_a_heatmap():
    assert "split" not in [channel["id"] for channel in CATALOGUE["heatmap"].described()["channels"]]


def test_a_heatmap_of_texts_only_says_so(hours):
    fill(hours, dict.fromkeys(("J2", "K2", "L2", "J3", "K3", "L3", "J4", "K4", "L4"), "x"))
    put(hours, "Hours", kind="heatmap")
    assert drawing(hours).bound.blocked
    assert said(hours) == ["“Value” needs a column of numbers"]
