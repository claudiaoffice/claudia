"""Choosing a layout for a slide (E10.5): the slide gets an empty box for every placeholder of the new layout it has
nothing for, its boxes follow the placeholder with the same purpose, a filled box without one stays as a free box where
it stands and an empty one goes (the owner's answer of 2026-12-05). One step, one undo."""

import pytest
from conftest import add, frame, reopen, text_box

from claudia_creates import AddSlide, DefineLayout, HideLayout, MoveLayout, SetSlideLayout
from claudia_creates.layout_plans import add_slide_command, delete_layout, set_layout_command
from claudia_creates.model import is_empty
from claudia_creates.template import TemplateInfo, check_template, start_from_template, template_state


@pytest.fixture
def deck(doc):
    """Two layouts: "Two lists" (Title, Left list, Right list) and "Title and one list" (Title, List). Slide s1 is on
    Basic with a free text box."""
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    for placeholder in (
        text_box("tl-title", slide="two-lists", purpose="Title", x=100, y=40, w=1000, h=120),
        text_box("tl-left", slide="two-lists", purpose="Left list", x=100, y=200, w=480, h=400),
        text_box("tl-right", slide="two-lists", purpose="Right list", x=620, y=200, w=480, h=400),
    ):
        doc.execute(add(placeholder), author="ana")
    doc.execute(DefineLayout("one-list", "Title and one list"), author="ana")
    for placeholder in (
        text_box("ol-title", slide="one-list", purpose="Title", x=60, y=30, w=1100, h=100),
        text_box("ol-list", slide="one-list", purpose="List", x=60, y=160, w=1100, h=480),
    ):
        doc.execute(add(placeholder), author="ana")
    doc.execute(add(text_box("free", slide="s1", x=10, y=600, w=200, h=50, text="mine")), author="ana")
    return doc


def bound(doc, slide: str) -> dict[str, str]:
    """The placeholder each object of ``slide`` is bound to, by the object's id (free objects left out)."""
    return {
        obj.id: obj.anchor.bound_to_placeholder
        for obj in doc.model.objects_on(slide)
        if obj.anchor.bound_to_placeholder
    }


@pytest.mark.must_not_break("E10.5")
def test_choosing_a_layout_gives_the_slide_an_empty_box_in_every_placeholder_and_one_undo_takes_it_back(deck):
    """The key risk of the layout chip: a slide put on a layout has nothing to fill in, or the step is more than one
    undo."""
    before = deck.model.serialize()
    deck.execute(set_layout_command(deck.model, "s1", "two-lists"), author="ana")
    assert deck.model.layout_of("s1") == "two-lists"
    assert sorted(bound(deck, "s1").values()) == ["tl-left", "tl-right", "tl-title"]
    for box, placeholder in bound(deck, "s1").items():
        assert is_empty(deck.model.get(box))
        assert frame(deck, box) == frame(deck, placeholder)
    assert frame(deck, "free") == (10, 600, 200, 50), "the free text box is still where it was"
    assert bound(reopen(deck), "s1") == bound(deck, "s1"), "a replay of the log gives the same boxes"
    deck.undo("ana")
    assert deck.model.serialize() == before


def test_a_box_follows_the_placeholder_with_the_same_purpose_and_gets_no_twin(deck):
    deck.execute(set_layout_command(deck.model, "s1", "two-lists"), author="ana")
    title = next(box for box, placeholder in bound(deck, "s1").items() if placeholder == "tl-title")
    deck.execute(set_layout_command(deck.model, "s1", "one-list"), author="ana")
    assert bound(deck, "s1")[title] == "ol-title"
    assert sorted(bound(deck, "s1").values()) == ["ol-list", "ol-title"], "one box per placeholder"
    assert frame(deck, title) == (60, 30, 1100, 100)


def test_a_filled_box_without_a_placeholder_of_its_purpose_stays_free_and_an_empty_one_goes(deck):
    deck.execute(set_layout_command(deck.model, "s1", "two-lists"), author="ana")
    boxes = {placeholder: box for box, placeholder in bound(deck, "s1").items()}
    deck.execute(
        add(text_box("left-words", slide="s1", text="Revenue up", bound_to_placeholder="tl-left")), author="ana"
    )
    deck.execute(set_layout_command(deck.model, "s1", "one-list"), author="ana")  # no "Left list", no "Right list"
    assert "tl-right" not in {deck.model.get(b).anchor.bound_to_placeholder for b in deck.model.stack_of("s1")}
    assert boxes["tl-right"] not in deck.model.objects, "the empty right list goes"
    assert deck.model.get("left-words").anchor.bound_to_placeholder == ""
    assert frame(deck, "left-words") == (100, 200, 480, 400), "the filled left list stays where it stood, free"
    deck.undo("ana")
    assert deck.model.get(boxes["tl-right"]).anchor.bound_to_placeholder == "tl-right"
    assert deck.model.get("left-words").anchor.bound_to_placeholder == "tl-left"
    assert reopen(deck).model.serialize() == deck.model.serialize()


def test_choosing_the_layout_the_slide_follows_changes_nothing_it_holds(deck):
    deck.execute(set_layout_command(deck.model, "s1", "two-lists"), author="ana")
    held = bound(deck, "s1")
    deck.execute(set_layout_command(deck.model, "s1", "two-lists"), author="ana")
    assert bound(deck, "s1") == held


def test_the_slides_of_a_deleted_layout_get_the_boxes_of_the_layout_they_move_to(deck):
    deck.execute(set_layout_command(deck.model, "s1", "two-lists"), author="ana")
    deck.execute(AddSlide("s2"), author="ana")
    deck.execute(SetSlideLayout("s2", "two-lists"), author="ana")
    deck.execute(delete_layout(deck.model, "two-lists", "one-list"), author="ana")
    for slide in ("s1", "s2"):
        assert sorted(bound(deck, slide).values()) == ["ol-list", "ol-title"]


def test_a_new_slide_follows_the_layout_of_the_slide_before_it_with_its_boxes_and_one_undo_takes_it_away(deck):
    deck.execute(set_layout_command(deck.model, "s1", "two-lists"), author="ana")
    before = deck.model.serialize()
    deck.execute(add_slide_command(deck.model, "s2"), author="ana")
    assert deck.model.layout_of("s2") == "two-lists"
    assert sorted(bound(deck, "s2").values()) == ["tl-left", "tl-right", "tl-title"]
    assert all(is_empty(deck.model.get(box)) for box in bound(deck, "s2"))
    deck.undo("ana")
    assert deck.model.serialize() == before


def test_a_new_slide_on_a_layout_asked_for_gets_that_layout_s_boxes(deck):
    deck.execute(add_slide_command(deck.model, "s2", at=0, layout="one-list"), author="ana")
    assert deck.model.order[0] == "s2" and deck.model.layout_of("s2") == "one-list"
    assert sorted(bound(deck, "s2").values()) == ["ol-list", "ol-title"]


def test_the_first_slide_of_a_presentation_started_from_a_template_has_the_boxes_of_its_layout(deck):
    deck.execute(HideLayout("basic", True), author="ana")
    deck.execute(MoveLayout("two-lists", 0), author="ana")
    template = check_template(template_state(deck.model, TemplateInfo("Board", "Board meetings", "en")))
    started = start_from_template(template)
    assert started.layout_of("s1") == "two-lists"
    boxes = {obj.anchor.bound_to_placeholder: obj for obj in started.objects_on("s1")}
    assert sorted(boxes) == ["tl-left", "tl-right", "tl-title"]
    assert all(is_empty(obj) for obj in boxes.values())
    left = boxes["tl-left"]
    assert (left.anchor.x, left.anchor.y, left.body.w, left.body.h) == (100, 200, 480, 400)
