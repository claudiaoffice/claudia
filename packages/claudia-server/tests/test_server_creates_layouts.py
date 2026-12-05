"""The layout editor on the wire (E10.27, D1545-D1547): reading layouts, making one, placeholders, and what lies
under a slide."""

import pytest
from test_server_creates import ANN, VERA, add_text, call, tiny_gif

from claudia_core import Document, MemoryStore
from claudia_creates import SlideModel
from claudia_server.protocol import RequestError


@pytest.fixture
def deck():
    """Two slides, both following "Two lists", a layout with a title placeholder and a logo-like text."""
    doc = Document(SlideModel.empty(), store=MemoryStore())
    layout = call(doc, "new_layout", {"copy_of": "basic", "name": "Two lists", "purpose": "Compare two things"})[
        "layout"
    ]
    call(doc, "add_object", {"slide": "s1", "kind": "text", "x": 0, "y": 0, "w": 100, "h": 100})  # s1 has one own box
    second = call(doc, "add_slide")["slide"]
    for slide in ("s1", second):
        call(doc, "set_slide_layout", {"slide": slide, "layout": layout})
    return doc, layout


def objects_of(doc, layout):
    return {obj["id"]: obj for obj in call(doc, "layout", {"layout": layout})["objects"]}


def boxes(doc, placeholder):
    return {
        slide: obj["id"]
        for slide in doc.model.order
        for obj in call(doc, "slide", {"slide": slide})["objects"]
        if obj["anchor"].get("bound_to_placeholder") == placeholder
    }


def test_layouts_lists_every_layout_with_what_it_is_for_and_how_many_slides_follow_it(deck):
    doc, layout = deck
    listed = call(doc, "layouts")
    assert [entry["name"] for entry in listed] == ["Basic", "Two lists"]
    basic, two = listed
    assert (basic["id"], basic["origin"], basic["slides"]) == ("basic", "builtin", 0)
    assert (two["id"], two["purpose"], two["origin"], two["slides"], two["hidden"]) == (
        layout,
        "Compare two things",
        "document",
        2,
        False,
    )


def test_a_layout_is_read_like_a_slide_with_its_placeholders(deck):
    doc, layout = deck
    placeholder = call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "text", "purpose": "Title", "x": 80, "y": 40, "w": 1440, "h": 140},
    )["object"]
    read = call(doc, "layout", {"layout": layout})
    assert (read["layout"], read["name"], read["purpose"], read["origin"], read["slides"]) == (
        layout,
        "Two lists",
        "Compare two things",
        "document",
        2,
    )
    assert read["objects"][0]["id"] == placeholder
    assert read["objects"][0]["anchor"]["purpose"] == "Title"
    assert read["revision"]
    with pytest.raises(RequestError, match="unknown layout"):
        call(doc, "layout", {"layout": "s1"})


def test_new_layout_refuses_a_taken_name_in_words(deck):
    doc, _ = deck
    with pytest.raises(RequestError) as refused:
        call(doc, "new_layout", {"copy_of": "basic", "name": "two LISTS", "purpose": ""})
    assert refused.value.code == "command_error" and "another layout has the name" in refused.value.message


@pytest.mark.must_not_break("E10.27")
def test_a_placeholder_added_on_the_wire_reaches_every_slide_and_one_undo_takes_it_back(deck):
    """The key risk of E10.27 on the wire: a placeholder added in the editor does not give the slides their boxes, or
    one undo leaves some behind."""
    doc, layout = deck
    picture = call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "picture", "purpose": "Picture", "x": 900, "y": 300, "w": 600, "h": 400},
    )["object"]
    assert len(boxes(doc, picture)) == 2
    assert objects_of(doc, layout)[picture]["kind"] == "image"
    call(doc, "undo")
    assert picture not in objects_of(doc, layout) and boxes(doc, picture) == {}


def test_a_text_placeholder_starts_with_its_hint_in_the_persons_language_and_its_boxes_empty(deck):
    """D1542: the hint is the placeholder's own words; the slides' boxes start empty, so only the layout shows it."""
    doc, layout = deck
    title = call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "text", "purpose": "Title", "x": 0, "y": 0, "w": 400, "h": 100},
    )["object"]
    assert objects_of(doc, layout)[title]["paragraph"]["text"] == "Click to add text"
    for slide, box in boxes(doc, title).items():
        read = {obj["id"]: obj for obj in call(doc, "slide", {"slide": slide})["objects"]}
        assert read[box]["paragraph"]["text"] == ""


def test_nothing_is_added_to_the_built_in_layout(deck):
    doc, _ = deck
    with pytest.raises(RequestError, match="built in"):
        call(
            doc,
            "add_placeholder",
            {"layout": "basic", "kind": "text", "purpose": "Title", "x": 0, "y": 0, "w": 100, "h": 100},
        )
    with pytest.raises(RequestError, match="built in"):
        call(doc, "add_object", {"slide": "basic", "kind": "text", "x": 0, "y": 0, "w": 100, "h": 100})


def test_an_unknown_kind_of_placeholder_is_refused(deck):
    doc, layout = deck
    with pytest.raises(RequestError) as refused:
        call(
            doc,
            "add_placeholder",
            {"layout": layout, "kind": "chart", "purpose": "C", "x": 0, "y": 0, "w": 100, "h": 100},
        )
    assert refused.value.code == "bad_request"


def test_the_object_methods_take_a_layout_and_a_free_text_box_is_made_a_placeholder_and_free_again(deck):
    doc, layout = deck
    quote = add_text(doc, slide=layout, text="Please quote the source")
    call(doc, "move_object", {"id": quote, "x": 300, "y": 600})
    assert objects_of(doc, layout)[quote]["anchor"]["x"] == 300
    call(doc, "mark_placeholder", {"id": quote, "purpose": "Source"})
    assert objects_of(doc, layout)[quote]["anchor"]["purpose"] == "Source"
    assert len(boxes(doc, quote)) == 2
    call(doc, "mark_placeholder", {"id": quote, "purpose": "Citation"})
    assert objects_of(doc, layout)[quote]["anchor"]["purpose"] == "Citation"
    assert len(boxes(doc, quote)) == 2, "another purpose gives no second box"
    call(doc, "unmark_placeholder", {"id": quote})
    assert "purpose" not in objects_of(doc, layout)[quote]["anchor"]
    assert boxes(doc, quote) == {}


def test_a_taken_purpose_is_refused_in_words(deck):
    doc, layout = deck
    call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "text", "purpose": "Left list", "x": 0, "y": 0, "w": 100, "h": 100},
    )
    other = add_text(doc, slide=layout)
    with pytest.raises(RequestError, match="one placeholder for each purpose"):
        call(doc, "mark_placeholder", {"id": other, "purpose": "Left list"})


def test_removing_a_placeholder_keeps_what_a_slide_holds_and_takes_the_empty_boxes(deck):
    doc, layout = deck
    title = call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "text", "purpose": "Title", "x": 0, "y": 0, "w": 400, "h": 100},
    )["object"]
    filled = boxes(doc, title)[doc.model.order[1]]
    call(doc, "set_text", {"id": filled, "text": "Results"})
    call(doc, "remove_object", {"id": title})
    assert boxes(doc, title) == {}
    assert filled in {obj["id"] for obj in call(doc, "slide", {"slide": doc.model.order[1]})["objects"]}
    assert len(call(doc, "slide", {"slide": "s1"})["objects"]) == 1, "only s1's own box is left"


def test_a_layout_says_what_it_is_for(deck):
    doc, layout = deck
    call(doc, "describe_layout", {"layout": layout, "purpose": "Two options side by side"})
    assert call(doc, "layout", {"layout": layout})["purpose"] == "Two options side by side"


def test_the_slide_read_says_what_lies_under_the_slide_back_to_front_without_placeholders(deck):
    doc, layout = deck
    call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "text", "purpose": "Title", "x": 0, "y": 0, "w": 400, "h": 100},
    )
    footer = add_text(doc, slide=layout, y=780, text="Quarterly review")
    logo = call(
        doc,
        "add_image",
        {
            "slide": layout,
            "x": 1400,
            "y": 20,
            "w": 160,
            "h": 80,
            "data": tiny_gif(160, 80),
            "alt": "logo",
            "source_name": "logo.gif",
        },
    )["object"]
    under = call(doc, "slide", {"slide": "s1"})["under"]
    assert [obj["id"] for obj in under] == [footer, logo]
    assert call(doc, "slide", {"slide": "s1"})["layout"] == layout


def test_a_slide_on_the_basic_layout_has_nothing_under_it():
    doc = Document(SlideModel.empty(), store=MemoryStore())
    read = call(doc, "slide", {"slide": "s1"})
    assert (read["under"], read["layout"]) == ([], "basic")


def test_set_slide_layout_refuses_an_unknown_layout(deck):
    doc, _ = deck
    with pytest.raises(RequestError, match="unknown layout"):
        call(doc, "set_slide_layout", {"slide": "s1", "layout": "nope"})


def test_others_editing_a_layout_are_shown_by_presence_on_the_layout(deck):
    doc, layout = deck
    call(doc, "presence", {"regions": [{"kind": "objects", "holder": layout, "ids": []}]}, account=ANN)
    assert doc.presence.of("ann").regions[0].holder == layout


def test_a_viewer_does_not_edit_a_layout(deck):
    doc, layout = deck
    with pytest.raises(RequestError) as refused:
        call(doc, "describe_layout", {"layout": layout, "purpose": "x"}, account=VERA)
    assert refused.value.code == "forbidden"


# -- E10.5: a slide put on a layout, or added after one on it, gets a box in every placeholder ---------------------
def test_a_slide_put_on_a_layout_gets_a_box_in_every_placeholder_and_one_undo_takes_the_step_back():
    doc = Document(SlideModel.empty(), store=MemoryStore())
    layout = call(doc, "new_layout", {"copy_of": "basic", "name": "Two lists", "purpose": "Compare two things"})[
        "layout"
    ]
    title = call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "text", "purpose": "Title", "x": 0, "y": 0, "w": 400, "h": 100},
    )["object"]
    call(doc, "set_slide_layout", {"slide": "s1", "layout": layout})
    assert list(boxes(doc, title)) == ["s1"]
    call(doc, "undo")
    assert doc.model.layout_of("s1") == "basic" and boxes(doc, title) == {}


def test_a_slide_added_after_one_on_a_layout_follows_it_with_its_boxes(deck):
    doc, layout = deck
    title = call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "text", "purpose": "Title", "x": 0, "y": 0, "w": 400, "h": 100},
    )["object"]
    added = call(doc, "add_slide")["slide"]
    assert doc.model.layout_of(added) == layout
    assert added in boxes(doc, title)
    call(doc, "undo")
    assert added not in doc.model.order
