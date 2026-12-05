"""The area chart (E6.33 slice B, D1920, D1923): stacked unless a person says otherwise; in a stack a missing value is
0 and that is said, overlapping areas leave a gap."""

from __future__ import annotations

import pytest
from chart_helpers import MONTHLY, drawing, put, said, series, traces
from names_helpers import define, fill


@pytest.fixture
def monthly(doc):
    fill(doc, MONTHLY)
    define(doc, "Monthly", "F1:H5", header=True, grows=True)
    return doc


def area_chart(doc, **flat) -> None:
    put(doc, "Monthly", kind="area", **flat)


def test_stacked_the_top_is_the_sum(monthly):
    fill(monthly, {"G4": 100})
    area_chart(monthly)
    assert {one["stackgroup"] for one in traces(monthly)} == {"one"}
    assert [one["name"] for one in traces(monthly)] == ["East", "West"]  # (West lies on East)
    tops = [sum(column) for column in zip(*series(monthly).values(), strict=True)]
    assert tops == [400, 320, 280, 240]


def test_in_a_stack_a_missing_value_is_0_and_that_is_said(monthly):
    area_chart(monthly)
    assert series(monthly) == {"East": [300, 120, 0, 90], "West": [100, 200, 180, 150]}
    assert said(monthly) == ["An empty cell counts as 0 in a stacked area"]


def test_a_stack_without_a_missing_value_says_nothing(monthly):
    fill(monthly, {"G4": 100})
    area_chart(monthly)
    assert said(monthly) == []


def test_overlapping_areas_leave_a_gap(monthly):
    area_chart(monthly, options={"stacked": False})
    east = [(one["x"], one["y"], one["showlegend"]) for one in traces(monthly, "East")]
    assert east == [(["Jan", "Feb"], [300, 120], True), (["Apr"], [90], False)]
    assert all("stackgroup" not in one and one["fill"] == "tozeroy" for one in traces(monthly))
    assert drawing(monthly).figure["layout"]["xaxis"]["categoryarray"] == ["Jan", "Feb", "Mar", "Apr"]
    assert said(monthly) == []


def test_overlapping_areas_are_see_through(monthly):
    area_chart(monthly, options={"stacked": False})
    assert all(one["fillcolor"].endswith(",0.35)") for one in traces(monthly))


def test_an_area_of_one_row_is_a_dot(monthly):
    put(monthly, kind="area", range="F1:H2")
    assert [one["mode"] for one in traces(monthly)] == ["lines+markers", "lines+markers"]
    assert series(monthly) == {"East": [300], "West": [100]}


def test_a_series_of_gaps_only_keeps_its_place_in_the_legend(monthly):
    fill(monthly, {"G2": "–", "G3": "–", "G5": "–"})
    area_chart(monthly, options={"stacked": False}, channels={"value": ("#2", "#3")})
    assert [(one["name"], one["x"]) for one in traces(monthly, "East")] == [("East", [])]
    assert drawing(monthly).figure["layout"]["showlegend"] is True
