"""Series colours from name cells (E6.33 slice C, D1878, D1879, D1886, D1888): the scenarios of
``chart-series-colours.feature`` that need no page, and the rules under the others.

A series takes the background of the cell that names it when that cell has a style of its own: not a built-in one, and
none another series name of the chart shares. The others get the eight colours by position, the first that no name
cell's colour equals. A repeated colour is marked as each kind marks it, a colour hard to see on white is outlined."""

from __future__ import annotations

import pytest
from chart_helpers import drawing, put, said, traces
from conftest import S1
from names_helpers import at, define, fill

from claudia_computes import SetCellStyle
from claudia_computes.chart_colours import OUTLINE, SERIES_COLOURS, NameCell, colouring, shown_colour
from claudia_computes.limits import MAX_COLS
from claudia_computes.refs import SheetId
from claudia_computes.testing import a_chart
from claudia_core import ChangeStyle, CreateStyle, SetRole, StyleDef, UpdateAsset

TEAL, IRIS, ROSE, APRICOT = SERIES_COLOURS[:4]
GREEN, RED, SUNNY = "#2E7D32", "#C62828", "#FFF59D"
SALES = {
    "A1": "Region", "B1": "Revenue", "C1": "Cost", "D1": "Profit",
    "A2": "East", "B2": 300, "C2": 200, "D2": 100,
    "A3": "West", "B3": 180, "C3": 120, "D3": 60,
}  # fmt: skip
#: What tells a series apart besides its colour, in the words of the panel.
MARKED = {"bar": "hatched", "line": "dashed", "area": "hatched", "scatter": "drawn in another shape"}


@pytest.fixture
def sales(doc):
    """The table "Sales" of the feature: its header row has the built-in style Header, and the styles "Money in" (green)
    and "Money out" (red) are there to give."""
    fill(doc, SALES)
    define(doc, "Sales", "A1:D3", header=True, grows=True)
    give(doc, "A1:D1", "header")
    style(doc, "money-in", "Money in", GREEN)
    style(doc, "money-out", "Money out", RED)
    return doc


def style(doc, style_id: str, name: str, background: str | None = None, *, parent: str = "body-text", **more) -> None:
    css = {} if background is None else {"background-color": background}
    doc.execute(CreateStyle(StyleDef(style_id, name, "", parent, css, **more)), author="ana")


def give(doc, cells: str, style_id: str) -> None:
    """Give the boxes of ``cells`` a style, as a person does (the last action wins)."""
    first, _, last = cells.partition(":")
    (r0, c0), (r1, c1) = at(first), at(last or first)
    doc.execute(SetCellStyle.applying(doc.model, SheetId(S1), "box", (r0, c0, r1, c1), style_id), author="ana")


def drawn(doc, name: str | None = None) -> list[dict]:
    """The traces of the series, without the dark edges under lines hard to see."""
    return [one for one in traces(doc, name) if not (one.get("showlegend") is False and one.get("hoverinfo") == "skip")]


def colours(doc) -> dict[str, str]:
    """The colour of each series, as the figure draws it, whatever the kind."""
    found: dict[str, str] = {}
    for one in drawn(doc):
        if "fillcolor" in one:  # (an area: its fill, whose top edge may be dark)
            red, green, blue = (int(part) for part in one["fillcolor"][5:].split(",")[:3])
            found[one["name"]] = f"#{red:02X}{green:02X}{blue:02X}"
            continue
        uses_marker = one["type"] == "bar" or one.get("mode") == "markers"
        found[one["name"]] = one["marker"]["color"] if uses_marker else one["line"]["color"]
    return found


def mark_of(doc, kind: str, name: str) -> object:
    """What tells a series apart besides its colour: a hatch, a dash, a shape (``None``: nothing)."""
    one = drawn(doc, name)[0]
    if kind == "bar":
        return one["marker"].get("pattern", {}).get("shape")
    if kind == "area":
        return one.get("fillpattern", {}).get("shape")
    if kind == "line":
        return one["line"].get("dash")
    return one["marker"].get("symbol")


def bar(doc, **flat) -> None:
    put(doc, "Sales", **flat)


# ------------------------------------------------------------------------------------------------------- the rule
@pytest.mark.must_not_break("E6.33")
def test_two_names_with_styles_of_their_own_take_their_colours(sales):
    """The key risk of slice C: a header coloured by hand does not colour its series, and the sheet is no legend."""
    give(sales, "B1", "money-in")
    give(sales, "C1", "money-out")
    bar(sales)
    assert colours(sales) == {"Revenue": GREEN, "Cost": RED, "Profit": TEAL}


def test_an_ordinary_header_row_colours_nothing(sales):
    bar(sales)
    assert colours(sales) == {"Revenue": TEAL, "Cost": IRIS, "Profit": ROSE}
    assert said(sales) == []


def test_a_style_on_the_whole_header_row_colours_nothing(sales):
    style(sales, "my-header", "My header", APRICOT)
    sales.execute(SetCellStyle.applying(sales.model, SheetId(S1), "box", (0, 0, 0, MAX_COLS - 1), "my-header"),
                  author="ana")  # fmt: skip
    bar(sales)
    assert colours(sales) == {"Revenue": TEAL, "Cost": IRIS, "Profit": ROSE}


def test_two_names_that_share_a_style_get_colours_by_position(sales):
    give(sales, "B1", "money-in")
    give(sales, "D1", "money-in")
    give(sales, "C1", "money-out")
    bar(sales)
    assert colours(sales) == {"Revenue": TEAL, "Cost": RED, "Profit": IRIS}


def test_a_names_colour_that_is_one_of_the_eight_is_not_given_to_another_series(sales):
    style(sales, "ours", "Ours", TEAL)
    give(sales, "C1", "ours")
    bar(sales)
    assert colours(sales) == {"Revenue": IRIS, "Cost": TEAL, "Profit": ROSE}


def test_a_colour_near_one_of_the_eight_takes_nothing_away(sales):
    style(sales, "almost", "Almost teal", "#13917E")
    give(sales, "C1", "almost")
    bar(sales)
    assert colours(sales) == {"Revenue": TEAL, "Cost": "#13917E", "Profit": IRIS}


def test_only_the_name_cell_decides(sales):
    give(sales, "B2:B3", "money-out")
    bar(sales)
    assert colours(sales)["Revenue"] == TEAL


def test_a_style_without_a_background_colours_nothing(sales):
    sales.execute(CreateStyle(StyleDef("bold", "Bold name", "", "body-text", {"font-weight": "700"})), author="ana")
    give(sales, "B1", "bold")
    bar(sales)
    assert colours(sales) == {"Revenue": TEAL, "Cost": IRIS, "Profit": ROSE}


def test_a_built_in_style_never_counts_not_even_alone(sales):
    give(sales, "B1", "input")
    bar(sales)
    assert colours(sales) == {"Revenue": TEAL, "Cost": IRIS, "Profit": ROSE}


def test_a_name_taken_out_of_the_chart_shares_its_style_no_more(sales):
    give(sales, "B1", "money-in")
    give(sales, "D1", "money-in")
    bar(sales)
    assert colours(sales) == {"Revenue": TEAL, "Cost": IRIS, "Profit": ROSE}
    pointers = tuple(column.pointer for column in drawing(sales).bound.channels["value"])[:2]
    taken_out = a_chart("c1", source="Sales", channels={"value": pointers}).to_data()
    sales.execute(UpdateAsset("chart", "c1", taken_out), author="ana")
    assert colours(sales) == {"Revenue": GREEN, "Cost": TEAL}


def test_only_series_names_count_for_sharing_not_the_header_of_the_categories(sales):
    give(sales, "A1", "money-in")
    give(sales, "B1", "money-in")
    bar(sales)
    assert colours(sales)["Revenue"] == GREEN


def test_an_empty_name_cell_with_a_style_of_its_own_counts(sales):
    fill(sales, {"C1": ""})
    give(sales, "C1", "money-out")
    bar(sales)
    assert RED in colours(sales).values()


# ------------------------------------------------------------------------------------------- which backgrounds count
def test_a_fill_given_by_hand_counts(sales):
    """A fill given by hand is a style still to name, based on the style the cell had."""
    style(sales, "header-changed", "Header (changed)", RED, parent="header", to_name=True)
    give(sales, "C1", "header-changed")
    bar(sales)
    assert colours(sales)["Cost"] == RED


def test_a_background_the_style_takes_from_its_parent_counts(sales):
    style(sales, "money-in-bold", "Money in, bold", parent="money-in")
    give(sales, "B1", "money-in-bold")
    bar(sales)
    assert colours(sales)["Revenue"] == GREEN


def test_a_palette_colour_counts_at_full_strength_and_takes_its_colour_of_the_eight(sales):
    style(sales, "ours", "Ours", "@accent/14")
    give(sales, "B1", "ours")
    bar(sales)
    assert colours(sales) == {"Revenue": IRIS, "Cost": TEAL, "Profit": ROSE}


def test_a_changed_palette_colour_recolours_the_chart(sales):
    style(sales, "ours", "Ours", "@accent")
    give(sales, "B1", "ours")
    bar(sales)
    sales.execute(SetRole("accent", "#2A78D6"), author="ana")
    assert colours(sales) == {"Revenue": "#2A78D6", "Cost": TEAL, "Profit": IRIS}


def test_a_templates_style_counts(sales):
    style(sales, "target", "Target", GREEN, origin="template")
    give(sales, "B1", "target")
    bar(sales)
    assert colours(sales)["Revenue"] == GREEN


@pytest.mark.parametrize(
    "background", ["transparent", "#2E7D3200", "rgba(46, 125, 50, 0)", "#FFFFFF", "#fff", "white", "hsl(0 0% 100%)"]
)
def test_a_background_nobody_sees_and_white_colour_nothing(sales, background):
    style(sales, "clear", "Clear", background)
    give(sales, "B1", "clear")
    bar(sales)
    assert colours(sales)["Revenue"] == TEAL
    assert said(sales) == []


@pytest.mark.parametrize(
    ("value", "colour"),
    [("#2e7d32", GREEN), ("#2E7D3280", GREEN), ("#0806", "#008800"), ("rgb(46, 125, 50)", GREEN),
     ("rgba(46,125,50,0.3)", GREEN), ("rgb(46 125 50)", GREEN), ("rgb(46 125 50 / 0.5)", GREEN),
     ("rgb(18% 49% 19.6%)", GREEN), ("RGB(46, 125, 50)", GREEN), ("green", "#008000"), ("RebeccaPurple", "#663399"),
     ("lightyellow", "#FFFFE0"), ("hsl(120, 100%, 25%)", "#008000"), ("hsl(120deg 100% 25%)", "#008000"),
     ("hsla(240, 100%, 50%, 0.4)", "#0000FF"), ("hsl(0 100% 50% / 50%)", "#FF0000"),
     ("hsl(-240, 100%, 50%)", "#00FF00"),
     ("@accent/14", IRIS), ("@accent", IRIS), ("@nothing", None), ("", None), (None, None)],
)  # fmt: skip
def test_the_colour_a_background_shows_at_full_strength(value, colour):
    """Every form a style may hold a colour in (``claudia_core.css``) gives the colour the cell shows (D1879)."""
    assert shown_colour(value, {"accent": IRIS.lower()}) == colour


@pytest.mark.parametrize(
    "value",
    ["transparent", "white", "WHITE", "#fff", "#FFFFFF00", "rgba(46, 125, 50, 0)", "rgb(46 125 50 / 0%)",
     "hsla(120, 100%, 25%, 0)", "hsl(0, 0%, 100%)", "rgb(100% 100% 100%)"],
)  # fmt: skip
def test_no_background_nobody_sees_and_white_are_no_colour(value):
    assert shown_colour(value, {}) is None


def test_currentcolor_is_the_colour_of_the_cells_words():
    assert shown_colour("currentColor", {}, words="#2e7d32") == GREEN
    assert shown_colour("currentcolor", {"text": "#1f1a33"}, words="@text") == "#1F1A33"
    assert shown_colour("currentcolor", {}) is None


def test_every_colour_a_style_may_hold_has_a_colour():
    """No form ``claudia_core.css`` accepts falls back to colours by position for want of a reading."""
    from claudia_core.css import COLOR_NAMES

    assert len(COLOR_NAMES) == 148
    assert all(shown_colour(name, {}) or name == "white" for name in COLOR_NAMES)


# ---------------------------------------------------------------------------------------------- where the name cell is
def test_with_series_in_rows_the_first_cell_of_the_row(sales):
    give(sales, "A2", "money-in")
    put(sales, range="A1:D3", series_in="rows")
    assert colours(sales) == {"East": GREEN, "West": TEAL}


def test_without_a_header_row_there_is_no_name_cell(sales):
    give(sales, "B1", "money-in")
    put(sales, range="B1:D3", header_row=False)
    assert next(iter(colours(sales).values())) == TEAL


def test_in_a_sql_result_it_is_the_cell_at_that_place(sales):
    fill(sales, {"F1": '=SQL("SELECT Region, Revenue, Cost FROM Sales")'})
    give(sales, "G1", "money-in")
    put(sales, range="F1:H3")
    assert colours(sales) == {"Revenue": GREEN, "Cost": TEAL}
    fill(sales, {"F1": '=SQL("SELECT Region, Cost, Revenue FROM Sales")'})
    assert colours(sales) == {"Cost": GREEN, "Revenue": TEAL}


def test_the_series_of_split_by_are_coloured_by_position(doc):
    rows = [("Month", "Region", "Amount"), ("Jan", "East", 300), ("Jan", "West", 100), ("Feb", "East", 120),
            ("Feb", "West", 200)]  # fmt: skip
    fill(doc, {f"{c}{r}": v for r, row in enumerate(rows, start=1) for c, v in zip("FGH", row, strict=True)})
    style(doc, "money-in", "Money in", GREEN)
    give(doc, "H1", "money-in")
    give(doc, "G2", "money-in")
    put(doc, range="F1:H5", kind="line", channels={"category": (0,), "value": (2,), "split": (1,)})
    assert colours(doc) == {"East": TEAL, "West": IRIS}


# ------------------------------------------------------------------------------------------ two styles, one background
@pytest.mark.parametrize("kind", list(MARKED))
def test_what_each_kind_draws_of_two_styles_with_one_background(sales, kind):
    style(sales, "income", "Income", GREEN)
    give(sales, "C1", "money-in")
    give(sales, "D1", "income")
    put(sales, "Sales", kind=kind)
    assert colours(sales)["Cost"] == colours(sales)["Profit"] == GREEN
    assert mark_of(sales, kind, "Cost") in (None, "solid", "circle")
    assert mark_of(sales, kind, "Profit") not in (None, "solid", "circle")
    assert said(sales) == [f"Profit has the same colour as Cost and is {MARKED[kind]}"]


def test_three_series_with_one_background_are_told_apart_from_each_other_too(sales):
    for number, cell in enumerate(("B1", "C1", "D1")):
        style(sales, f"green-{number}", f"Green {number}", GREEN)
        give(sales, cell, f"green-{number}")
    put(sales, "Sales", kind="line")
    assert [mark_of(sales, "line", name) for name in ("Revenue", "Cost", "Profit")] == [None, "dash", "dot"]


def test_a_style_that_changes_away_from_the_same_background_ends_the_mark(sales):
    style(sales, "income", "Income", GREEN)
    give(sales, "C1", "money-in")
    give(sales, "D1", "income")
    bar(sales)
    sales.execute(ChangeStyle("income", {"background-color": RED}), author="ana")
    assert colours(sales)["Profit"] == RED and mark_of(sales, "bar", "Profit") is None
    assert said(sales) == []


# ------------------------------------------------------------------------------------------------------ hard to see
@pytest.mark.parametrize("kind", list(MARKED))
def test_what_each_kind_draws_of_a_colour_hard_to_see(sales, kind):
    style(sales, "sunny", "Sunny", SUNNY)
    give(sales, "C1", "sunny")
    put(sales, "Sales", kind=kind)
    assert colours(sales)["Cost"] == SUNNY
    cost = traces(sales, "Cost")
    if kind in ("bar", "scatter"):
        assert cost[0]["marker"]["line"] == {"color": OUTLINE, "width": 1}
        assert "line" not in traces(sales, "Profit")[0]["marker"]
    elif kind == "line":
        edge, line = cost
        assert edge["line"] == {"color": OUTLINE, "width": 4} and edge["showlegend"] is False
        assert line["line"] == {"color": SUNNY, "width": 2}
    else:
        assert cost[0]["line"] == {"color": OUTLINE, "width": 1.5}
    assert said(sales) == ["Cost is hard to see on white"]


def test_a_palette_colour_can_be_hard_to_see_as_well(sales):
    style(sales, "lit", "Lit", "@highlight")
    give(sales, "C1", "lit")
    bar(sales)
    assert colours(sales)["Cost"] == "#F2A057"
    assert said(sales) == ["Cost is hard to see on white"]


def test_a_contrast_of_3_or_more_needs_nothing(sales):
    style(sales, "apricot", "Apricot", APRICOT)
    give(sales, "C1", "apricot")
    bar(sales)
    assert "line" not in traces(sales, "Cost")[0]["marker"] and said(sales) == []


# ----------------------------------------------------------------------------------------------- more than eight series
def test_two_names_of_ten_have_colours_of_their_own_and_nothing_is_patterned():
    looks = colouring([None, None, NameCell("in", GREEN), None, NameCell("out", RED), *[None] * 5]).looks
    assert looks[2].colour == GREEN and looks[4].colour == RED
    others = [look for number, look in enumerate(looks) if number not in (2, 4)]
    assert [look.colour for look in others] == list(SERIES_COLOURS)
    assert all(look.mark == 0 for look in looks)


@pytest.mark.parametrize("kind", list(MARKED))
def test_the_ninth_series_by_position_is_marked_as_each_kind_marks(doc, kind):
    """Nine columns of numbers beside the months; a scatter chart's X is the first of them, so it has one more."""
    letters = "BCDEFGHIJK" if kind == "scatter" else "BCDEFGHIJ"
    fill(doc, {"A1": "Month", "A2": "Jan", "A3": "Feb", **{f"{c}1": f"S{n + 1}" for n, c in enumerate(letters)}})
    fill(doc, {f"{c}{r}": n + r for n, c in enumerate(letters) for r in (2, 3)})
    put(doc, range=f"A1:{letters[-1]}3", kind=kind)
    names = list(colours(doc))
    assert len(names) == 9 and colours(doc)[names[8]] == TEAL
    assert mark_of(doc, kind, names[0]) in (None, "solid", "circle")
    assert mark_of(doc, kind, names[8]) not in (None, "solid", "circle")
    assert said(doc) == []


def test_each_further_series_of_one_colour_takes_the_next_mark():
    looks = colouring([NameCell(f"s{n}", GREEN) for n in range(3)] + [None] * 9).looks
    assert [look.mark for look in looks[:3]] == [0, 1, 2]
    assert looks[-1].colour == SERIES_COLOURS[0] and looks[-1].mark == 1
    assert len({(look.colour, look.mark) for look in looks}) == len(looks)


def test_64_series_by_position_all_differ():
    looks = colouring([None] * 64).looks
    assert len({(look.colour, look.mark) for look in looks}) == 64


# ---------------------------------------------------------------------------------------------- at once, everywhere
def test_undo_gives_the_colour_back(sales):
    bar(sales)
    give(sales, "B1", "money-in")
    assert colours(sales)["Revenue"] == GREEN
    sales.undo("ana")
    assert colours(sales)["Revenue"] == TEAL


def test_nothing_of_the_colours_is_stored_in_the_chart(sales):
    give(sales, "B1", "money-in")
    bar(sales)
    assert GREEN not in str(sales.model.charts["c1"].to_data()).upper()


def test_a_name_that_repeats_a_colour_used_by_position_is_no_clash_of_two_names():
    """Teal by position in the second round, then a name of teal: told apart, but no two names share a background."""
    names = [None] * 9 + [NameCell("ours", SERIES_COLOURS[1])]
    coloured = colouring(names)
    assert coloured.same_as == {}
    assert len({(look.colour, look.mark) for look in coloured.looks}) == 10


def test_a_split_into_one_series_takes_nothing_of_its_value_columns_header(doc):
    """With one series the value column's header would be no shared style: the split still has no name cell."""
    rows = [("Month", "Region", "Amount"), ("Jan", "East", 300), ("Feb", "East", 120)]
    fill(doc, {f"{c}{r}": v for r, row in enumerate(rows, start=1) for c, v in zip("FGH", row, strict=True)})
    style(doc, "money-in", "Money in", GREEN)
    give(doc, "H1", "money-in")
    put(doc, range="F1:H3", kind="line", channels={"category": (0,), "value": (2,), "split": (1,)})
    assert colours(doc) == {"East": TEAL}


@pytest.mark.parametrize(
    ("background", "colour"),
    [("green", "#008000"), ("hsl(123 46% 34%)", "#2F7F33"), ("rgb(18% 49% 19.6%)", GREEN)],
)
def test_a_style_whose_background_is_a_word_or_hsl_colours_its_series(sales, background, colour):
    style(sales, "worded", "Worded", background)
    give(sales, "B1", "worded")
    bar(sales)
    assert colours(sales)["Revenue"] == colour


def test_a_background_of_the_words_colour_is_that_colour(sales):
    style(sales, "inked", "Inked", "currentcolor")
    sales.execute(ChangeStyle("inked", {"color": GREEN}), author="ana")
    give(sales, "B1", "inked")
    bar(sales)
    assert colours(sales)["Revenue"] == GREEN
