"""The offer (E10.5, D1533): a change on a slide to a box that takes a placeholder is planned as a deviation, so the
slide follows a provisional layout of its own at once and nothing else changes; later changes on that slide go into the
same provisional layout (Q35); naming it makes it a layout of the document (New layout from this slide)."""

import pytest
from conftest import add, frame, move, reopen, resize, text_box

from claudia_core import Refusal, RemoveObject, SetObjectStyle
from claudia_creates import AddSlide, DefineLayout, SetSlideLayout
from claudia_creates.layout_plans import add_slide_command, name_layout, update_layout_instead


@pytest.fixture
def deck(doc):
    """Three slides on "Two lists" (Title, Left list), each with its boxes; the left list of s1 holds words."""
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(add(text_box("title", slide="two-lists", purpose="Title", x=100, y=40, w=1000, h=120)), author="ana")
    doc.execute(add(text_box("left", slide="two-lists", purpose="Left list", x=100, y=200, w=480, h=400)), author="ana")
    for slide in ("s1", "s2", "s3"):
        if slide != "s1":
            doc.execute(AddSlide(slide), author="ana")
        doc.execute(SetSlideLayout(slide, "two-lists"), author="ana")
        for placeholder in ("title", "left"):
            words = "Revenue up" if (slide, placeholder) == ("s1", "left") else ""
            box = text_box(f"{placeholder}-{slide}", slide=slide, text=words, bound_to_placeholder=placeholder)
            doc.execute(add(box), author="ana")
    return doc


def planned(doc, command):
    """Execute ``command`` as the object methods do: as the model plans it."""
    doc.execute(doc.model.planned(command), author="ana")


@pytest.mark.must_not_break("E10.5")
def test_moving_a_placeholder_s_box_on_a_slide_puts_only_that_slide_on_a_provisional_layout_and_undo_takes_it_back(
    deck,
):
    """The key risk of the offer: a change on one slide reaches the others, or cannot be taken back in one step."""
    before = deck.model.serialize()
    planned(deck, move("left-s2", 300, 250))
    provisional = deck.model.layout_of("s2")
    layout = deck.model.layouts[provisional]
    assert (layout.name, layout.to_name) == ("Two lists 2", True)
    assert frame(deck, "left-s2") == (300, 250, 480, 400)
    assert [deck.model.layout_of(s) for s in ("s1", "s3")] == ["two-lists", "two-lists"]
    assert frame(deck, "left-s1") == frame(deck, "left-s3") == frame(deck, "left") == (100, 200, 480, 400)
    assert reopen(deck).model.serialize() == deck.model.serialize()
    deck.undo("ana")
    assert deck.model.serialize() == before


def test_a_later_change_on_the_same_slide_goes_into_its_provisional_layout(deck):
    planned(deck, move("left-s2", 300, 250))
    provisional = deck.model.layout_of("s2")
    planned(deck, resize("title-s2", 100, 40, 900, 100))
    assert deck.model.layout_of("s2") == provisional, "no third layout"
    assert len(deck.model.layouts.ids()) == 3  # basic, two lists, two lists 2
    assert frame(deck, "title-s2") == (100, 40, 900, 100)
    assert frame(deck, "title-s1") == (100, 40, 1000, 120)


def test_restyling_and_deleting_a_box_of_a_placeholder_are_offered_too(deck):
    planned(deck, SetObjectStyle("left-s2", "plain-box"))
    assert deck.model.layouts[deck.model.layout_of("s2")].to_name
    planned(deck, deck.model.remove_command("title-s3"))
    assert deck.model.layouts[deck.model.layout_of("s3")].to_name
    assert "title-s3" not in deck.model.objects
    assert deck.model.layout_of("s1") == "two-lists" and "title-s1" in deck.model.objects


def test_a_free_box_and_an_object_of_a_layout_being_edited_are_changed_as_they_always_were(deck):
    deck.execute(add(text_box("mine", slide="s2", x=10, y=10, w=50, h=50)), author="ana")
    assert deck.model.planned(move("mine", 20, 20)) == move("mine", 20, 20)
    assert deck.model.planned(move("left", 120, 220, slide="two-lists")) == move("left", 120, 220, slide="two-lists")
    assert deck.model.planned(RemoveObject("mine")) == RemoveObject("mine")


def test_a_provisional_layout_named_from_its_slide_is_a_layout_of_the_document_with_a_purpose(deck):
    planned(deck, move("left-s2", 300, 250))
    provisional = deck.model.layout_of("s2")
    deck.execute(name_layout(deck.model, provisional, "Wide list", "One wide list"), author="ana")
    layout = deck.model.layouts[provisional]
    assert (layout.name, layout.purpose, layout.to_name) == ("Wide list", "One wide list", False)
    planned(deck, move("left-s2", 320, 260))  # a named layout is the document's: a change is offered again
    assert deck.model.layouts[deck.model.layout_of("s2")].name == "Wide list 2"


def test_a_name_another_layout_has_is_refused(deck):
    planned(deck, move("left-s2", 300, 250))
    with pytest.raises(Refusal):
        name_layout(deck.model, deck.model.layout_of("s2"), "two LISTS", "")


# -- Update layout · n slides instead ------------------------------------------------------------------------------
def test_a_provisional_layout_remembers_the_layout_it_came_from_through_snapshot_and_undo(deck):
    planned(deck, move("left-s2", 300, 250))
    provisional = deck.model.layout_of("s2")
    assert deck.model.layouts[provisional].parent == "two-lists"
    assert reopen(deck).model.layouts[provisional].parent == "two-lists"
    deck.execute(SetSlideLayout("s2", "two-lists"), author="ana")  # leaves it, and the plain command keeps it
    deck.undo("ana")
    assert deck.model.layouts[provisional].parent == "two-lists"


@pytest.mark.must_not_break("E10.5")
def test_update_layout_instead_makes_the_changes_on_the_layout_for_every_slide_and_one_undo_takes_it_back(deck):
    """The key risk of Update layout: the other slides do not get the change, the provisional layout stays, or the
    step is more than one undo."""
    planned(deck, move("left-s2", 300, 250))
    planned(deck, resize("title-s2", 100, 40, 900, 100))
    provisional = deck.model.layout_of("s2")
    before = deck.model.serialize()
    deck.execute(update_layout_instead(deck.model, "s2"), author="ana")
    assert provisional not in deck.model.layouts
    assert [deck.model.layout_of(s) for s in ("s1", "s2", "s3")] == ["two-lists"] * 3
    for slide in ("s1", "s2", "s3"):
        assert frame(deck, f"left-{slide}") == (300, 250, 480, 400)
        assert frame(deck, f"title-{slide}") == (100, 40, 900, 100)
    assert reopen(deck).model.serialize() == deck.model.serialize()
    deck.undo("ana")
    assert deck.model.serialize() == before


def test_update_layout_instead_after_deleting_a_box_frees_the_filled_ones_and_takes_the_empty_ones(deck):
    planned(deck, deck.model.remove_command("left-s2"))
    deck.execute(update_layout_instead(deck.model, "s2"), author="ana")
    assert "left" not in deck.model.objects
    assert deck.model.get("left-s1").anchor.bound_to_placeholder == "", "the words of s1 stay, free"
    assert "left-s3" not in deck.model.objects, "the empty box goes"
    assert "left-s2" not in deck.model.objects and len(deck.model.objects_on("s2")) == 1  # only its title
    assert deck.model.layout_of("s2") == "two-lists"


def test_update_layout_instead_takes_a_new_look_and_a_turn_too(deck):
    planned(deck, SetObjectStyle("left-s2", "plain-box"))
    deck.execute(update_layout_instead(deck.model, "s2"), author="ana")
    assert deck.model.get("left").body.style == "plain-box"
    assert deck.model.get("left-s3").body.style == "plain-box"


def test_only_a_slide_on_a_provisional_layout_has_a_layout_to_update_instead(deck):
    with pytest.raises(ValueError):
        update_layout_instead(deck.model, "s1")


def test_update_layout_instead_takes_a_slide_added_after_the_changed_one_along(deck):
    """A colleague adds a slide right after the changed one, so it follows the provisional layout: the update brings it
    to the layout it updates too, and the provisional layout goes."""
    planned(deck, move("left-s2", 300, 250))
    provisional = deck.model.layout_of("s2")
    deck.execute(add_slide_command(deck.model, "s4", at=2), author="ben")
    assert deck.model.layout_of("s4") == provisional
    deck.execute(update_layout_instead(deck.model, "s2"), author="ana")
    assert {deck.model.layout_of(s) for s in deck.model.order} == {"two-lists"}
    assert provisional not in deck.model.layouts
    boxes = [o for o in deck.model.objects_on("s4") if o.anchor.bound_to_placeholder == "left"]
    assert [(o.anchor.x, o.anchor.y) for o in boxes] == [(300, 250)]
