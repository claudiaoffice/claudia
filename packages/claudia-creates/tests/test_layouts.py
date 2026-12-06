"""A presentation has layouts, and every slide follows one of them (E10.4, D1530)."""

import pytest
from conftest import add, frame, move, reopen, resize, text_box

from claudia_core import Batch, InsertText, RemoveObject, SetObjectStyle
from claudia_creates import AddSlide, DefineLayout, HideLayout, RemoveLayout, RemoveSlide, SetSlideLayout, SlideModel
from claudia_creates.layout_plans import set_layout_command


def test_a_new_presentation_has_one_slide_on_the_basic_layout():
    model = SlideModel.empty()
    assert model.order == ["s1"]
    assert model.layout_of("s1") == "basic"
    basic = model.layouts["basic"]
    assert (basic.name, basic.origin, basic.hidden) == ("Basic", "builtin", False)
    assert model.objects_on("basic") == []  # no placeholder, nothing else


def test_layouts_and_the_layout_of_every_slide_survive_a_snapshot():
    state = SlideModel.empty().serialize()
    assert state["layouts"] == [{"id": "basic", "name": "Basic", "origin": "builtin"}]
    assert state["slide_layouts"] == {"s1": "basic"}
    restored = SlideModel.restore(state)
    assert restored.layout_of("s1") == "basic"
    assert restored.serialize() == state


def test_a_presentation_saved_before_layouts_opens_with_every_slide_on_the_basic_layout():
    state = SlideModel.empty().serialize()
    del state["layouts"], state["slide_layouts"]
    state["slides"].append({"id": "s2"})
    restored = SlideModel.restore(state)
    assert [restored.layout_of(slide) for slide in restored.order] == ["basic", "basic"]


# -- defining layouts and putting a slide on one ----------------------------------------------------------------
def test_a_slide_can_follow_a_layout_that_was_defined_and_the_steps_can_be_undone(doc):
    seen = []
    doc.bus.subscribe(lambda event: seen.append(event.to_data()) if hasattr(event, "to_data") else None)
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(SetSlideLayout("s1", "two-lists"), author="ana")
    assert doc.model.layout_of("s1") == "two-lists"
    assert doc.model.layouts["two-lists"].name == "Two lists"
    assert {"type": "layouts"} in seen and {"type": "slide_layout", "slide": "s1", "layout": "two-lists"} in seen
    assert reopen(doc).model.layout_of("s1") == "two-lists", "a replay of the log gives the same document"
    doc.undo("ana")
    assert doc.model.layout_of("s1") == "basic"
    doc.undo("ana")
    assert "two-lists" not in doc.model.layouts
    doc.redo("ana")
    doc.redo("ana")
    assert doc.model.layout_of("s1") == "two-lists"


def test_a_slide_follows_an_unknown_layout_never(doc):
    with pytest.raises(ValueError, match="unknown layout"):
        doc.execute(SetSlideLayout("s1", "nope"), author="ana")
    with pytest.raises(ValueError, match="unknown slide"):
        doc.execute(SetSlideLayout("nope", "basic"), author="ana")


def test_a_layout_that_a_slide_follows_cannot_be_removed_and_the_basic_layout_stays(doc):
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(SetSlideLayout("s1", "two-lists"), author="ana")
    with pytest.raises(ValueError, match="still follows"):
        doc.execute(RemoveLayout("two-lists"), author="ana")
    with pytest.raises(ValueError, match="basic layout stays"):
        doc.execute(RemoveLayout("basic"), author="ana")


def test_a_layout_cannot_have_the_id_of_a_slide(doc):
    with pytest.raises(ValueError, match="is a slide"):
        doc.execute(DefineLayout("s1", "Mine"), author="ana")


def test_a_new_slide_follows_the_layout_of_the_slide_before_it(doc):
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(SetSlideLayout("s1", "two-lists"), author="ana")
    doc.execute(AddSlide("s2"), author="ana")
    doc.execute(AddSlide("s0", 0), author="ana")
    assert [doc.model.layout_of(slide) for slide in doc.model.order] == ["basic", "two-lists", "two-lists"]


def test_a_removed_slide_comes_back_on_its_layout(doc):
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(AddSlide("s2"), author="ana")
    doc.execute(SetSlideLayout("s2", "two-lists"), author="ana")
    doc.execute(RemoveSlide("s2"), author="ana")
    doc.undo("ana")
    assert doc.model.layout_of("s2") == "two-lists"
    assert reopen(doc).model.layout_of("s2") == "two-lists"


def test_a_layout_holds_a_placeholder_with_its_purpose_and_it_survives_snapshot_and_replay(doc):
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(add(text_box("title", slide="two-lists", purpose="Title")), author="ana")
    placeholder = doc.model.get("title")
    assert (placeholder.holder, placeholder.anchor.purpose, placeholder.anchor.bound_to_placeholder) == (
        "two-lists",
        "Title",
        "",
    )
    assert [obj.id for obj in doc.model.objects_on("two-lists")] == ["title"]
    assert doc.model.objects_on("s1") == []
    state = doc.model.serialize()
    assert SlideModel.restore(state).get("title").anchor.purpose == "Title"
    assert SlideModel.restore(state).serialize() == state
    assert reopen(doc).model.get("title").anchor.purpose == "Title"
    doc.undo("ana")
    assert "title" not in doc.model.objects


def test_a_slide_object_can_be_bound_to_a_placeholder_of_the_layout_its_slide_follows(doc):
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(add(text_box("title", slide="two-lists", purpose="Title")), author="ana")
    doc.execute(SetSlideLayout("s1", "two-lists"), author="ana")
    doc.execute(add(text_box("heading", bound_to_placeholder="title")), author="ana")
    assert doc.model.get("heading").anchor.bound_to_placeholder == "title"
    assert doc.model.get("heading").anchor.to_data()["bound_to_placeholder"] == "title"
    assert "purpose" not in doc.model.get("heading").anchor.to_data(), "only what is set is written"


def two_lists_with_a_heading(doc):
    """A layout with a title placeholder, slide s1 on it with a heading bound to it, and s2 on it with another."""
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(add(text_box("title", slide="two-lists", purpose="Title", x=100, y=50, w=800, h=100)), author="ana")
    doc.execute(AddSlide("s2"), author="ana")
    doc.execute(SetSlideLayout("s1", "two-lists"), author="ana")
    doc.execute(SetSlideLayout("s2", "two-lists"), author="ana")
    doc.execute(add(text_box("h1", slide="s1", x=100, y=50, w=800, h=100, bound_to_placeholder="title")), author="ana")
    doc.execute(add(text_box("h2", slide="s2", x=100, y=50, w=800, h=100, bound_to_placeholder="title")), author="ana")


def test_objects_bound_to_a_placeholder_follow_it_when_it_moves_or_is_resized(doc):
    seen = []
    doc.bus.subscribe(lambda event: seen.append(event.to_data()) if hasattr(event, "to_data") else None)
    two_lists_with_a_heading(doc)
    seen.clear()
    doc.execute(move("title", 200, 80, slide="two-lists"), author="ana")
    assert frame(doc, "h1") == (200, 80, 800, 100) and frame(doc, "h2") == (200, 80, 800, 100)
    assert {e["holder"] for e in seen if e["type"] == "objects"} >= {"two-lists", "s1", "s2"}
    doc.execute(resize("title", 200, 80, 600, 90, slide="two-lists"), author="ana")
    assert frame(doc, "h1") == (200, 80, 600, 90)
    assert reopen(doc).model.get("h2").body.w == 600, "a replay settles to the same document"
    doc.undo("ana")
    doc.undo("ana")
    assert frame(doc, "h1") == (100, 50, 800, 100) and frame(doc, "h2") == (100, 50, 800, 100)
    doc.redo("ana")
    assert frame(doc, "h1") == (200, 80, 800, 100)


def test_an_object_is_free_where_it_stands_while_its_placeholder_is_gone_and_is_bound_again_when_it_is_back(doc):
    two_lists_with_a_heading(doc)
    doc.execute(SetSlideLayout("s2", "basic"), author="ana")
    assert doc.model.placeholder_of(doc.model.get("h2")) is None
    assert frame(doc, "h2") == (100, 50, 800, 100)
    doc.execute(RemoveObject("title"), author="ana")
    assert doc.model.placeholder_of(doc.model.get("h1")) is None
    assert frame(doc, "h1") == (100, 50, 800, 100)
    doc.undo("ana")  # the placeholder is back, and what was bound to it is bound again: undo is exact
    assert doc.model.placeholder_of(doc.model.get("h1")).id == "title"
    assert reopen(doc).model.serialize() == doc.model.serialize()


def test_changing_the_layout_of_a_slide_moves_its_objects_to_the_placeholder_with_the_same_purpose(doc):
    two_lists_with_a_heading(doc)
    doc.execute(InsertText("h1", 0, "Results"), author="ana")  # an empty one would go where there is no title
    doc.execute(DefineLayout("title-only", "Title only"), author="ana")
    doc.execute(add(text_box("t", slide="title-only", purpose="Title", x=300, y=200, w=500, h=60)), author="ana")
    doc.execute(add(text_box("free", slide="s1", x=10, y=10, w=50, h=50)), author="ana")
    doc.execute(set_layout_command(doc.model, "s1", "title-only"), author="ana")
    assert doc.model.layout_of("s1") == "title-only"
    assert doc.model.get("h1").anchor.bound_to_placeholder == "t"
    assert frame(doc, "h1") == (300, 200, 500, 60)
    assert frame(doc, "free") == (10, 10, 50, 50), "a free object stays where it is"
    doc.execute(set_layout_command(doc.model, "s1", "basic"), author="ana")
    assert doc.model.get("h1").anchor.bound_to_placeholder == ""
    assert frame(doc, "h1") == (300, 200, 500, 60), "no placeholder with that purpose: a free box where it stands"
    doc.undo("ana")
    doc.undo("ana")
    assert doc.model.get("h1").anchor.bound_to_placeholder == "title"
    assert frame(doc, "h1") == (100, 50, 800, 100)
    assert reopen(doc).model.serialize() == doc.model.serialize()


def test_moving_or_resizing_an_object_keeps_what_its_anchor_says_besides_the_place(doc):
    two_lists_with_a_heading(doc)
    doc.execute(move("title", 200, 80, slide="two-lists"), author="ana")
    doc.execute(resize("title", 200, 80, 600, 90, slide="two-lists"), author="ana")
    assert doc.model.get("title").anchor.purpose == "Title"
    assert doc.model.get("h1").anchor.bound_to_placeholder == "title"
    doc.undo("ana")
    doc.undo("ana")
    assert doc.model.get("title").anchor.purpose == "Title"


def test_a_bound_object_takes_its_look_and_turn_from_its_placeholder_too(doc):
    two_lists_with_a_heading(doc)
    doc.execute(SetObjectStyle("title", "plain-box"), author="ana")
    doc.execute(doc.model.turn_command("title", 90), author="ana")
    assert doc.model.get("h1").body.style == "plain-box" and doc.model.get("h1").body.rotation == 90
    doc.undo("ana")
    doc.undo("ana")
    assert doc.model.get("h1").body.style == "body-text" and doc.model.get("h1").body.rotation == 0


@pytest.mark.parametrize(
    "change",
    [
        move("h1", 5, 5),
        resize("h1", 100, 50, 700, 100),
        SetObjectStyle("h1", "plain-box"),
    ],
)
def test_the_place_size_and_look_of_a_bound_object_change_on_its_layout_only(doc, change):
    two_lists_with_a_heading(doc)
    with pytest.raises(ValueError, match="layout"):
        doc.execute(change, author="ana")


def test_a_free_object_moves_as_it_always_did(doc):
    two_lists_with_a_heading(doc)
    doc.execute(add(text_box("free", slide="s1", x=10, y=10, w=50, h=50)), author="ana")
    doc.execute(move("free", 5, 5), author="ana")
    assert frame(doc, "free") == (5, 5, 50, 50)


def test_an_object_added_with_a_binding_gets_the_place_of_its_placeholder(doc):
    two_lists_with_a_heading(doc)
    doc.execute(add(text_box("odd", slide="s1", x=1, y=1, w=50, h=50, bound_to_placeholder="title")), author="ana")
    assert frame(doc, "odd") == (100, 50, 800, 100)


def test_words_can_be_typed_into_a_bound_object_in_the_same_step_that_moves_its_placeholder(doc):
    two_lists_with_a_heading(doc)
    step = Batch((move("title", 300, 70, slide="two-lists"), InsertText("h1", 0, "Hello")))
    doc.execute(step, author="ana")
    assert frame(doc, "h1") == (300, 70, 800, 100) and doc.model.get("h1").body.paragraph.text == "Hello"


def test_a_purpose_is_on_a_layout_only_and_a_layout_has_each_purpose_once(doc):
    two_lists_with_a_heading(doc)
    with pytest.raises(ValueError, match="purpose"):
        doc.execute(add(text_box("again", slide="two-lists", purpose="Title")), author="ana")
    with pytest.raises(ValueError, match="purpose"):
        doc.execute(add(text_box("odd", slide="s1", purpose="Body")), author="ana")
    doc.execute(add(text_box("body", slide="two-lists", purpose="Body", x=100, y=200)), author="ana")


def test_the_layouts_to_choose_from_leave_out_hidden_ones(doc):
    doc.execute(DefineLayout("agenda", "Agenda"), author="ana")
    doc.execute(DefineLayout("quiet", "Quiet"), author="ana")
    doc.execute(HideLayout("quiet", True), author="ana")
    assert [layout.id for layout in doc.model.layouts_to_choose()] == ["basic", "agenda"]


def test_an_empty_box_in_a_placeholder_is_not_drawn_but_a_filled_one_is(doc):
    two_lists_with_a_heading(doc)
    doc.execute(InsertText("h2", 0, "Hello"), author="ana")
    assert [obj.id for obj in doc.model.objects_drawn_on("s1")] == []
    assert [obj.id for obj in doc.model.objects_drawn_on("s2")] == ["h2"]


def test_what_a_layout_shows_beneath_its_slides_is_what_is_on_it_that_is_not_a_placeholder(doc):
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(add(text_box("title", slide="two-lists", purpose="Title")), author="ana")
    doc.execute(add(text_box("logo", slide="two-lists", x=900, y=10, w=60, h=40)), author="ana")
    doc.execute(SetSlideLayout("s1", "two-lists"), author="ana")
    assert [obj.id for obj in doc.model.layout_objects_of("s1")] == ["logo"]
    assert doc.model.layout_objects_of("s1") != doc.model.objects_on("s1"), "they are not the slide's own"


# -- binding a free object is undone exactly (CODE-161) -----------------------------------------------------
def test_undoing_the_binding_of_a_free_object_gives_its_place_back(doc):
    two_lists_with_a_heading(doc)  # slide s1 on "two-lists", heading h1 bound to "title"
    doc.execute(add(text_box("mine", slide="s1", x=10, y=20, w=300, h=40)), author="ana")
    doc.execute(SetSlideLayout("s1", "two-lists", (("mine", "title"),)), author="ana")
    assert frame(doc, "mine") == (100, 50, 800, 100), "bound: it takes the place of the placeholder"
    doc.undo("ana")
    assert doc.model.get("mine").anchor.bound_to_placeholder == ""
    assert frame(doc, "mine") == (10, 20, 300, 40)
    doc.redo("ana")
    assert frame(doc, "mine") == (100, 50, 800, 100)
    assert reopen(doc).model.serialize() == doc.model.serialize()
    doc.undo("ana")
    assert reopen(doc).model.serialize() == doc.model.serialize()


def test_undoing_a_move_to_another_placeholder_gives_the_old_place_back_to_an_object_that_was_not_following(doc):
    two_lists_with_a_heading(doc)
    doc.execute(DefineLayout("other", "Other"), author="ana")
    doc.execute(add(text_box("o", slide="other", purpose="Title", x=5, y=6, w=70, h=80)), author="ana")
    doc.execute(SetSlideLayout("s1", "other"), author="ana")  # h1 keeps its place: its binding is of another layout
    assert frame(doc, "h1") == (100, 50, 800, 100)
    doc.execute(SetSlideLayout("s1", "other", (("h1", "o"),)), author="ana")
    assert frame(doc, "h1") == (5, 6, 70, 80)
    doc.undo("ana")
    assert doc.model.get("h1").anchor.bound_to_placeholder == "title"
    assert frame(doc, "h1") == (100, 50, 800, 100)
