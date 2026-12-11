"""AR-37: an undo in a workbook never overwrites a colleague's work, decided by the footprints of the steps (D46).

Each test is a gap the audit of the old per-command lists found, or a case they handled that must still hold."""

import pytest
from conftest import S1, add, image_asset, image_object, move
from names_helpers import name

from claudia_computes import (
    AddSheet,
    AddSlide,
    DefineName,
    DeleteRows,
    InsertCols,
    InsertRows,
    RemoveSheet,
    RemoveSlide,
    ResizeLines,
    SetCells,
    SetCellStyle,
    SetSheetPrint,
    SheetPrintSetup,
    Structure,
)
from claudia_core import (
    AddObject,
    DefineAsset,
    ObjectBody,
    RenameThing,
    SlideAnchor,
    UndoConflict,
    paragraph_for,
)


def put(doc, row, col, value, author="ana", sheet=S1):
    doc.execute(SetCells(sheet, ((row, col, {"t": "value", "v": value}),)), author=author)


def named(doc, text, area, author="ben", sheet=S1):
    doc.execute(DefineName(name(text, area, sheet=sheet)), author=author)


def rows_put_in(doc, at=2, count=3, author="ana"):
    """Ana puts in rows; her undo deletes them again."""
    doc.execute(Structure(InsertRows(S1, at, count)), author=author)


def text_box(object_id="t1", slide="p1"):
    body = ObjectBody(object_id, "text", 400, 200, "plain-box", paragraph=paragraph_for(object_id, "body-text", "East"))
    return AddObject(body, SlideAnchor(slide, 100, 100).to_data())


# -- deleting the rows I put in --------------------------------------------------------------------------------------
def test_undoing_my_rows_is_refused_once_a_colleague_styled_cells_in_them(doc):
    rows_put_in(doc)
    doc.execute(SetCellStyle.applying(doc.model, S1, "box", (3, 0, 3, 1), "input"), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")


def test_undoing_my_rows_is_refused_once_a_colleague_resized_one_of_them(doc):
    rows_put_in(doc)
    doc.execute(ResizeLines(S1, "row", ((3, 60),)), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")


def test_undoing_my_rows_is_refused_once_a_colleague_put_a_picture_in_them(doc):
    rows_put_in(doc)
    asset = image_asset()
    doc.execute(DefineAsset("image", asset.to_data()), author="ben")
    doc.execute(add(image_object("i1", asset=asset, row=4, col=1)), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")


def test_undoing_my_rows_is_refused_once_a_colleague_moved_a_picture_into_them(doc):
    asset = image_asset()
    doc.execute(DefineAsset("image", asset.to_data()), author="ben")
    doc.execute(add(image_object("i1", asset=asset, row=20, col=1)), author="ben")
    rows_put_in(doc)
    doc.execute(move("i1", 3, 1), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")


def test_undoing_my_rows_is_refused_once_a_colleague_named_cells_in_them(doc):
    rows_put_in(doc)
    named(doc, "Bens", "A4:B4")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")


def test_undoing_my_rows_goes_through_when_a_colleague_worked_below_them(doc):
    rows_put_in(doc)
    doc.execute(SetCellStyle.applying(doc.model, S1, "box", (9, 0, 9, 1), "input"), author="ben")
    doc.execute(ResizeLines(S1, "row", ((9, 60),)), author="ben")
    doc.undo("ana")
    assert doc.model.sheet(S1).cells == {}


def test_undoing_my_columns_goes_through_when_a_colleague_resized_a_row(doc):
    """A row's height is no part of the columns."""
    doc.execute(Structure(InsertCols(S1, 2, 2)), author="ana")
    doc.execute(ResizeLines(S1, "row", ((3, 60),)), author="ben")
    doc.undo("ana")


# -- the sheet I added (CODE-173), now by what lies in it --------------------------------------------------------------
@pytest.mark.parametrize(
    "work",
    [
        pytest.param(
            lambda doc: doc.execute(SetSheetPrint("s2", SheetPrintSetup(gridlines=True)), author="ben"), id="print"
        ),
        pytest.param(lambda doc: doc.execute(ResizeLines("s2", "col", ((1, 120),)), author="ben"), id="size"),
        pytest.param(lambda doc: doc.execute(DefineName(name("Ben", "A1:A2", sheet="s2")), author="ben"), id="name"),
        pytest.param(lambda doc: doc.execute(RenameThing("s2", "Bens"), author="ben"), id="rename"),
        pytest.param(lambda doc: doc.execute(Structure(InsertRows("s2", 0, 1)), author="ben"), id="rows"),
    ],
)
def test_undoing_my_sheet_is_refused_once_a_colleague_worked_on_it(doc, work):
    doc.execute(AddSheet("s2", "Two"), author="ana")
    work(doc)
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")
    assert "s2" in doc.model.sheets


# -- names share one namespace with every thing (D552) ---------------------------------------------------------------
def test_renaming_my_sheet_back_is_refused_once_a_colleague_took_its_old_name_for_a_range(doc):
    doc.execute(RenameThing(S1, "Plan"), author="ana")
    named(doc, "Sheet1", "A1:A2")
    with pytest.raises(UndoConflict, match="There is already a named range called"):
        doc.undo("ana")


def test_bringing_my_sheet_back_is_refused_once_a_colleague_took_its_name(doc):
    doc.execute(AddSheet("s2", "Two"), author="ana")
    doc.execute(RemoveSheet("s2"), author="ana")
    doc.execute(AddSheet("s3", "Two"), author="ben")
    with pytest.raises(UndoConflict, match="There is already a sheet called"):
        doc.undo("ana")


# -- slides in a workbook (E6.31) ----------------------------------------------------------------------------------
def test_bringing_my_slide_back_at_its_place_is_refused_once_a_colleague_put_a_tab_before_it(doc):
    doc.execute(AddSlide("p1", "Slide 1", index=1), author="ana")
    doc.execute(RemoveSlide("p1"), author="ana")
    doc.execute(AddSlide("p2", "Slide 2", index=0), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")


def test_bringing_my_slide_back_goes_through_when_a_colleague_added_a_sheet_at_the_end(doc):
    doc.execute(AddSlide("p1", "Slide 1", index=1), author="ana")
    doc.execute(RemoveSlide("p1"), author="ana")
    doc.execute(AddSheet("s2", "Two"), author="ben")
    doc.undo("ana")
    assert "p1" in doc.model.slides


def test_deleting_my_slide_again_keeps_it_once_a_colleague_put_something_on_it(doc):
    """The redo takes the slide back only while it is empty (E6.31): ben's box and its slide stay."""
    doc.execute(AddSlide("p1", "Slide 1"), author="ana")
    doc.execute(RemoveSlide("p1"), author="ana")
    doc.undo("ana")
    doc.execute(text_box(), author="ben")
    doc.redo("ana")
    assert "p1" in doc.model.slides and "t1" in doc.model.objects


def test_undoing_my_deleted_slide_is_refused_once_a_colleague_took_its_name(doc):
    doc.execute(AddSlide("p1", "Slide 1"), author="ana")
    doc.execute(RemoveSlide("p1"), author="ana")
    doc.execute(AddSlide("p2", "Slide 1"), author="ben")
    with pytest.raises(UndoConflict, match="There is already a slide called"):
        doc.undo("ana")


def test_my_new_slide_stays_with_a_colleagues_box_and_my_undo_goes_through(doc):
    """Undoing "add slide" keeps a slide a colleague put something on (E6.31): nothing of theirs is lost."""
    doc.execute(AddSlide("p1", "Slide 1"), author="ana")
    doc.execute(text_box(), author="ben")
    doc.undo("ana")
    assert "p1" in doc.model.slides


def test_undoing_my_new_slide_is_refused_once_a_colleague_named_it(doc):
    doc.execute(AddSlide("p1", "Slide 1"), author="ana")
    doc.execute(RenameThing("p1", "Bens slide"), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")
    assert "p1" in doc.model.slides


# -- an undo that is a batch of steps: compared part by part (review of AR-37) -------------------------------------
def test_undo_of_a_row_delete_is_refused_where_a_formula_it_puts_back_would_land_on_a_colleagues_cell(doc):
    """A10 holds =A5. Ana deletes row 5: the formula moves to A9 and breaks. Ben types 42 there. Ana's undo puts the
    row back first, which moves ben's cell to A10, and then the formula into A10: over ben's 42."""
    put(doc, 4, 0, 7)
    doc.execute(SetCells(S1, ((9, 0, {"t": "formula", "v": "=A5"}),)), author="ana")
    doc.execute(Structure(DeleteRows(S1, 4, 1)), author="ana")
    put(doc, 8, 0, 42, author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ana")
    assert doc.model.sheet(S1).cells[(8, 0)] == {"t": "value", "v": 42}


def test_undo_of_a_row_delete_goes_through_when_a_colleague_typed_in_the_row_that_moved_up(doc):
    """Putting the row back only moves ben's cell down: nothing of his is overwritten."""
    put(doc, 4, 0, 7)
    put(doc, 5, 0, 8)
    doc.execute(Structure(DeleteRows(S1, 4, 1)), author="ana")
    put(doc, 4, 0, 99, author="ben")
    doc.undo("ana")
    assert doc.model.sheet(S1).cells[(4, 0)] == {"t": "value", "v": 7}
    assert doc.model.sheet(S1).cells[(5, 0)] == {"t": "value", "v": 99}


def test_undo_of_my_rows_goes_through_when_a_colleague_styled_a_whole_column(doc):
    """A column's looks belong to the column: taking my rows out again takes nothing of ben's with them."""
    from claudia_computes.model import MAX_ROWS

    put(doc, 0, 1, 1, author="ben")
    rows_put_in(doc, at=2, count=2)
    doc.execute(SetCellStyle.applying(doc.model, S1, "box", (0, 1, MAX_ROWS - 1, 1), "input"), author="ben")
    doc.undo("ana")
