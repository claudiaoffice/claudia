"""Channels of a chart (E6.33 slice A, D1870 to D1875): what is filled automatically, what is chosen, what a channel
keeps meaning, splitting, axis titles, and what a chart says when there is nothing to draw."""

from __future__ import annotations

import pytest
from chart_helpers import SALES, area, categories, date_format, drawing, left_out, put, said, series
from conftest import S1, reopen
from names_helpers import define, fill

from claudia_computes import (
    DeleteCols,
    DeleteRows,
    InsertCols,
    InsertRows,
    PivotDefinition,
    RemoveName,
    Structure,
    ValueField,
    create_pivot,
)
from claudia_computes.chart_kinds import ChannelDef, ChartKind, Traces, bind
from claudia_computes.chart_kinds.binder import MAX_SPLIT
from claudia_computes.chart_kinds.columns import columns_of
from claudia_computes.charts import Reader
from claudia_computes.refs import SheetId
from claudia_computes.testing import a_chart
from claudia_core import UpdateAsset


@pytest.fixture
def sales(doc):
    fill(doc, SALES)
    define(doc, "Sales", "A1:D4", header=True, grows=True)
    return doc


# ---------------------------------------------------------------------------------------------- automatic channels
def test_the_first_column_gives_the_categories_and_the_numbers_the_values(sales):
    put(sales)
    assert categories(sales) == ["East", "West", "North"]
    assert series(sales) == {"Amount": [300, 120, 70], "Costs": [200, 90, 60]}
    assert left_out(sales) == ["Manager"] and said(sales) == []


def test_a_column_with_some_numbers_counts_as_numbers(sales):
    fill(sales, {"C3": "n/a"})
    put(sales)
    assert series(sales)["Amount"] == [300, 0, 70]


def test_a_truth_value_is_one_or_nothing(sales):
    fill(sales, {"C2": True, "C3": False})
    put(sales)
    assert series(sales)["Amount"] == [1, 0, 70]


def test_a_column_of_numbers_may_give_the_categories(doc):
    fill(doc, {"F1": "Year", "G1": "Amount", "F2": 2025, "G2": 300, "F3": 2026, "G3": 120})
    put(doc, range="F1:G3")
    assert categories(doc) == ["2025", "2026"] and list(series(doc)) == ["Amount"]


def test_a_source_of_texts_has_nothing_to_draw_and_says_so(doc):
    fill(doc, {"F1": "Name", "G1": "Town", "F2": "Ann", "G2": "Ulm"})
    put(doc, range="F1:G2")
    assert said(doc) == ["“Value” needs a column of numbers"]
    figure = drawing(doc).figure
    assert figure["data"] == [] and figure["layout"]["annotations"][0]["text"] == "“Value” needs a column of numbers"


def test_a_column_of_dates_is_no_automatic_value(doc):
    fill(doc, {"F1": "Day", "G1": "Amount", "H1": "Paid", "F2": 46082, "G2": 3, "H2": 46090})
    date_format(doc, "H2", "dd.mm.yyyy")
    put(doc, range="F1:H2")
    assert list(series(doc)) == ["Amount"] and left_out(doc) == ["Paid"]


# -------------------------------------------------------------------------------------------------------- choosing
def test_chosen_columns_are_drawn_in_the_order_of_the_table(sales):
    put(sales, channels={"category": ("#2",), "value": ("#4", "#3")})
    assert categories(sales) == ["Kim", "Lee", "Kim"] and list(series(sales)) == ["Amount", "Costs"]
    assert left_out(sales) == ["Region"]
    assert said(sales) == ["Several rows share a category: a chart does not add them up, a pivot table does"]


def test_series_in_rows_choose_rows(sales):
    put(sales, series_in="rows", channels={"value": (2,)})
    assert series(sales) == {"West": [0, 120, 90]}  # (Manager is a column of texts here as well)


# ---------------------------------------------------------------------------------------------------------- split by
LONG = {
    "F1": "Month", "G1": "Region", "H1": "Amount",
    "F2": "Jan", "G2": "East", "H2": 300,
    "F3": "Jan", "G3": "West", "H3": 120,
    "F4": "Feb", "G4": "East", "H4": 70,
    "F5": "Mar", "G5": "West", "H5": 90,
}  # fmt: skip
SPLIT = {"category": ("#1",), "value": ("#3",), "split": ("#2",)}


@pytest.fixture
def long(doc):
    fill(doc, LONG)
    define(doc, "Long", "F1:H5", header=True, grows=True)
    return doc


def test_a_split_makes_a_series_of_each_value_over_the_same_categories(long):
    put(long, "Long", channels=SPLIT)
    assert categories(long) == ["Jan", "Feb", "Mar"]
    assert series(long) == {"East": [300, 70, 0], "West": [120, 0, 90]}
    assert {tuple(trace["x"]) for trace in drawing(long).figure["data"]} == {("Jan", "Feb", "Mar")}
    assert said(long) == []


def test_series_that_begin_with_other_categories_have_the_same_ones(long):
    fill(long, {"G3": "East", "G2": "West", "F3": "Dec"})
    put(long, "Long", channels=SPLIT)
    assert categories(long) == ["Jan", "Dec", "Feb", "Mar"]
    assert series(long) == {"West": [300, 0, 0, 90], "East": [0, 120, 70, 0]}
    assert {tuple(trace["x"]) for trace in drawing(long).figure["data"]} == {("Jan", "Dec", "Feb", "Mar")}


def test_the_column_that_splits_gives_no_automatic_category(long):
    put(long, "Long", channels={"split": ("#1",)})
    assert categories(long) == ["East", "West"]
    assert series(long) == {"Jan": [300, 120], "Feb": [70, 0], "Mar": [0, 90]}


def test_a_split_chart_does_not_add_up(long):
    fill(long, {"F6": "Jan", "G6": "East", "H6": 50})
    put(long, "Long", channels=SPLIT)
    assert series(long)["East"] == [300, 70, 0, 50] and categories(long) == ["Jan", "Feb", "Mar", "Jan"]
    assert "pivot table" in said(long)[0]


def test_an_empty_cell_of_the_split_column_is_a_series_in_the_readers_language(long):
    fill(long, {"G5": ""})
    put(long, "Long", channels=SPLIT)
    assert list(series(long)) == ["East", "West", "(empty)"]
    german = drawing(long, Reader(translate={"(empty)": "(leer)"}.get)).figure
    assert german["data"][-1]["name"] == "(leer)" and german["data"][-1]["y"] == [0, 0, 90]


def test_a_new_value_makes_a_new_series(long):
    put(long, "Long", channels=SPLIT)
    fill(long, {"F6": "Apr", "G6": "North", "H6": 40})
    assert series(long)["North"] == [0, 0, 0, 40]


def test_a_split_needs_one_column_of_values(long):
    fill(long, {"I1": "Costs", "I2": 1})
    define(long, "Long", "F1:I5", header=True)
    put(long, "Long", channels={"split": ("#2",)})  # (automatic values: there are two now)
    assert said(long) == ["Splitting needs one column for “Value”"] and drawing(long).figure["data"] == []


def test_a_split_makes_at_most_as_many_series_as_look_different(doc):
    rows = MAX_SPLIT + 1
    fill(doc, {"F1": "Day", "G1": "Customer", "H1": "Amount"})
    fill(
        doc,
        {f"{col}{row + 2}": value for row in range(rows) for col, value in (("F", "x"), ("G", f"c{row}"), ("H", 1))},
    )
    put(doc, range=f"F1:H{rows + 1}", channels={"split": (1,)})
    assert said(doc) == ["A chart has at most 64 series"] and drawing(doc).bound.blocked
    fill(doc, {f"G{rows + 1}": "c0"})
    assert len(series(doc)) == MAX_SPLIT


# ------------------------------------------------------------------------------------- what a channel keeps meaning
CHOSEN = {"category": ("#2",), "value": ("#3",)}


@pytest.fixture
def chosen(sales):
    put(sales, channels=CHOSEN)
    return sales


def edit(doc, change, author="ana"):
    doc.execute(Structure(change), author=author)


@pytest.mark.must_not_break("E6.33")
def test_a_channel_of_a_table_means_the_same_column_wherever_it_goes(chosen):
    """The key risk of channels: a chart shows other data than it says, after a column came before or a header was
    retyped."""
    before = series(chosen)
    edit(chosen, InsertCols(SheetId(S1), 2))
    assert series(chosen) == before
    edit(chosen, DeleteCols(SheetId(S1), 0))
    assert series(chosen) == before and categories(chosen) == ["Kim", "Lee", "Kim"]
    fill(chosen, {"C1": "Turnover", "B1": "Amount"})  # (the empty column is called what the other one was)
    assert series(chosen) == {"Turnover": before["Amount"]}
    assert reopen(chosen).model.chart_figure("c1") == chosen.model.chart_figure("c1")


def test_a_deleted_column_leaves_its_channel_empty_and_undo_brings_it_back(chosen):
    before = drawing(chosen).figure
    edit(chosen, DeleteCols(SheetId(S1), 2))
    assert said(chosen) == ["The column for “Value” is gone"] and drawing(chosen).figure["data"] == []
    chosen.undo("ana")
    assert drawing(chosen).figure == before
    chosen.redo("ana")
    assert drawing(chosen).figure["data"] == []


def test_a_new_column_of_the_same_header_is_not_the_deleted_one(chosen):
    edit(chosen, DeleteCols(SheetId(S1), 2))
    edit(chosen, InsertCols(SheetId(S1), 2))
    fill(chosen, {"C1": "Amount", "C2": 5})
    assert said(chosen) == ["The column for “Value” is gone"]


def test_one_of_several_columns_is_deleted(sales):
    put(sales, channels={"value": ("#3", "#4")})
    edit(sales, DeleteCols(SheetId(S1), 2))
    assert list(series(sales)) == ["Costs"] and said(sales) == ["A column for “Value” is gone"]


def test_automatic_channels_lose_a_column_without_a_word(sales):
    put(sales)
    edit(sales, DeleteCols(SheetId(S1), 2))
    assert list(series(sales)) == ["Costs"] and said(sales) == []


def test_a_table_given_one_more_column_keeps_its_channels(chosen):
    before = drawing(chosen).figure
    fill(chosen, {"E1": "More"})
    define(chosen, "Sales", "A1:E4", header=True)
    assert drawing(chosen).figure == before


def test_a_table_given_other_cells_loses_them(chosen):
    fill(chosen, {"H10": "Amount", "H11": 1})  # (never found by the header)
    define(chosen, "Sales", "F10:I13", header=True)
    assert said(chosen) == ["The column for “Category” is gone", "The column for “Value” is gone"]


def test_a_table_given_its_cells_back_does_not_take_the_old_ids(chosen):
    define(chosen, "Sales", "F10:I13", header=True)
    define(chosen, "Sales", "A1:D4", header=True)
    assert drawing(chosen).figure["data"] == []


def test_deleting_the_header_row_makes_the_next_row_the_header(chosen):
    edit(chosen, DeleteRows(SheetId(S1), 0))
    assert series(chosen) == {"300": [120, 70]}  # (as the table itself does)


def test_the_position_of_other_cells_follows_and_a_deleted_one_is_empty(sales):
    sales.execute(RemoveName(None, "Sales"), author="ana")
    put(sales, range="A1:D4", channels={"value": (3,)})
    before = drawing(sales).figure
    edit(sales, InsertCols(SheetId(S1), 3))
    assert drawing(sales).figure == before
    edit(sales, DeleteCols(SheetId(S1), 4))
    assert said(sales) == ["The column for “Value” is gone"]
    sales.undo("ana")
    assert drawing(sales).figure == before


def test_a_row_of_a_table_follows_rows_inserted_above_it(sales):
    put(sales, series_in="rows", channels={"value": (2,)})
    before = series(sales)
    edit(sales, InsertRows(SheetId(S1), 2))
    assert series(sales) == before
    edit(sales, DeleteRows(SheetId(S1), 3))
    assert "gone" in said(sales)[0]
    sales.undo("ana")
    assert series(sales) == before


# ----------------------------------------------------------------------------------------------- results of queries
QUERY = '=SQL("SELECT Region, SUM(Amount) AS Total, SUM(Costs) AS Spent FROM Sales GROUP BY Region")'


@pytest.fixture
def result(sales):
    from claudia_computes import DefineName, NamedRange

    fill(sales, {"F1": QUERY})
    sales.execute(DefineName(NamedRange("PerRegion", None, header=True, anchor=(SheetId(S1), 0, 5))), author="ana")
    put(sales, "PerRegion", channels={"value": ("spent",)})
    return sales


def query(doc, text: str) -> None:
    fill(doc, {"F1": f'=SQL("SELECT Region, {text} FROM Sales GROUP BY Region")'})


def test_a_channel_of_a_result_means_the_column_of_that_name(result):
    before = series(result)
    assert list(before) == ["Spent"]
    query(result, "SUM(Costs) AS Spent, SUM(Amount) AS Total")
    assert series(result) == before
    query(result, "SUM(Amount) AS Total, SUM(Costs) AS Outlay")
    (problem,) = drawing(result).problems
    assert problem.said() == "“PerRegion” has no column “spent”" and "AS" in problem.hint and problem.blocks
    query(result, "SUM(Costs) AS Spent")
    assert series(result) == before


def test_a_query_that_fails_has_no_result_for_a_while(result):
    before = series(result)
    fill(result, {"F1": '=SQL("SELECT nothing FROM nowhere")'})
    assert said(result) == ["“PerRegion” has no result"]
    fill(result, {"F1": QUERY})
    assert series(result) == before


def test_two_columns_of_one_name_cannot_be_told_apart(result):
    query(result, "SUM(Amount) AS Total, SUM(Costs) AS total")
    result.execute(UpdateAsset("chart", "c1", a_chart("c1", source="PerRegion").to_data()), author="ana")
    columns = drawing(result).columns
    assert [column.pointer for column in columns.columns] == ["Region", None, None]
    assert len(drawing(result).figure["data"]) == 2  # (automatic draws both)
    result.execute(
        UpdateAsset("chart", "c1", a_chart("c1", source="PerRegion", channels={"value": ("Total",)}).to_data()),
        author="ana",
    )
    assert drawing(result).bound.blocked


# --------------------------------------------------------------------------------------------- axis titles (UX-118)
def titles(doc) -> tuple[str, str]:
    layout = drawing(doc).figure["layout"]
    return layout["xaxis"]["title"]["text"], layout["yaxis"]["title"]["text"]


@pytest.mark.parametrize("where", [{}, {"range": "A1:D4"}], ids=["table", "cells"])
def test_an_automatic_axis_title_is_the_header_as_it_is_now(sales, where):
    """UX-118: the header was copied into the chart once, and stayed."""
    put(sales, x_title=None, y_title=None, channels={"value": ("#3",) if not where else (2,)}, **where)
    assert titles(sales) == ("Region", "Amount")
    fill(sales, {"C1": "Turnover", "A1": "Area"})
    assert titles(sales) == ("Area", "Turnover")


def test_a_typed_axis_title_stays_and_none_stays_none(sales):
    put(sales, x_title="", y_title="Euro", channels={"value": ("#3",)})
    fill(sales, {"C1": "Turnover", "A1": "Area"})
    assert titles(sales) == ("", "Euro")


def test_several_columns_have_no_automatic_title_and_neither_has_one_without_a_header(sales):
    put(sales, x_title=None, y_title=None)
    assert titles(sales) == ("Region", "")
    sales.execute(
        UpdateAsset(
            "chart", "c1", a_chart("c1", range=area("A2:D4"), header_row=False, x_title=None, y_title=None).to_data()
        ),
        author="ana",
    )
    assert titles(sales) == ("", "")


def test_words_in_a_frame_are_words_and_no_markup(sales):
    put(sales, title="T")
    sales.execute(RemoveName(None, "Sales"), author="ana")
    assert drawing(sales).figure["layout"]["title"] == {"text": "T"}
    query = {"The table or query result of this chart is gone": "<b>weg</b> & fort"}.get
    text = drawing(sales, Reader(translate=query)).figure["layout"]["annotations"][0]["text"]
    assert text == "&lt;b&gt;weg&lt;/b&gt; &amp; fort"


# ---------------------------------------------------------------------------------------------------- pivot tables
def pivot(doc, *values: str, columns=("Manager",), rows=("Region",), **flat) -> None:
    definition = PivotDefinition("Sales", tuple(rows), tuple(columns), tuple(ValueField(v) for v in values))
    doc.execute(create_pivot(doc.model, "ByManager", (SheetId(S1), 10, 0), definition), author="ana")
    put(doc, "ByManager", **flat)


def test_a_pivot_table_is_read_by_its_last_header_row_without_its_totals(sales):
    pivot(sales, "Amount")
    assert categories(sales) == ["East", "North", "West"]
    assert series(sales) == {"Kim": [300, 70, 0], "Lee": [0, 0, 120]}
    assert left_out(sales) == ["Total"]


def test_the_total_column_of_a_pivot_table_can_be_chosen(sales):
    pivot(sales, "Amount", channels={"value": ("Total",)})
    assert series(sales) == {"Total": [300, 70, 120]}


def test_a_pivot_table_in_rows_leaves_its_totals_out_too(sales):
    pivot(sales, "Amount", series_in="rows")
    assert categories(sales) == ["Kim", "Lee"]
    assert series(sales) == {"East": [300, 0], "North": [70, 0], "West": [0, 120]}


def test_a_pivot_table_without_a_column_field_has_one_header_row(sales):
    pivot(sales, "Amount", "Costs", columns=())
    assert categories(sales) == ["East", "North", "West"]
    assert list(series(sales)) == ["Sum of Amount", "Sum of Costs"]


def test_the_values_under_the_members_of_a_pivot_table_share_their_names_and_cannot_be_chosen(sales):
    pivot(sales, "Amount", "Costs")
    assert [c.pointer for c in drawing(sales).columns.columns][:2] == ["Region", None]
    assert [trace["name"] for trace in drawing(sales).figure["data"]] == ["Sum of Amount", "Sum of Costs"] * 2


def test_a_pivot_table_without_a_row_field_is_its_one_row(sales):
    pivot(sales, "Amount", rows=())
    assert len(categories(sales)) == 1 and series(sales)["Kim"] == [370]


# ------------------------------------------------------------------------- along what a kind's leading channel lies
# (E6.33 slice B, D1920 to D1922): line and area space dates by time; scatter sets numbers against numbers.
def _kind(along: str, accepts: tuple[str, ...] = ("number", "date", "category")):
    """A kind of a leading channel that lies ``along`` steps, time or values, and one of many numbers."""
    leading = ChannelDef("x", "X", leads=True, accepts=frozenset(accepts), along=along)
    values = ChannelDef("y", "Y", many=True, accepts=frozenset({"number"}), missing="gap")
    return ChartKind(
        "probe", "", "Probe", (leading, values), (), (), "categorical", {}, "svg", "basic",
        columns_of(("", "number", (1.0,)), ("1", "number", (2.0,))), lambda *_: Traces([], {}, legend=False), "",
    )  # fmt: skip


def _bound(doc, kind, cells: str, channels=None):
    put(doc, range=cells)
    columns = drawing(doc).columns
    return bind(kind, columns, channels or {})


DAYS = {"J1": "Day", "K1": "Amount", "J2": 46083, "J3": 46084, "J4": 46090, "K2": 300, "K3": 120, "K4": 90}


def test_dates_along_time_have_places_by_the_day_and_names_as_the_cells_show_them(doc):
    fill(doc, DAYS)
    date_format(doc, "J2:J4", "d mmm")
    bound = _bound(doc, _kind("time"), "J1:K4")
    assert bound.places == (46083.0, 46084.0, 46090.0)
    assert bound.categories == ("2 Mar", "3 Mar", "9 Mar")
    assert [one.values for one in bound.series] == [(300.0, 120.0, 90.0)]


def test_texts_and_numbers_along_time_are_steps_and_so_are_dates_along_steps(doc):
    fill(doc, {**DAYS, "L1": "Year", "L2": 2022, "L3": 2023, "L4": 2025})
    date_format(doc, "J2:J4", "d mmm")
    assert _bound(doc, _kind("time"), "J1:L4", {"x": (2,)}).places is None
    assert bind_sales(doc, _kind("steps")).places is None


def test_dates_out_of_order_along_time_are_drawn_as_they_are_and_said(doc):
    fill(doc, {**DAYS, "J3": 46092})
    date_format(doc, "J2:J4", "d mmm")
    bound = _bound(doc, _kind("time"), "J1:K4")
    assert bound.places == (46083.0, 46092.0, 46090.0)
    assert [(p.said(), p.hint, p.blocks) for p in bound.problems] == [
        ("The dates are not in order", "Sorting the table by them draws the line from left to right", False)
    ]


def test_a_leading_channel_of_values_takes_the_first_column_it_accepts(sales):
    put(sales)
    bound = bind_sales(sales, _kind("value", ("number", "date")))
    assert [column.header for column in bound.channels["x"]] == ["Amount"]
    assert [one.name for one in bound.series] == ["Costs"]
    assert bound.places == (300.0, 120.0, 70.0)
    assert [column.header for column in bound.left_out] == ["Region", "Manager"]
    assert bound.axis_titles == {}


def bind_sales(doc, kind, channels=None):
    return bind(kind, drawing(doc).columns, channels or {})


def test_rows_that_share_a_value_are_nothing_to_say_along_values(sales):
    fill(sales, {"C3": 300})
    put(sales)
    assert bind_sales(sales, _kind("value", ("number", "date"))).problems == ()
    assert [p.said() for p in bind_sales(sales, _kind("steps"), {"x": ("#3",)}).problems] == [
        "Several rows share a category: a chart does not add them up, a pivot table does"
    ]


def test_a_row_without_a_number_along_values_has_no_point_and_that_is_said(sales):
    fill(sales, {"C3": "n/a"})
    put(sales)
    bound = bind_sales(sales, _kind("value", ("number", "date")))
    assert bound.places == (300.0, None, 70.0)
    assert [p.said() for p in bound.problems] == ["Rows without a number have no point: 1"]


def test_a_split_along_values_keeps_each_row_to_its_own_series(sales):
    put(sales)
    kind = _kind("value", ("number", "date"))
    bound = bind_sales(sales, kind, {"x": ("#3",), "y": ("#4",), "split": ("#2",)})
    assert bound.places == (300.0, 120.0, 70.0)
    assert {one.name: one.values for one in bound.series} == {"Kim": (200.0, None, 60.0), "Lee": (None, 90.0, None)}
    assert bound.problems == ()


def test_a_split_along_time_has_the_place_of_each_date(doc):
    fill(doc, {**DAYS, "L1": "Region", "L2": "East", "L3": "West", "L4": "East", "J4": 46083})
    date_format(doc, "J2:J4", "d mmm")
    bound = _bound(doc, _kind("time"), "J1:L4", {"x": (0,), "y": (1,), "split": (2,)})
    assert (bound.categories, bound.places) == (("2 Mar", "3 Mar", "2 Mar"), (46083.0, 46084.0, 46083.0))
    assert {one.name: one.values for one in bound.series} == {"East": (300.0, None, 90.0), "West": (None, 120.0, None)}


def test_rows_of_one_x_split_along_values_stay_rows_of_their_own(sales):
    """Nothing is joined along values: two managers' rows at one Amount are two points, each of its series."""
    fill(sales, {"C3": 300})
    put(sales)
    kind = _kind("value", ("number", "date"))
    bound = bind_sales(sales, kind, {"x": ("#3",), "y": ("#4",), "split": ("#2",)})
    assert bound.places == (300.0, 300.0, 70.0)
    assert {one.name: one.values for one in bound.series} == {"Kim": (200.0, None, 60.0), "Lee": (None, 90.0, None)}
