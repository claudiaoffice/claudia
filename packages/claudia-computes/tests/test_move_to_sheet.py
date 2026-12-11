""" "Move to Sheet" (UX-119, D1867, D1869): a chart on a slide goes beside its cells in one step, where it can be seen,
and a slide left empty goes with it."""

import re
from pathlib import Path

import pytest
from conftest import S1, chart_spec, reopen

from claudia_computes import (
    AddSheet,
    CellAnchor,
    CellRef,
    DefineName,
    NamedRange,
    RangeRef,
    RemoveName,
    RemoveSheet,
    ResizeLines,
    SetCells,
    SheetId,
    chart_steps,
)
from claudia_computes.chart_steps import NewChart
from claudia_computes.limits import SHOWN_COLS, SHOWN_ROWS
from claudia_computes.names import id_of
from claudia_core import AddObject, MoveObject, ObjectBody, Refusal, SlideAnchor, UndoConflict, paragraph_for

S2 = "s2"
ROOT = Path(__file__).resolve().parents[3]


def cells(first_row: int, first_col: int, last_row: int, last_col: int, sheet: str = S1) -> dict:
    return RangeRef(
        CellRef(first_row, first_col, SheetId(sheet)), CellRef(last_row, last_col, SheetId(sheet))
    ).to_dict()


SALES = {"range": cells(0, 0, 3, 1)}  # A1:B4
REGIONS = {"named": id_of(None, "Regions")}


def chart(title: str = "Sales", n: int = 1, **where) -> NewChart:
    definition = chart_spec(f"c{n}").to_data()
    definition["subplots"][0]["source"] = {"series_in": "columns", "header_row": True, **(where or SALES)}
    return NewChart(f"c{n}", f"o{n}", title, definition)


def as_slide(doc, new: NewChart | None = None, *, after: str = S1, slide: str = "p1") -> None:
    name = f"Slide {slide[1:]}"
    step = chart_steps.as_new_slide(doc.model, new or chart(), slide_id=slide, slide_name=name, after=after)
    doc.execute(step, author="ana")


def to_sheet(doc, object_id: str = "o1"):
    return doc.execute(chart_steps.to_sheet(doc.model, object_id), author="ana")


def at(doc, object_id: str = "o1") -> tuple[str, int, int]:
    anchor = doc.model.get_object(object_id).anchor
    assert isinstance(anchor, CellAnchor)
    return str(anchor.sheet), anchor.row, anchor.col


def size(doc, object_id: str = "o1") -> tuple[int, int]:
    body = doc.model.get_object(object_id).body
    return body.w, body.h


def tabs(doc) -> list[str]:
    return [tab.id for tab in doc.model.tabs]


def text_box(doc, object_id: str = "t1", slide: str = "p1", author: str = "ana") -> None:
    body = ObjectBody(object_id, "text", 400, 200, "plain-box", paragraph=paragraph_for(object_id, "body-text", "Note"))
    doc.execute(AddObject(body, SlideAnchor(slide, 100, 100).to_data()), author=author)


def write(doc, sheet: str, *positions: tuple[int, int]) -> None:
    content = {"t": "number", "v": 1}
    doc.execute(SetCells(SheetId(sheet), tuple((r, c, dict(content)) for r, c in positions)), author="ana")


@pytest.fixture
def regions(doc):
    """The table "Regions" on A1:B4 of Sheet1, and a second sheet Costs."""
    doc.execute(AddSheet(S2, "Costs"), author="ana")
    area = RangeRef.from_dict(cells(0, 0, 3, 1))
    doc.execute(DefineName(NamedRange("Regions", None, area, header=True, grows=True)), author="ana")
    return doc


# -- the way back -----------------------------------------------------------------------------------------------------
def test_the_chart_is_beside_its_cells_and_the_empty_slide_is_gone(doc):
    as_slide(doc)
    done = chart_steps.to_sheet(doc.model, "o1")
    doc.execute(done, author="ana")
    assert at(doc) == (S1, 0, 3) and size(doc) == (480, 300)
    assert tabs(doc) == [S1]
    body = doc.model.get_object("o1").body
    assert (body.chart, body.name) == ("c1", "Sales")
    assert done.label == "Move to sheet"
    assert reopen(doc).model.serialize() == doc.model.serialize()


def test_one_undo_puts_the_chart_and_its_slide_back_and_redo_moves_it_again(doc):
    doc.execute(AddSheet(S2, "Costs"), author="ana")
    as_slide(doc)
    before = doc.model.get_object("o1")
    to_sheet(doc)
    doc.undo("ana")
    assert doc.model.get_object("o1") == before
    assert tabs(doc) == [S1, "p1", S2] and doc.model.thing_name("p1") == "Slide 1"
    doc.redo("ana")
    assert at(doc) == (S1, 0, 3) and size(doc) == (480, 300) and tabs(doc) == [S1, S2]


def test_undo_puts_it_back_between_what_lies_over_and_under_it(doc):
    as_slide(doc)
    text_box(doc, "t1")
    doc.execute(chart_steps.on_slide(doc.model, chart("More sales", 2), "p1"), author="ana")
    text_box(doc, "t2")
    to_sheet(doc, "o2")
    assert doc.model.stack_of("p1") == ("t2", "t1", "o1") and tabs(doc) == [S1, "p1"]
    doc.undo("ana")
    assert doc.model.stack_of("p1") == ("t2", "o2", "t1", "o1")


def test_there_and_back_does_not_remember_the_old_place(doc):
    doc.execute(chart_steps.on_sheet(doc.model, chart(), CellAnchor(SheetId(S1), 9, 5), 200, 150), author="ana")
    doc.execute(chart_steps.to_new_slide(doc.model, "o1", slide_id="p1", slide_name="Slide 1"), author="ana")
    to_sheet(doc)
    assert at(doc) == (S1, 0, 3) and size(doc) == (480, 300)


def test_only_a_chart_on_a_slide_moves_to_a_sheet(doc):
    as_slide(doc)
    text_box(doc)
    with pytest.raises(Refusal, match="on a slide"):
        chart_steps.to_sheet(doc.model, "t1")
    to_sheet(doc)
    with pytest.raises(Refusal, match="on a slide"):
        chart_steps.to_sheet(doc.model, "o1")


# -- which sheet, which place -----------------------------------------------------------------------------------------
def test_it_goes_to_the_sheet_of_its_source_level_with_its_first_row(doc):
    doc.execute(AddSheet(S2, "Costs"), author="ana")
    as_slide(doc, chart(range=cells(5, 2, 8, 4)), after=S2)  # C6:E9
    to_sheet(doc)
    assert at(doc) == (S1, 5, 6)  # G6


def test_a_name_is_the_cells_it_has_now(regions):
    area = RangeRef.from_dict(cells(0, 0, 3, 2))  # the table took in a column
    as_slide(regions, chart(**REGIONS), after=S2)
    regions.execute(DefineName(NamedRange("Regions", None, area, header=True, grows=True)), author="ana")
    to_sheet(regions)
    assert at(regions) == (S1, 0, 4)


def test_the_cell_of_a_query_stands_for_a_result_it_does_not_have(doc):
    doc.execute(AddSheet(S2, "Costs"), author="ana")
    doc.execute(DefineName(NamedRange("Top", None, anchor=(SheetId(S2), 2, 1))), author="ana")
    as_slide(doc, chart(named=id_of(None, "Top")))
    to_sheet(doc)
    assert at(doc) == (S2, 2, 3)  # D3


def gone(doc, *, after: str = S2) -> None:
    as_slide(doc, chart(**REGIONS), after=after)
    doc.execute(RemoveName(None, "Regions"), author="ana")


def test_when_its_source_is_gone_it_goes_to_the_nearest_sheet_to_the_left(regions):
    gone(regions)
    as_slide(regions, chart("Other", 2), after=S2, slide="p2")  # a slide between the sheet and the chart's slide
    write(regions, S2, (4, 2))  # what is written there ends at C5
    to_sheet(regions)
    assert at(regions) == (S2, 0, 4) and size(regions) == (480, 300)  # E1


def test_a_sheet_to_the_left_comes_before_a_nearer_one_to_the_right(regions):
    gone(regions)
    as_slide(regions, chart("Other", 2), after=S2, slide="p2")
    regions.execute(AddSheet("s3", "Notes"), author="ana")
    assert tabs(regions) == [S1, S2, "p2", "p1", "s3"]
    to_sheet(regions)
    assert at(regions)[0] == S2


def test_on_an_empty_sheet_it_goes_to_a1(regions):
    gone(regions)
    to_sheet(regions)
    assert at(regions) == (S2, 0, 0)


def test_with_no_sheet_to_the_left_it_goes_to_the_nearest_to_the_right(regions):
    gone(regions, after=S1)
    regions.execute(RemoveSheet(SheetId(S1)), author="ana")
    assert tabs(regions) == ["p1", S2]
    to_sheet(regions)
    assert at(regions) == (S2, 0, 0)


def test_a_workbook_with_no_sheet_refuses(regions):
    gone(regions)
    regions.execute(RemoveSheet(SheetId(S1)), author="ana")
    regions.execute(RemoveSheet(SheetId(S2)), author="ana")
    with pytest.raises(Refusal, match="This workbook has no sheet"):
        chart_steps.to_sheet(regions.model, "o1")


# -- it can be seen where it lands ------------------------------------------------------------------------------------
def test_with_no_room_beside_its_cells_it_goes_below_as_far_left_as_it_needs(doc):
    as_slide(doc, chart(range=cells(0, SHOWN_COLS - 3, 3, SHOWN_COLS - 1)))  # ZX1:ZZ4
    to_sheet(doc)
    assert at(doc) == (S1, 5, SHOWN_COLS - 5)  # ZV6: five columns of 96 are 480


def test_below_wide_cells_it_starts_where_they_start(doc):
    as_slide(doc, chart(range=cells(0, 0, 3, SHOWN_COLS - 1)))
    to_sheet(doc)
    assert at(doc) == (S1, 5, 0)


def test_the_widths_the_columns_have_say_whether_there_is_room(doc):
    as_slide(doc, chart(range=cells(0, SHOWN_COLS - 6, 3, SHOWN_COLS - 5)))  # three columns left beside the empty one
    doc.execute(ResizeLines(SheetId(S1), "col", ((SHOWN_COLS - 1, 288.0),)), author="ana")
    to_sheet(doc)
    assert at(doc) == (S1, 0, SHOWN_COLS - 3)


def test_for_cells_beyond_what_is_shown_it_goes_where_it_can_be_seen(doc):
    as_slide(doc, chart(range=cells(0, 16_000, 3, 16_001)))
    to_sheet(doc)
    assert at(doc) == (S1, 5, SHOWN_COLS - 5)


def test_with_no_room_below_either_it_goes_over_its_cells(doc):
    as_slide(doc, chart(range=cells(0, SHOWN_COLS - 3, SHOWN_ROWS - 1, SHOWN_COLS - 1)))
    to_sheet(doc)
    assert at(doc) == (S1, 0, SHOWN_COLS - 3)


def test_the_sheet_as_shown_is_the_one_the_web_client_shows():
    text = (ROOT / "web" / "app" / "lib" / "cells.ts").read_text(encoding="utf-8")
    shown = {name: int(n.replace("_", "")) for name, n in re.findall(r"export const VIEW_(\w+) = ([\d_]+)", text)}
    assert shown == {"ROWS": SHOWN_ROWS, "COLS": SHOWN_COLS}


def test_it_floats_over_cells_and_steps_past_an_object_at_exactly_that_cell(doc):
    write(doc, S1, (0, 3), (2, 7))
    as_slide(doc)
    as_slide(doc, chart("More sales", 2), slide="p2")
    to_sheet(doc, "o1")
    to_sheet(doc, "o2")
    assert at(doc, "o1") == (S1, 0, 3) and at(doc, "o2") == (S1, 1, 4)
    assert doc.model.stack_of(S1) == ("o2", "o1")


# -- undo never takes a colleague's work away -------------------------------------------------------------------------
def test_undo_after_a_colleague_moved_the_chart_is_refused(doc):
    as_slide(doc)
    to_sheet(doc)
    doc.execute(MoveObject("o1", CellAnchor(SheetId(S1), 9, 5).to_data()), author="ben")
    with pytest.raises(UndoConflict, match="ben changed this after you"):
        doc.undo("ana")
    assert at(doc) == (S1, 9, 5)


def test_undo_after_a_colleague_took_the_name_of_the_slide_is_refused(doc):
    as_slide(doc)
    to_sheet(doc)
    step = chart_steps.as_new_slide(doc.model, chart("Other", 2), slide_id="p2", slide_name="Slide 1", after=S1)
    doc.execute(step, author="ben")
    with pytest.raises(UndoConflict, match="ben changed this after you"):  # the slide would take ben's name back
        doc.undo("ana")
    assert at(doc) == (S1, 0, 3) and tabs(doc) == [S1, "p2"]


def test_undo_after_a_colleague_emptied_the_slide_that_stayed_says_that_the_slide_is_gone(doc):
    as_slide(doc)
    text_box(doc)
    to_sheet(doc)
    doc.execute(chart_steps.removal(doc.model, ["t1"]), author="ben")
    with pytest.raises(UndoConflict, match="ben changed this after you"):  # the slide it was on went with ben's step
        doc.undo("ana")
    assert at(doc) == (S1, 0, 3) and size(doc) == (480, 300)
