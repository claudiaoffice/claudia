"""What a chart reads follows inserted and deleted rows and columns like a formula (E6.33 slice A, D1874), in the
document, in an undo that comes after a colleague's edit, and in the log."""

from __future__ import annotations

import json

import pytest
from chart_helpers import SALES, area, categories, drawing, put, said, series
from conftest import S1, reopen
from names_helpers import define, fill

from claudia_computes import DeleteCols, DeleteRows, InsertCols, InsertRows, RemoveSheet, RestoreCharts, Structure
from claudia_computes.refs import SheetId
from claudia_computes.testing import a_chart
from claudia_core import ForgetAsset, UndoConflict, UpdateAsset

SHEET = SheetId(S1)


@pytest.fixture
def book(doc):
    fill(doc, SALES)
    put(doc, range="A1:D4")
    return doc


def edit(doc, change, author="ana"):
    doc.execute(Structure(change), author=author)


def cells(doc) -> str | None:
    range_ = doc.model.charts["c1"].subplot.source.range
    if range_ is None:
        return None
    return f"{range_.first.to_a1(include_sheet=False)}:{range_.last.to_a1(include_sheet=False)}"


def update(doc, author="ana", **flat) -> None:
    doc.execute(UpdateAsset("chart", "c1", a_chart("c1", **flat).to_data()), author=author)


def title(doc) -> str:
    return doc.model.charts["c1"].title


@pytest.mark.parametrize(
    ("change", "after"),
    [
        (InsertRows(SHEET, 0, 2), "A3:D6"),  # above
        (InsertRows(SHEET, 2), "A1:D5"),  # inside
        (InsertRows(SHEET, 4), "A1:D4"),  # right below
        (DeleteRows(SHEET, 2), "A1:D3"),
        (DeleteRows(SHEET, 0, 2), "A1:D2"),
        (InsertCols(SHEET, 0), "B1:E4"),
        (DeleteCols(SHEET, 3, 5), "A1:C4"),
        (InsertRows(SheetId("s2"), 0), "A1:D4"),  # another sheet
    ],
)
def test_the_cells_of_a_chart_follow_like_a_formula(book, change, after):
    from claudia_computes import AddSheet

    book.execute(AddSheet(SheetId("s2"), "Sheet2"), author="ana")
    fill(book, {"Z90": "=SUM(A1:D4)"})
    edit(book, change)
    assert cells(book) == after
    assert reopen(book).model.serialize() == book.model.serialize()
    book.undo("ana")
    assert cells(book) == "A1:D4"


def test_a_row_inside_is_a_new_category(book):
    edit(book, InsertRows(SHEET, 3))
    fill(book, {"A4": "South", "C4": 90, "D4": 50})
    assert categories(book) == ["East", "West", "South", "North"]


def test_deleting_all_its_cells_leaves_an_empty_chart_that_says_so_and_undo_restores_it_exactly(book):
    before = book.model.charts["c1"]
    edit(book, DeleteRows(SHEET, 0, 4))
    assert book.model.charts["c1"].subplot.source.gone
    assert said(book) == ["The cells of this chart were deleted"] and drawing(book).figure["data"] == []
    assert reopen(book).model.serialize() == book.model.serialize()
    book.undo("ana")
    assert book.model.charts["c1"] == before
    book.redo("ana")
    book.undo("ana")
    assert book.model.charts["c1"] == before


def test_emptied_cells_are_not_deleted(book):
    fill(book, dict.fromkeys(SALES, ""))
    assert "The cells of this chart were deleted" not in said(book)


def test_a_chart_whose_cells_are_gone_no_longer_holds_its_sheet(book):
    from claudia_computes import AddSheet

    book.execute(AddSheet(SheetId("s2"), "Sheet2"), author="ana")
    with pytest.raises(ValueError, match="still has the data"):
        book.execute(RemoveSheet(SHEET), author="ana")
    edit(book, DeleteRows(SHEET, 0, 4))
    book.execute(RemoveSheet(SHEET), author="ana")


def test_a_chart_at_the_edge_of_the_sheet_is_cut_and_comes_back(doc):
    from claudia_computes.limits import MAX_ROWS

    put(doc, range=f"A1:B{MAX_ROWS}")
    edit(doc, InsertRows(SHEET, 0, 3))
    assert cells(doc) == f"A4:B{MAX_ROWS}"
    doc.undo("ana")
    assert cells(doc) == f"A1:B{MAX_ROWS}"


# ------------------------------------------------------------------------------------------------- with a colleague
def test_undoing_a_change_after_a_colleagues_insert_gives_the_old_cells_where_they_are_now(book):
    update(book, range=area("A1:D3"))
    edit(book, InsertRows(SHEET, 0), author="ben")
    assert cells(book) == "A2:D4"
    book.undo("ana")
    assert cells(book) == "A2:D5"


def test_so_does_a_chosen_column(book):
    update(book, range=area("A1:D4"), channels={"value": (3,)})
    update(book, range=area("A1:D4"), channels={"value": (2,)})
    edit(book, InsertCols(SHEET, 1), author="ben")
    book.undo("ana")
    assert list(series(book)) == ["Costs"]


def test_undoing_a_deletion_of_a_chart_gives_its_cells_where_they_are_now(book):
    book.execute(ForgetAsset("chart", "c1"), author="ana")
    edit(book, InsertRows(SHEET, 0), author="ben")
    book.undo("ana")
    assert cells(book) == "A2:D5"


def test_undoing_my_deletion_keeps_what_a_colleague_said_of_the_chart(book):
    edit(book, DeleteRows(SHEET, 2))
    update(book, "ben", range=area("A1:D3"), title="Ours")
    book.undo("ana")
    assert (cells(book), title(book)) == ("A1:D4", "Ours") and categories(book) == ["East", "West", "North"]


def test_and_takes_the_last_row_back_in(book):
    """The row lies at the edge, where an insert alone would not make the range longer."""
    edit(book, DeleteRows(SHEET, 3))
    update(book, "ben", range=area("A1:D3"), title="Ours")
    book.undo("ana")
    assert (cells(book), title(book)) == ("A1:D4", "Ours")


def test_a_chart_a_colleague_gave_other_cells_keeps_those(book):
    edit(book, DeleteRows(SHEET, 3))
    update(book, "ben", range=area("A1:B3"))
    book.undo("ana")
    assert cells(book) == "A1:B3"


def test_undoing_a_deletion_after_a_colleagues_insert_elsewhere_in_the_sheet(book):
    edit(book, DeleteRows(SHEET, 3))
    edit(book, InsertRows(SHEET, 0), author="ben")
    book.undo("ana")
    assert cells(book) == "A2:D5"


def test_undoing_a_deletion_passes_over_a_chart_that_a_colleague_deleted(book):
    edit(book, DeleteRows(SHEET, 3))
    book.execute(ForgetAsset("chart", "c1"), author="ben")
    book.undo("ana")
    assert "c1" not in book.model.charts and book.model.get(SHEET, 3, 0) is not None


def test_an_undo_that_would_point_to_another_row_of_a_table_is_refused(doc):
    fill(doc, SALES)
    define(doc, "Sales", "A1:D4", header=True)
    put(doc, series_in="rows", channels={"value": (2,)})
    update(doc, source="Sales", series_in="rows", channels={"value": (2,)}, title="T")
    edit(doc, InsertRows(SHEET, 1), author="ben")
    with pytest.raises(UndoConflict):
        doc.undo("ana")
    assert "West" in series(doc)


def test_columns_a_colleague_inserted_do_not_stand_in_the_way_of_it(doc):
    fill(doc, SALES)
    define(doc, "Sales", "A1:D4", header=True)
    put(doc, series_in="rows", channels={"value": (2,)})
    update(doc, source="Sales", series_in="rows", channels={"value": (2,)}, title="T")
    edit(doc, InsertCols(SHEET, 1), author="ben")
    doc.undo("ana")
    assert title(doc) == "" and "West" in series(doc)


def test_a_row_of_a_table_comes_back_with_the_one_that_moved(doc):
    fill(doc, SALES)
    define(doc, "Sales", "A1:D4", header=True)
    put(doc, series_in="rows", channels={"value": (1, 3)})
    edit(doc, DeleteRows(SHEET, 1))
    assert list(series(doc)) == ["North"]
    doc.undo("ana")
    assert list(series(doc)) == ["East", "North"]


def test_what_puts_charts_back_holds_nobodys_words(book):
    """A redacted title must not be in a step that only says which cells a chart read."""
    update(book, range=area("A1:D4"), title="Secret", x_title="Secret")
    edit(book, DeleteRows(SHEET, 2))
    (undo,) = [command for command in book.undo("ana").entry.command.leaves() if isinstance(command, RestoreCharts)]
    assert "Secret" not in json.dumps(undo.to_data()) and undo.redacted() == undo
