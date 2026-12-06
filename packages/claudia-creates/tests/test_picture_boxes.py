"""A picture put into the picture box of a slide (E10.27, D1543, ``layout-editor.feature``, "A picture placeholder
fills its frame and keeps the picture's proportions"): the box keeps the frame of its placeholder, and the picture fills
it, cut to fill and never stretched, whatever its own proportions. One step, one undo."""

import pytest
from conftest import add, image_asset, image_import, put_image, reopen, text_box

from claudia_core import Refusal, ResizeObject
from claudia_creates import DefineLayout, SetSlideLayout, SlideAnchor
from claudia_creates.layout_plans import empty_boxes, mark_placeholder, put_picture
from claudia_creates.model import is_empty


@pytest.fixture
def deck(doc):
    """ "Content and picture" with the picture placeholder "Picture" (400 × 200), and slide s1 following it."""
    doc.execute(DefineLayout("content", "Content and picture"), author="ana")
    put_image(doc, "pic", slide="content", x=700, y=300, w=400, h=200)
    doc.execute(mark_placeholder(doc.model, "pic", "Picture"), author="ana")
    doc.execute(SetSlideLayout("s1", "content"), author="ana")
    for box in empty_boxes(doc.model, "s1", "content"):
        doc.execute(add(box), author="ana")
    return doc


def box_of(doc) -> str:
    return next(o.id for o in doc.model.objects_on("s1") if o.anchor.bound_to_placeholder == "pic")


def frame(doc, object_id: str) -> tuple[int, int, int, int]:
    obj = doc.model.get(object_id)
    return (obj.anchor.x, obj.anchor.y, obj.body.w, obj.body.h)


@pytest.mark.must_not_break("E10.27")
def test_a_tall_picture_put_into_a_wide_picture_box_fills_its_frame_and_one_undo_takes_it_out(deck):
    """The key risk: the picture is refused for its proportions, or the box leaves its placeholder's frame."""
    box = box_of(deck)
    before = deck.model.serialize()
    tall = image_asset(20, 80)
    deck.execute(put_picture(deck.model, box, tall, image_import(tall.id), decorative=False), author="ana")
    obj = deck.model.get(box)
    assert (obj.body.ref, obj.anchor.bound_to_placeholder) == (tall.id, "pic")
    assert frame(deck, box) == (700, 300, 400, 200), "the frame of its placeholder, not the picture's proportions"
    assert not is_empty(obj) and box in {o.id for o in deck.model.objects_drawn_on("s1")}
    assert deck.model.fills_its_frame(obj)
    assert reopen(deck).model.serialize() == deck.model.serialize()
    deck.undo("ana")
    assert deck.model.serialize() == before


def test_a_picture_box_follows_its_placeholder_when_the_layout_changes_it(deck):
    box = box_of(deck)
    tall = image_asset(20, 80)
    deck.execute(put_picture(deck.model, box, tall, image_import(tall.id), decorative=False), author="ana")
    deck.execute(ResizeObject("pic", SlideAnchor("content", 600, 300).to_data(), 600, 200), author="ana")
    assert frame(deck, box) == (600, 300, 600, 200)


def test_a_free_picture_still_keeps_its_own_proportions(deck):
    with pytest.raises(Refusal):
        put_image(deck, "free", slide="s1", asset=image_asset(20, 80), w=400, h=200)


def test_only_a_picture_box_takes_a_picture_this_way(deck):
    deck.execute(add(text_box("words", slide="s1")), author="ana")
    tall = image_asset(20, 80)
    for not_a_box in ("words", "pic"):  # a text box; the placeholder itself, on the layout
        with pytest.raises(ValueError):
            put_picture(deck.model, not_a_box, tall, image_import(tall.id), decorative=False)
