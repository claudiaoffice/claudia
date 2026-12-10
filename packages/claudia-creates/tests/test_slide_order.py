"""Moving a slide to another place in the presentation (E10.1, D2221): one step, its exact inverse, and what follows the
order follows it."""

import pytest
from conftest import SLIDE, add, reopen, text_box

from claudia_core import CreateList, Document, ListDef, MemoryStore, SetStyleNumbering, UndoConflict, encode
from claudia_creates import AddSlide, MoveSlide, RemoveSlide, SlideModel
from claudia_creates.events import SlidesChanged


@pytest.fixture
def deck():
    d = Document(SlideModel.empty(), store=MemoryStore())
    for slide in ("s2", "s3", "s4"):
        d.execute(AddSlide(slide), author="ann")
    return d


@pytest.mark.must_not_break("E10.1")
def test_a_moved_slide_stays_at_its_new_place_and_undo_puts_it_back(deck):
    """The key risk of moving a slide: the new order is not kept, or undo does not bring the old one back."""
    deck.execute(MoveSlide("s2", 2), author="ann")
    assert deck.model.order == [SLIDE, "s3", "s2", "s4"]
    assert reopen(deck).model.order == [SLIDE, "s3", "s2", "s4"], "a replay ends in the same order"
    deck.undo("ann")
    assert deck.model.order == [SLIDE, "s2", "s3", "s4"]
    deck.redo("ann")
    assert deck.model.order == [SLIDE, "s3", "s2", "s4"]


@pytest.mark.parametrize(
    ("slide", "at", "order"), [("s4", 0, ["s4", SLIDE, "s2", "s3"]), (SLIDE, 3, ["s2", "s3", "s4", SLIDE])]
)
def test_a_slide_goes_to_the_start_or_the_end(deck, slide, at, order):
    deck.execute(MoveSlide(slide, at), author="ann")
    assert deck.model.order == order


def test_a_move_tells_the_views_that_the_slides_changed(deck):
    seen = []
    deck.subscribe(seen.append)
    deck.execute(MoveSlide("s3", 0), author="ann")
    assert any(isinstance(event, SlidesChanged) for event in seen)


@pytest.mark.parametrize(
    ("slide", "at", "message"),
    [("nope", 0, "unknown slide"), ("s2", 4, "no place 4"), ("s2", -1, "no place -1"), ("s2", 1, "already")],
)
def test_a_move_that_cannot_be_or_changes_nothing_is_refused(deck, slide, at, message):
    with pytest.raises(ValueError, match=message):
        deck.execute(MoveSlide(slide, at), author="ann")
    assert deck.model.order == [SLIDE, "s2", "s3", "s4"]


def test_undo_of_a_move_is_refused_when_a_colleague_moved_the_same_slide_after_me(deck):
    deck.execute(MoveSlide("s2", 3), author="ann")
    deck.execute(MoveSlide("s2", 0), author="ben")
    with pytest.raises(UndoConflict):
        deck.undo("ann")
    assert deck.model.order == ["s2", SLIDE, "s3", "s4"]


def test_undo_of_a_move_is_refused_when_a_colleague_took_the_slide_away(deck):
    deck.execute(MoveSlide("s2", 3), author="ann")
    deck.execute(RemoveSlide("s2"), author="ben")
    with pytest.raises(UndoConflict):
        deck.undo("ann")


def test_undo_of_a_move_still_works_when_a_colleague_moved_another_slide(deck):
    deck.execute(MoveSlide("s2", 3), author="ann")
    deck.execute(MoveSlide("s4", 0), author="ben")
    deck.undo("ann")
    assert deck.model.order.index("s2") == 1


def test_numbered_slide_titles_follow_a_move():
    deck = Document(SlideModel.empty(), store=MemoryStore())
    deck.execute(AddSlide("s2"), author="ann")
    deck.execute(add(text_box("t1", style="slide-title", text="Why")), author="ann")
    deck.execute(add(text_box("t2", slide="s2", style="slide-title", text="Results")), author="ann")
    deck.execute(CreateList(ListDef("outline", "chapters")), author="ann")
    deck.execute(SetStyleNumbering("slide-title", "outline"), author="ann")
    deck.execute(MoveSlide("s2", 0), author="ann")
    assert {key: label.marker for key, label in deck.model.labels().items()} == {"t2": "1", "t1": "2"}


def test_a_move_travels_as_data():
    command = MoveSlide("s2", 3)
    assert SlideModel.registry.decode(encode(command)) == command
