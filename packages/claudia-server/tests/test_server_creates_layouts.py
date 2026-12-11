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


def test_a_layout_is_read_front_first_as_a_slide_is_and_under_is_back_to_front(deck):
    """A band and a mark on it: the client takes `layout` as front first (D1740) and `under` as back to front."""
    doc, layout = deck
    band = add_text(doc, slide=layout, x=0, y=0, w=500, h=900)
    mark = add_text(doc, slide=layout, x=96, y=120, w=96, h=20)  # added later: in front of the band
    assert [obj["id"] for obj in call(doc, "layout", {"layout": layout})["objects"]] == [mark, band]
    assert [obj["id"] for obj in call(doc, "slide", {"slide": "s1"})["under"]] == [band, mark]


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


# -- E10.5: the offer ------------------------------------------------------------------------------------------------
def a_deck_with_a_title_on_two_slides(deck):
    doc, layout = deck
    title = call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "text", "purpose": "Title", "x": 100, "y": 40, "w": 800, "h": 100},
    )["object"]
    return doc, layout, title, boxes(doc, title)


def test_moving_a_box_of_a_placeholder_on_the_wire_puts_its_slide_on_a_provisional_layout(deck):
    doc, layout, title, held = a_deck_with_a_title_on_two_slides(deck)
    first, second = doc.model.order
    call(doc, "move_object", {"id": held[first], "x": 300, "y": 60})
    provisional = doc.model.layout_of(first)
    listed = {entry["id"]: entry for entry in call(doc, "layouts")}
    assert listed[provisional]["to_name"] is True and listed[provisional]["name"] == "Two lists 2"
    assert listed[layout]["to_name"] is False and doc.model.layout_of(second) == layout
    call(doc, "undo")
    assert doc.model.layout_of(first) == layout and provisional not in doc.model.layouts


def test_update_layout_instead_is_an_undo_and_the_same_change_on_the_placeholder(deck):
    doc, layout, title, held = a_deck_with_a_title_on_two_slides(deck)
    first, second = doc.model.order
    call(doc, "move_object", {"id": held[first], "x": 300, "y": 60})
    call(doc, "undo")
    call(doc, "move_object", {"id": title, "x": 300, "y": 60})
    for slide in (first, second):
        read = {o["id"]: o for o in call(doc, "slide", {"slide": slide})["objects"]}
        assert (read[held[slide]]["anchor"]["x"], read[held[slide]]["anchor"]["y"]) == (300, 60)
    assert [entry["name"] for entry in call(doc, "layouts")] == ["Basic", "Two lists"]


def test_new_layout_from_this_slide_names_the_provisional_layout_and_says_what_it_is_for(deck):
    doc, layout, title, held = a_deck_with_a_title_on_two_slides(deck)
    first = doc.model.order[0]
    call(doc, "rotate_object", {"id": held[first], "rotation": 10})
    provisional = doc.model.layout_of(first)
    call(doc, "name_layout", {"layout": provisional, "name": "Turned title", "purpose": "A title at an angle"})
    listed = {entry["id"]: entry for entry in call(doc, "layouts")}[provisional]
    assert (listed["name"], listed["purpose"], listed["to_name"]) == ("Turned title", "A title at an angle", False)
    with pytest.raises(RequestError):
        call(doc, "name_layout", {"layout": provisional, "name": "two lists", "purpose": ""})


def test_restyling_and_removing_a_box_of_a_placeholder_are_offered_on_the_wire(deck):
    doc, layout, title, held = a_deck_with_a_title_on_two_slides(deck)
    first, second = doc.model.order
    call(doc, "set_object_style", {"id": held[first], "style": "plain-box"})
    call(doc, "remove_object", {"id": held[second]})
    assert doc.model.layouts[doc.model.layout_of(first)].to_name
    assert doc.model.layouts[doc.model.layout_of(second)].to_name


def test_update_layout_instead_on_the_wire_reaches_every_slide_in_one_step(deck):
    doc, layout, title, held = a_deck_with_a_title_on_two_slides(deck)
    first, second = doc.model.order
    call(doc, "move_object", {"id": held[first], "x": 300, "y": 60})
    provisional = doc.model.layout_of(first)
    assert {entry["id"]: entry for entry in call(doc, "layouts")}[provisional]["parent"] == layout
    call(doc, "update_layout_instead", {"slide": first})
    for slide in (first, second):
        read = {o["id"]: o for o in call(doc, "slide", {"slide": slide})["objects"]}
        assert (read[held[slide]]["anchor"]["x"], read[held[slide]]["anchor"]["y"]) == (300, 60)
    assert provisional not in doc.model.layouts
    call(doc, "undo")
    assert doc.model.layout_of(first) == provisional
    with pytest.raises(RequestError):
        call(doc, "update_layout_instead", {"slide": second})


def test_the_preview_of_an_update_says_what_changes_on_each_slide_and_changes_nothing(deck):
    doc, layout, title, held = a_deck_with_a_title_on_two_slides(deck)
    first, second = doc.model.order
    call(doc, "move_object", {"id": held[first], "x": 300, "y": 60})
    before = doc.model.serialize()
    preview = call(doc, "update_layout_preview", {"slide": first})
    assert doc.model.serialize() == before, "a preview changes nothing"
    assert preview["layout"] == "Two lists"
    by_slide = {entry["slide"]: entry for entry in preview["slides"]}
    assert list(by_slide) == [first, second], "in the order of the slides"
    assert by_slide[first]["here"] is True
    assert by_slide[second]["changed"] == [
        {"id": held[second], "x": 300, "y": 60, "w": 800, "h": 100, "rotation": 0, "style": "plain-box"}
    ]
    assert by_slide[second]["freed"] == [] and by_slide[second]["removed"] == []


def test_the_preview_of_removing_a_placeholder_says_which_boxes_stay_free_and_which_go(deck):
    doc, layout, title, held = a_deck_with_a_title_on_two_slides(deck)
    first, second = doc.model.order
    third = call(doc, "add_slide")["slide"]  # on "Two lists", with an empty title box
    call(doc, "set_text", {"id": held[second], "text": "Results"})
    call(doc, "remove_object", {"id": held[first]})
    by_slide = {entry["slide"]: entry for entry in call(doc, "update_layout_preview", {"slide": first})["slides"]}
    assert by_slide[second]["freed"] == [held[second]]
    assert len(by_slide[third]["removed"]) == 1 and by_slide[third]["freed"] == []
    with pytest.raises(RequestError):
        call(doc, "update_layout_preview", {"slide": second})


# -- E10.5: the other objects of a layout, changed on a slide --------------------------------------------------------
def a_deck_with_a_logo(deck):
    doc, layout = deck
    third = call(doc, "add_slide")["slide"]  # follows "Two lists" like the slide before it
    logo = call(doc, "add_object", {"slide": layout, "kind": "text", "x": 1400, "y": 40, "w": 160, "h": 80})["object"]
    call(doc, "set_text", {"id": logo, "text": "ACME"})
    return doc, layout, logo, [*doc.model.order[:2], third]


def test_moving_the_logo_on_a_slide_is_offered_and_without_a_slide_it_changes_the_layout(deck):
    doc, layout, logo, (first, second, third) = a_deck_with_a_logo(deck)
    call(doc, "move_object", {"id": logo, "x": 1300, "y": 60, "slide": second})
    provisional = doc.model.layout_of(second)
    assert doc.model.layouts[provisional].to_name and doc.model.layout_of(first) == layout
    assert (doc.model.get(logo).anchor.x, doc.model.get(logo).anchor.y) == (1400, 40)
    call(doc, "undo")
    call(doc, "move_object", {"id": logo, "x": 1300, "y": 60})  # the layout editor: no slide
    assert doc.model.layout_of(second) == layout and doc.model.get(logo).anchor.x == 1300


def test_turning_restyling_resizing_and_removing_the_logo_on_a_slide_are_offered_too(deck):
    doc, layout, logo, (first, second, third) = a_deck_with_a_logo(deck)
    call(doc, "rotate_object", {"id": logo, "rotation": 10, "slide": first})
    call(doc, "set_object_style", {"id": logo, "style": "plain-box", "slide": second})
    call(doc, "remove_object", {"id": logo, "slide": third})
    assert all(doc.model.layouts[doc.model.layout_of(s)].to_name for s in (first, second, third))
    assert doc.model.get(logo).body.rotation == 0 and logo in doc.model.objects
    call(doc, "undo")
    call(doc, "resize_object", {"id": logo, "x": 1400, "y": 40, "w": 120, "h": 60, "slide": third})
    assert doc.model.layouts[doc.model.layout_of(third)].to_name and doc.model.get(logo).body.w == 160


def test_a_logo_changed_on_a_slide_of_another_layout_is_refused_in_words(deck):
    doc, layout, logo, _ = a_deck_with_a_logo(deck)
    other = call(doc, "add_slide")["slide"]
    call(doc, "set_slide_layout", {"slide": other, "layout": "basic"})
    with pytest.raises(RequestError):
        call(doc, "remove_object", {"id": logo, "slide": other})


def test_the_preview_of_a_logo_update_says_where_it_goes_and_that_a_deleted_one_goes(deck):
    doc, layout, logo, (first, second, third) = a_deck_with_a_logo(deck)
    call(doc, "move_object", {"id": logo, "x": 1300, "y": 60, "slide": second})
    by_slide = {entry["slide"]: entry for entry in call(doc, "update_layout_preview", {"slide": second})["slides"]}
    assert by_slide[first]["changed"] == [
        {"id": logo, "x": 1300, "y": 60, "w": 160, "h": 80, "rotation": 0, "style": doc.model.get(logo).body.style}
    ]
    assert by_slide[second]["here"] is True and by_slide[third]["taken_off"] == []
    call(doc, "update_layout_instead", {"slide": second})
    assert doc.model.get(logo).anchor.x == 1300
    call(doc, "remove_object", {"id": logo, "slide": second})
    by_slide = {entry["slide"]: entry for entry in call(doc, "update_layout_preview", {"slide": second})["slides"]}
    assert by_slide[first]["taken_off"] == [logo] and by_slide[first]["removed"] == []


def test_the_words_of_a_footer_written_on_a_slide_are_offered_and_the_preview_says_them(deck):
    doc, layout, footer, (first, second, third) = a_deck_with_a_logo(deck)  # its words are "ACME"
    call(doc, "write_words", {"id": footer, "text": "ACME 2027", "slide": second})
    assert doc.model.layouts[doc.model.layout_of(second)].to_name
    assert doc.model.get(footer).body.paragraph.text == "ACME"
    by_slide = {entry["slide"]: entry for entry in call(doc, "update_layout_preview", {"slide": second})["slides"]}
    assert by_slide[first]["changed"][0]["text"] == "ACME 2027"
    call(doc, "update_layout_instead", {"slide": second})
    assert doc.model.get(footer).body.paragraph.text == "ACME 2027"
    call(doc, "write_words", {"id": footer, "text": "ACME 2028"})  # the layout editor: no slide
    assert doc.model.layout_of(second) == layout


# -- E10.27: a picture put into a picture box ------------------------------------------------------------------------
def test_a_picture_put_into_a_picture_box_fills_its_frame_whatever_its_proportions(deck):
    doc, layout = deck
    picture = call(
        doc,
        "add_placeholder",
        {"layout": layout, "kind": "picture", "purpose": "Picture", "x": 900, "y": 300, "w": 600, "h": 400},
    )["object"]
    box = boxes(doc, picture)["s1"]
    params = {"data": tiny_gif(20, 80), "alt": "A tall tower", "source_name": "tower.gif", "source_path": None}
    call(doc, "put_picture", {"id": box, **params})
    read = {o["id"]: o for o in call(doc, "slide", {"slide": "s1"})["objects"]}[box]
    assert read["ref"] and (read["anchor"]["x"], read["anchor"]["y"], read["w"], read["h"]) == (900, 300, 600, 400)
    assert read["anchor"]["bound_to_placeholder"] == picture
    assert doc.model.get(box).body.imported.alt == "A tall tower"
    call(doc, "undo")
    assert doc.model.get(box).body.ref is None
    with pytest.raises(RequestError):  # a free text box is no picture box
        call(
            doc,
            "put_picture",
            {"id": next(o.id for o in doc.model.objects_on("s1") if o.body.kind == "text"), **params},
        )
