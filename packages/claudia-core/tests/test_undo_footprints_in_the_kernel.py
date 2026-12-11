"""An undo never overwrites a colleague's work in an object's words (#958, D46, D2261): the kernel's own commands, on
the test page model, without an app."""

import pytest
from test_asset_store import PageModel, PagePoint

from claudia_core import (
    AddObject,
    DeleteText,
    Document,
    InsertText,
    MoveObject,
    ObjectBody,
    SetText,
    UndoConflict,
    paragraph_for,
)


@pytest.fixture
def page() -> Document:
    """A page with a text box ``t1`` that Ana put there, holding "Hello"."""
    doc = Document(PageModel())
    body = ObjectBody("t1", "text", 200, 80, "plain", paragraph=paragraph_for("t1", "plain", "Hello"))
    doc.execute(AddObject(body, PagePoint(1, 1).to_data()), author="ana")
    return doc


def words(doc: Document) -> str:
    return doc.model.get_object("t1").body.paragraph.text


def test_undo_of_my_new_words_is_refused_once_a_colleague_typed_after_them(page):
    page.execute(SetText("t1", "Hi there"), author="ana")
    page.execute(InsertText("t1", 8, " Bob"), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        page.undo("ana")
    assert words(page) == "Hi there Bob"


def test_undo_of_my_new_words_is_refused_once_a_colleague_deleted_some_of_them(page):
    page.execute(SetText("t1", "Hi there"), author="ana")
    page.execute(DeleteText("t1", 2, 6), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        page.undo("ana")
    assert words(page) == "Hi"


def test_taking_back_my_new_box_is_refused_once_a_colleague_typed_into_it(page):
    page.execute(InsertText("t1", 5, ", Ben"), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        page.undo("ana")
    assert words(page) == "Hello, Ben"


def test_undo_of_my_new_words_goes_through_when_a_colleague_only_moved_the_box(page):
    page.execute(SetText("t1", "Hi there"), author="ana")
    page.execute(MoveObject("t1", PagePoint(9, 9).to_data()), author="ben")
    page.undo("ana")
    assert words(page) == "Hello"
    assert page.model.get_object("t1").anchor == PagePoint(9, 9)
