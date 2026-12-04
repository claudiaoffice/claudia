"""Editing a layout (E10.27): placeholders made, unmade, added and taken away, and what the slides that follow the
layout get from it (D1542-D1544); a built-in layout is not changed; a layout says what it is for; New layout… copies."""

from dataclasses import replace

import pytest
from conftest import add, image_asset, image_object, move, put, put_image, reopen, shape_object, text_box

from claudia_core import DefineAsset, InsertText, Refusal
from claudia_creates import AddSlide, DefineLayout, DescribeLayout, SetPlaceholder, SetSlideLayout, SlideModel
from claudia_creates.layout_plans import (
    add_placeholder,
    copy_layout,
    mark_placeholder,
    remove_from_layout,
    unmark_placeholder,
)
from claudia_creates.model import is_empty


@pytest.fixture
def deck(doc):
    """Three slides that follow "Two lists", whose only placeholder so far is the title, bound on every slide."""
    doc.execute(DefineLayout("two-lists", "Two lists"), author="ana")
    doc.execute(add(text_box("title", slide="two-lists", purpose="Title", text="Click to add a title")), author="ana")
    for slide in ("s1", "s2", "s3"):
        if slide != "s1":
            doc.execute(AddSlide(slide), author="ana")
        doc.execute(SetSlideLayout(slide, "two-lists"), author="ana")
        doc.execute(add(text_box(f"title-{slide}", slide=slide, bound_to_placeholder="title")), author="ana")
    return doc


def boxes_for(doc, placeholder: str) -> dict[str, str]:
    """The object bound to ``placeholder`` on each slide, by slide."""
    return {
        obj.holder: obj.id
        for slide in doc.model.order
        for obj in doc.model.objects_on(slide)
        if obj.anchor.bound_to_placeholder == placeholder
    }


# -- adding a placeholder gives every slide that follows the layout an empty box (D1544) ------------------------
@pytest.mark.must_not_break("E10.27")
def test_a_placeholder_added_to_a_layout_gives_every_following_slide_an_empty_box_and_one_undo_takes_it_back(deck):
    """The key risk of E10.27: a placeholder added in the editor does not reach the slides that follow the layout, or
    reaches them in a way one Undo does not take back."""
    left = text_box("left", slide="two-lists", purpose="Left list", x=60, y=300, w=500, h=300)
    deck.execute(add_placeholder(deck.model, left), author="ana")
    boxes = boxes_for(deck, "left")
    assert sorted(boxes) == ["s1", "s2", "s3"]
    for box in boxes.values():
        obj = deck.model.get(box)
        assert is_empty(obj)
        assert (obj.anchor.x, obj.anchor.y, obj.body.w, obj.body.h) == (60, 300, 500, 300)
    assert boxes_for(reopen(deck), "left") == boxes, "a replay of the log gives the same boxes"
    deck.undo("ana")
    assert "left" not in deck.model.objects
    assert boxes_for(deck, "left") == {}


def test_a_slide_on_another_layout_gets_no_box(deck):
    deck.execute(AddSlide("s4"), author="ana")
    deck.execute(SetSlideLayout("s4", "basic"), author="ana")
    deck.execute(add_placeholder(deck.model, text_box("left", slide="two-lists", purpose="Left list")), author="ana")
    assert "s4" not in boxes_for(deck, "left")


def test_only_a_placeholder_is_added_by_add_placeholder(deck):
    with pytest.raises(ValueError, match="purpose"):
        add_placeholder(deck.model, text_box("logo", slide="two-lists"))


# -- making a free object of the layout a placeholder (D1542, D1543) ---------------------------------------------
def test_a_text_box_made_a_placeholder_keeps_its_words_as_the_hint_and_the_slides_get_empty_boxes(deck):
    deck.execute(add(text_box("quote", slide="two-lists", text="Please quote the source")), author="ana")
    assert boxes_for(deck, "quote") == {}
    deck.execute(mark_placeholder(deck.model, "quote", "Source"), author="ana")
    quote = deck.model.get("quote")
    assert (quote.anchor.purpose, quote.body.paragraph.text) == ("Source", "Please quote the source")
    assert sorted(boxes_for(deck, "quote")) == ["s1", "s2", "s3"]
    assert all(is_empty(deck.model.get(box)) for box in boxes_for(deck, "quote").values())
    deck.undo("ana")
    assert deck.model.get("quote").anchor.purpose == ""
    assert boxes_for(deck, "quote") == {}


def test_a_picture_made_a_placeholder_drops_the_picture_and_keeps_its_frame(deck):
    put_image(deck, "pic", slide="two-lists", x=700, y=300, w=400, h=200)
    deck.execute(mark_placeholder(deck.model, "pic", "Picture"), author="ana")
    pic = deck.model.get("pic")
    assert (pic.body.kind, pic.body.ref, pic.body.imported) == ("image", None, None)
    assert (pic.anchor.x, pic.anchor.y, pic.body.w, pic.body.h, pic.anchor.purpose) == (700, 300, 400, 200, "Picture")
    assert is_empty(pic)
    boxes = boxes_for(deck, "pic")
    assert sorted(boxes) == ["s1", "s2", "s3"]
    assert all(deck.model.get(box).body.ref is None for box in boxes.values())
    restored = SlideModel.restore(deck.model.serialize())
    assert restored.get("pic").body.ref is None, "an empty picture placeholder survives a snapshot"
    deck.undo("ana")
    assert deck.model.get("pic").body.ref is not None


def test_an_empty_picture_box_is_only_a_place_and_is_drawn_nowhere(deck):
    put_image(deck, "pic", slide="two-lists")
    deck.execute(mark_placeholder(deck.model, "pic", "Picture"), author="ana")
    drawn = {obj.id for obj in deck.model.objects_drawn_on("s1")}
    assert "pic" not in drawn
    assert boxes_for(deck, "pic")["s1"] not in drawn


def test_an_image_without_a_picture_that_is_no_placeholder_is_refused(doc):
    asset = image_asset()
    doc.execute(DefineAsset("image", asset.to_data()), author="ana")
    empty = image_object("free", asset=asset)
    empty = replace(empty, body=replace(empty.body, ref=None, imported=None))
    with pytest.raises(ValueError, match="image"):
        doc.execute(add(empty), author="ana")


def test_a_purpose_taken_in_the_layout_is_refused_and_nothing_changes(deck):
    deck.execute(add(text_box("other", slide="two-lists")), author="ana")
    with pytest.raises(Refusal, match="one placeholder for each purpose"):
        deck.execute(mark_placeholder(deck.model, "other", "Title"), author="ana")
    assert deck.model.get("other").anchor.purpose == ""
    assert boxes_for(deck, "other") == {}


def test_a_chart_or_a_shape_is_not_made_a_placeholder(deck):
    put(deck, shape_object("box", slide="two-lists"))
    with pytest.raises(Refusal, match="text box or a picture"):
        mark_placeholder(deck.model, "box", "Box")


def test_an_object_of_a_slide_is_not_made_a_placeholder(deck):
    deck.execute(add(text_box("mine")), author="ana")
    with pytest.raises(Refusal, match="layout"):
        mark_placeholder(deck.model, "mine", "Mine")


# -- renaming a placeholder's purpose ----------------------------------------------------------------------------
def test_a_placeholder_gets_another_purpose_and_its_boxes_stay_bound(deck):
    before = boxes_for(deck, "title")
    assert mark_placeholder(deck.model, "title", "Heading") == SetPlaceholder("title", "Heading"), "no second box"
    deck.execute(SetPlaceholder("title", "Heading"), author="ana")
    assert deck.model.get("title").anchor.purpose == "Heading"
    assert boxes_for(deck, "title") == before
    deck.undo("ana")
    assert deck.model.get("title").anchor.purpose == "Title"


# -- unmaking and taking away a placeholder frees the slides' boxes (D1544) --------------------------------------
def test_unmaking_a_placeholder_frees_the_filled_boxes_where_they_stand_and_takes_the_empty_ones_away(deck):
    filled = boxes_for(deck, "title")["s2"]
    deck.execute(InsertText(filled, 0, "Results"), author="ana")
    deck.execute(unmark_placeholder(deck.model, "title"), author="ana")
    assert deck.model.get("title").anchor.purpose == ""
    assert boxes_for(deck, "title") == {}
    assert deck.model.get(filled).body.paragraph.text == "Results"
    assert deck.model.placeholder_of(deck.model.get(filled)) is None
    assert [obj.id for obj in deck.model.objects_on("s1")] == []
    deck.undo("ana")
    assert sorted(boxes_for(deck, "title")) == ["s1", "s2", "s3"]
    assert deck.model.get("title").anchor.purpose == "Title"


def test_a_free_box_is_moved_freely_after_its_placeholder_was_unmade(deck):
    filled = boxes_for(deck, "title")["s2"]
    deck.execute(InsertText(filled, 0, "Results"), author="ana")
    deck.execute(unmark_placeholder(deck.model, "title"), author="ana")
    deck.execute(move(filled, 10, 10, slide="s2"), author="ana")
    assert (deck.model.get(filled).anchor.x, deck.model.get(filled).anchor.y) == (10, 10)


def test_a_picture_placeholder_is_not_unmade(deck):
    put_image(deck, "pic", slide="two-lists")
    deck.execute(mark_placeholder(deck.model, "pic", "Picture"), author="ana")
    with pytest.raises(Refusal, match="picture"):
        unmark_placeholder(deck.model, "pic")


def test_taking_a_placeholder_away_keeps_the_filled_boxes_and_takes_the_empty_ones_with_it(deck):
    filled = boxes_for(deck, "title")["s2"]
    deck.execute(InsertText(filled, 0, "Results"), author="ana")
    deck.execute(remove_from_layout(deck.model, "title"), author="ana")
    assert "title" not in deck.model.objects
    assert [obj.id for obj in deck.model.objects_on("s2")] == [filled]
    assert deck.model.objects_on("s1") == [] and deck.model.objects_on("s3") == []
    assert filled in {obj.id for obj in deck.model.objects_drawn_on("s2")}
    deck.undo("ana")
    assert sorted(boxes_for(deck, "title")) == ["s1", "s2", "s3"]


# -- a built-in layout is not changed ----------------------------------------------------------------------------
def test_nothing_is_put_on_a_built_in_layout(doc):
    with pytest.raises(Refusal, match="built in"):
        doc.execute(add(text_box("logo", slide="basic")), author="ana")
    with pytest.raises(Refusal, match="built in"):
        add_placeholder(doc.model, text_box("title", slide="basic", purpose="Title"))


# -- what a layout is for ----------------------------------------------------------------------------------------
def test_a_layout_says_what_it_is_for_and_undo_takes_it_back(deck):
    deck.execute(DescribeLayout("two-lists", "Compare two things"), author="ana")
    assert deck.model.layouts["two-lists"].purpose == "Compare two things"
    assert reopen(deck).model.layouts["two-lists"].purpose == "Compare two things"
    deck.undo("ana")
    assert deck.model.layouts["two-lists"].purpose == ""


def test_a_built_in_layout_is_not_described(doc):
    with pytest.raises(Refusal, match="built in"):
        doc.execute(DescribeLayout("basic", "Anything"), author="ana")


# -- New layout… copies the layout of the slide ------------------------------------------------------------------
def test_new_layout_copies_the_placeholders_and_objects_in_their_order_and_no_slide_follows_it(deck):
    deck.execute(add(text_box("footer", slide="two-lists", y=760, text="Quarterly review")), author="ana")
    made, command = copy_layout(deck.model, "two-lists", "Two lists with picture", "Compare two things")
    deck.execute(command, author="ana")
    new = deck.model.layouts[made]
    assert new.name == "Two lists with picture"
    assert (new.purpose, new.origin, new.to_name) == ("Compare two things", "document", False)
    copies = deck.model.painting_order(new.id)
    originals = deck.model.painting_order("two-lists")
    assert [(o.anchor.purpose, o.body.paragraph.text) for o in copies] == [
        (o.anchor.purpose, o.body.paragraph.text) for o in originals
    ]
    assert not {o.id for o in copies} & {o.id for o in originals}
    assert deck.model.slides_following(new.id) == []
    deck.undo("ana")
    assert new.id not in deck.model.layouts


def test_new_layout_from_the_built_in_one_is_an_empty_layout_of_the_document(doc):
    made, command = copy_layout(doc.model, "basic", "Mine", "")
    doc.execute(command, author="ana")
    mine = doc.model.layouts[made]
    assert mine.origin == "document" and doc.model.objects_on(mine.id) == []


def test_new_layout_with_a_name_that_is_taken_is_refused(deck):
    with pytest.raises(Refusal, match="another layout has the name"):
        copy_layout(deck.model, "basic", "two LISTS", "")


def test_taking_a_placeholder_away_the_ordinary_way_frees_the_boxes_too(deck):
    """Delete in the editor goes through the model's removal, which every client and the ai use."""
    filled = boxes_for(deck, "title")["s2"]
    deck.execute(InsertText(filled, 0, "Results"), author="ana")
    deck.execute(deck.model.remove_command("title"), author="ana")
    assert deck.model.objects_on("s1") == [] and [o.id for o in deck.model.objects_on("s2")] == [filled]
    assert deck.model.get(filled).anchor.bound_to_placeholder == ""
