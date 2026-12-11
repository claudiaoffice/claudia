"""The methods a slide view needs: slides, their objects, the shapes to insert, and the edits (creates)."""

import base64
import json
import struct

import pytest

from claudia_core import Document, MemoryStore
from claudia_creates import ShapeLibrary, SlideModel
from claudia_server.apps.creates.methods import creates_methods, creates_methods_with
from claudia_server.auth import Account
from claudia_server.protocol import Context, Limits, RequestError, answered

ANN = Account("ann", "owner")
BEN = Account("ben", "editor")
VERA = Account("vera", "viewer")


@pytest.fixture
def deck():
    return Document(SlideModel.empty(), store=MemoryStore())


def call(doc, name, params=None, account=ANN, methods=creates_methods):
    ctx = Context(doc, account, Limits(), users=lambda: ["ann", "ben"], lock_seconds=30.0)
    return answered(methods.dispatch(ctx, name, params))


def add_text(doc, **params):
    given = {"slide": "s1", "kind": "text", "x": 100, "y": 100, "w": 400, "h": 120, **params}
    return call(doc, "add_object", given)["object"]


def add_shape(doc, shape="rectangle", **params):
    given = {"slide": "s1", "kind": "shape", "shape": shape, "x": 200, "y": 200, "w": 300, "h": 200, **params}
    return call(doc, "add_object", given)["object"]


def tiny_gif(width=40, height=20) -> str:
    """A tiny, valid GIF (no real pixels), base64-encoded as a client would send it."""
    header = b"GIF89a" + struct.pack("<HHBBB", width, height, 0, 0, 0)
    frame = b"\x2c" + struct.pack("<HHHH", 0, 0, width, height) + b"\x00" + b"\x02\x01\x00\x00"
    return base64.b64encode(header + frame + b"\x3b").decode("ascii")


def add_image(doc, **params):
    given = {
        "slide": "s1",
        "x": 100,
        "y": 100,
        "w": 400,
        "h": 200,
        "data": tiny_gif(400, 200),
        "alt": "a sample picture",
        "source_name": "pic.gif",
        **params,
    }
    return call(doc, "add_image", given)["object"]


def objects(doc, slide="s1"):
    return call(doc, "slide", {"slide": slide})["objects"]


def test_a_new_presentation_has_one_empty_slide(deck):
    assert call(deck, "slides") == [{"id": "s1", "name": "", "objects": 0, "seconds": None, "has_notes": False}]
    assert call(deck, "slide", {"slide": "s1"}) == {
        "revision": None,
        "slide": "s1",
        "layout": "basic",
        "objects": [],
        "under": [],
        "notes": "",
        "seconds": None,
    }


def test_a_text_box_is_added_with_a_plain_box_and_body_text_words(deck):
    added = call(deck, "add_object", {"slide": "s1", "kind": "text", "x": 100, "y": 80, "w": 400, "h": 120})
    assert added["revision"] == "main:1"
    (box,) = objects(deck)
    assert box["id"] == added["object"]
    assert (box["kind"], box["anchor"]["x"], box["anchor"]["y"], box["w"], box["h"]) == ("text", 100, 80, 400, 120)
    assert box["style"] == "plain-box" and box["paragraph"]["style"] == "body-text"  # two slots (D304, D310)
    assert box["paragraph"]["text"] == "" and box["ref"] is None
    assert call(deck, "slides") == [{"id": "s1", "name": "", "objects": 1, "seconds": None, "has_notes": False}]


def test_text_can_be_given_when_the_box_is_added(deck):
    add_text(deck, text="Quarterly goals")
    assert objects(deck)[0]["paragraph"]["text"] == "Quarterly goals"


def test_a_shape_brings_its_outline_into_the_document_once(deck):
    first = add_shape(deck)
    second = add_shape(deck, x=600)
    assert first != second
    shapes = call(deck, "shapes")
    assert [s["id"] for s in shapes["document"]] == ["rectangle"]
    assert shapes["document"][0]["path"].startswith("M")
    assert [o["style"] for o in objects(deck)] == ["plain-shape", "plain-shape"]


def test_adding_a_shape_is_one_step_in_the_history(deck):
    add_shape(deck)
    assert deck.history_for("ann").undo_label == "Add shape"
    deck.undo("ann")
    assert objects(deck) == [] and call(deck, "shapes")["document"] == []


def test_the_library_lists_the_shapes_to_insert_and_the_styles(deck):
    shapes = call(deck, "shapes")
    assert [s["id"] for s in shapes["library"]] == ["circle", "rectangle", "triangle"]
    assert shapes["library"][0]["aspect"] == 1
    assert [s["id"] for s in call(deck, "styles")] == [
        "body-text",
        "slide-title",
        "shape-label",
        "plain-shape",
        "plain-box",
        "plain-image",
    ]
    assert call(deck, "styles")[0]["css"]["font-size"]


def test_a_user_defined_shape_is_offered_and_used(deck, tmp_path):
    star = {
        "format": 1,
        "id": "star",
        "name": "Star",
        "path": "M50 0 L61 38 L100 38 L69 62 L80 100 L50 77 L20 100 L31 62 L0 38 L39 38 Z",
    }
    (tmp_path / "star.json").write_text(json.dumps(star))
    methods = creates_methods_with(ShapeLibrary.load([tmp_path]))
    assert "star" in [s["id"] for s in call(deck, "shapes", methods=methods)["library"]]
    call(
        deck,
        "add_object",
        {"slide": "s1", "kind": "shape", "shape": "star", "x": 0, "y": 0, "w": 200, "h": 200},
        methods=methods,
    )
    assert [s["id"] for s in call(deck, "shapes", methods=methods)["document"]] == ["star"]
    other = Document(SlideModel.empty(), store=MemoryStore())
    with pytest.raises(RequestError) as caught:
        add_shape(other, "star")  # a server without the star in its library cannot use it
    assert caught.value.code == "bad_request"


def test_a_document_keeps_working_with_a_shape_its_server_has_lost(deck, tmp_path):
    star = {"format": 1, "id": "star", "name": "Star", "path": "M50 0 L100 100 L0 100 Z"}
    (tmp_path / "star.json").write_text(json.dumps(star))
    call(
        deck,
        "add_object",
        {"slide": "s1", "kind": "shape", "shape": "star", "x": 0, "y": 0, "w": 200, "h": 200},
        methods=creates_methods_with(ShapeLibrary.load([tmp_path])),
    )
    add_shape(deck, "star", x=500)  # the document carries the outline itself
    assert len(objects(deck)) == 2


@pytest.mark.parametrize(
    ("params", "code"),
    [
        ({"kind": "picture"}, "bad_request"),
        ({"kind": "shape"}, "bad_request"),  # a shape needs a shape
        ({"kind": "text", "shape": "circle"}, "command_error"),  # a text box has no outline
        ({"kind": "shape", "shape": "hexagon"}, "bad_request"),
        ({"slide": "nowhere"}, "command_error"),
        ({"x": -5}, "command_error"),
        ({"x": 1500}, "command_error"),
        ({"w": 3}, "command_error"),
        ({"x": 1.5}, "bad_request"),
        ({"text": 7}, "bad_request"),
    ],
)
def test_a_bad_object_is_refused_and_changes_nothing(deck, params, code):
    given = {"slide": "s1", "kind": "text", "x": 100, "y": 100, "w": 400, "h": 120, **params}
    with pytest.raises(RequestError) as caught:
        call(deck, "add_object", given)
    assert caught.value.code == code
    assert objects(deck) == [] and call(deck, "shapes")["document"] == []


def test_a_circle_must_keep_its_proportions(deck):
    add_shape(deck, "circle", w=200, h=200)
    with pytest.raises(RequestError, match="proportions") as caught:
        add_shape(deck, "circle", w=300, h=200)
    assert caught.value.code == "command_error"


def test_an_object_moves_resizes_and_is_edited(deck):
    box = add_text(deck)
    assert call(deck, "move_object", {"id": box, "x": 300, "y": 50})["revision"] == "main:2"
    call(deck, "resize_object", {"id": box, "x": 300, "y": 50, "w": 500, "h": 200})
    call(deck, "set_text", {"id": box, "text": "Hello"})
    (found,) = objects(deck)
    assert (found["anchor"]["x"], found["anchor"]["y"], found["w"], found["h"], found["paragraph"]["text"]) == (
        300,
        50,
        500,
        200,
        "Hello",
    )
    assert deck.history_for("ann").undo_label == "Edit text"


def test_an_object_snaps_by_default_and_can_be_released_and_held_again(deck):
    box = add_text(deck)
    assert objects(deck)[0]["snap"] is True
    call(deck, "set_snap", {"id": box, "snap": False})
    assert objects(deck)[0]["snap"] is False
    assert deck.history_for("ann").undo_label == "Release from grid"
    call(deck, "set_snap", {"id": box, "snap": True})
    assert objects(deck)[0]["snap"] is True
    assert deck.history_for("ann").undo_label == "Snap to grid"


def test_an_object_is_removed_and_comes_back_on_undo(deck):
    first, second = add_text(deck), add_text(deck, x=700)
    call(deck, "remove_object", {"id": first})
    assert [o["id"] for o in objects(deck)] == [second]
    deck.undo("ann")
    assert [o["id"] for o in objects(deck)] == [second, first], "it is back where it was in the stack, front first"


def test_moving_something_that_is_not_there_is_an_error_not_a_crash(deck):
    for name, params in (
        ("move_object", {"id": "ghost", "x": 1, "y": 1}),
        ("resize_object", {"id": "ghost", "x": 1, "y": 1, "w": 50, "h": 50}),
        ("set_text", {"id": "ghost", "text": "x"}),
        ("set_snap", {"id": "ghost", "snap": False}),
        ("remove_object", {"id": "ghost"}),
    ):
        with pytest.raises(RequestError) as caught:
            call(deck, name, params)
        assert caught.value.code == "command_error"


def test_ids_of_removed_objects_are_not_handed_out_again(deck):
    seen = set()
    for _ in range(30):
        box = add_text(deck)
        assert box not in seen
        seen.add(box)
        call(deck, "remove_object", {"id": box})


def test_slides_are_added_at_the_end(deck):
    added = call(deck, "add_slide")
    assert added["slide"] != "s1" and added["revision"] == "main:1"
    assert [s["id"] for s in call(deck, "slides")] == ["s1", added["slide"]]
    add_text(deck, slide=added["slide"])
    assert call(deck, "slides")[1]["objects"] == 1


def test_a_slide_is_removed_with_everything_on_it_in_one_step_and_undo_brings_it_back(deck):
    added = call(deck, "add_slide")["slide"]
    call(deck, "set_slide_notes", {"slide": added, "notes": "Say thanks"})
    box = add_text(deck, slide=added, text="Thanks")
    first, second = add_shape(deck, slide=added), add_shape(deck, slide=added, x=700)
    call(deck, "group_objects", {"ids": [first, second]})
    before = deck.model.serialize()
    call(deck, "remove_slide", {"slide": added})
    assert [s["id"] for s in call(deck, "slides")] == ["s1"]
    assert box not in deck.model.objects and first not in deck.model.objects
    call(deck, "undo")
    assert deck.model.serialize() == before


def test_the_only_slide_and_an_unknown_one_are_not_removed(deck):
    with pytest.raises(RequestError, match="at least one slide"):
        call(deck, "remove_slide", {"slide": "s1"})
    with pytest.raises(RequestError):
        call(deck, "remove_slide", {"slide": "nope"})


def test_a_slide_is_moved_to_another_place_in_one_step(deck):
    second, third = call(deck, "add_slide")["slide"], call(deck, "add_slide")["slide"]
    call(deck, "move_slide", {"slide": third, "at": 0})
    assert [s["id"] for s in call(deck, "slides")] == [third, "s1", second]
    call(deck, "undo")
    assert [s["id"] for s in call(deck, "slides")] == ["s1", second, third]


@pytest.mark.parametrize(("slide", "at"), [("nope", 0), ("s1", 1), ("s1", -1), ("s1", 0)])
def test_a_move_the_presentation_cannot_make_is_refused(deck, slide, at):
    """An unknown slide, a place it does not have (it has one slide), and the place the slide has already."""
    with pytest.raises(RequestError) as caught:
        call(deck, "move_slide", {"slide": slide, "at": at})
    assert caught.value.code == "command_error"


def test_viewers_may_look_but_not_change(deck):
    box = add_text(deck)
    assert call(deck, "slides", account=VERA) and call(deck, "slide", {"slide": "s1"}, account=VERA)
    assert call(deck, "shapes", account=VERA) and call(deck, "styles", account=VERA)
    for name, params in (
        ("add_object", {"slide": "s1", "kind": "text", "x": 0, "y": 0, "w": 100, "h": 50}),
        ("move_object", {"id": box, "x": 1, "y": 1}),
        ("set_text", {"id": box, "text": "x"}),
        ("set_snap", {"id": box, "snap": False}),
        ("describe_object", {"id": box, "description": "x"}),
        ("remove_object", {"id": box}),
        ("add_slide", {}),
        ("move_slide", {"slide": "s1", "at": 0}),
        ("set_slide_notes", {"slide": "s1", "notes": "x"}),
        ("set_slide_time", {"slide": "s1", "seconds": 60}),
    ):
        with pytest.raises(RequestError) as caught:
            call(deck, name, params, account=VERA)
        assert caught.value.code == "forbidden"


# -- speaker notes and planned times (E10.2, D342, D343) -----------------------------------------------------------
def test_notes_and_planned_times_are_set_and_read_back(deck):
    call(deck, "set_slide_notes", {"slide": "s1", "notes": "Start with **2019**."})
    call(deck, "set_slide_time", {"slide": "s1", "seconds": 120})
    assert call(deck, "slides") == [{"id": "s1", "name": "", "objects": 0, "seconds": 120, "has_notes": True}]
    one = call(deck, "slide", {"slide": "s1"})
    assert (one["notes"], one["seconds"]) == ("Start with **2019**.", 120)
    call(deck, "set_slide_time", {"slide": "s1", "seconds": None})
    call(deck, "set_slide_notes", {"slide": "s1", "notes": ""})
    assert call(deck, "slides")[0]["seconds"] is None and not call(deck, "slides")[0]["has_notes"]


def test_a_note_or_time_that_cannot_be_kept_is_a_command_error(deck):
    for name, params in (
        ("set_slide_notes", {"slide": "nope", "notes": "x"}),
        ("set_slide_notes", {"slide": "s1", "notes": "a\x00b"}),
        ("set_slide_time", {"slide": "s1", "seconds": 0}),
        ("set_slide_time", {"slide": "s1", "seconds": 90000}),
        ("set_slide_time", {"slide": "nope", "seconds": 60}),
    ):
        with pytest.raises(RequestError) as caught:
            call(deck, name, params)
        assert caught.value.code == "command_error", (name, params)


def test_notes_and_times_are_steps_of_the_history(deck):
    call(deck, "set_slide_time", {"slide": "s1", "seconds": 60})
    call(deck, "undo")
    assert call(deck, "slides")[0]["seconds"] is None


def test_a_selection_can_be_held_and_then_only_the_holder_changes_the_object(deck):
    box = add_text(deck)
    selection = {"kind": "objects", "holder": "s1", "ids": [box]}
    call(deck, "lock", {"regions": [selection]})
    with pytest.raises(RequestError) as caught:
        call(deck, "move_object", {"id": box, "x": 5, "y": 5}, account=BEN)
    assert caught.value.code == "locked"
    call(deck, "move_object", {"id": box, "x": 5, "y": 5})
    call(deck, "unlock")
    call(deck, "move_object", {"id": box, "x": 9, "y": 9}, account=BEN)
    assert objects(deck)[0]["anchor"]["x"] == 9


def test_a_selection_must_look_like_one(deck):
    with pytest.raises(RequestError) as caught:
        call(deck, "presence", {"regions": [{"kind": "objects", "holder": "s1", "ids": "all"}]})
    assert caught.value.code == "bad_request"


def test_words_are_written_as_typed_so_the_words_that_stay_keep_their_writer(deck):
    """write_words (step G): only what differs changes, one step in the history; nothing at all for the same words."""
    box = add_text(deck)
    call(deck, "set_text", {"id": box, "text": "Why we did it"})
    revision = call(deck, "write_words", {"id": box, "text": "Why we did it"}, account=BEN)["revision"]
    assert revision == deck.revision.to_data()
    call(deck, "write_words", {"id": box, "text": "Why we really did it"}, account=BEN)
    (found,) = objects(deck)
    assert found["paragraph"]["text"] == "Why we really did it"
    assert [(r[0], r[1]) for r in found["paragraph"]["runs"]] == [(7, "ann"), (7, "ben"), (6, "ann")]
    assert deck.history_for("ben").undo_label == "Edit text"
    with pytest.raises(RequestError, match="no text"):
        call(deck, "write_words", {"id": add_image(deck), "text": "x"})


def test_the_methods_are_described_for_client_developers(deck):
    described = creates_methods.describe()["methods"]
    for name in (
        "slides",
        "slide",
        "shapes",
        "styles",
        "add_object",
        "move_object",
        "resize_object",
        "set_text",
        "write_words",
        "set_snap",
        "set_slide_notes",
        "set_slide_time",
        "describe_object",
    ):
        assert described[name]["doc"], name
    assert described["add_object"]["write"] and not described["slide"]["write"]
    assert {"ping", "undo", "lock"} <= set(described), "the core methods are all there"


def test_a_stale_base_is_refused_like_everywhere(deck):
    box = add_text(deck)
    call(deck, "move_object", {"id": box, "x": 2, "y": 2, "base": "main:1"})
    with pytest.raises(RequestError) as caught:
        call(deck, "move_object", {"id": box, "x": 3, "y": 3, "base": "other:9"})
    assert caught.value.code == "stale"


def test_a_presentation_comes_back_after_a_restart_with_its_shapes_and_order(tmp_path):
    from claudia_server.filestore import FileProvider

    deck = FileProvider(tmp_path, SlideModel).create("talk")
    text = add_text(deck, text="Agenda")
    circle = add_shape(deck, "circle", w=200, h=200)
    call(deck, "move_object", {"id": text, "x": 30, "y": 40})
    call(deck, "remove_object", {"id": circle})
    deck.undo("ann")
    before = {"objects": objects(deck), "shapes": call(deck, "shapes")["document"], "slides": call(deck, "slides")}

    back = FileProvider(tmp_path, SlideModel).open("talk")
    assert objects(back) == before["objects"] and [o["id"] for o in objects(back)] == [circle, text]
    assert call(back, "shapes")["document"] == before["shapes"] and call(back, "slides") == before["slides"]
    agenda = objects(back)[1]  # behind the circle, which came later
    assert agenda["anchor"]["x"] == 30 and agenda["paragraph"]["text"] == "Agenda"


# -- images (E10.8): add_image, the plain-image style, and the source path ---------------------
def test_an_image_is_imported_with_the_plain_image_style(deck):
    added = add_image(deck)
    (obj,) = objects(deck)
    assert obj["id"] == added
    assert (obj["kind"], obj["style"]) == ("image", "plain-image")
    assert obj["ref"] is not None and obj["kind"] == "image"
    assert obj["imported"]["alt"] == "a sample picture" and obj["imported"]["source"] == "disk"
    assert [i["id"] for i in call(deck, "images")] == [obj["ref"]]


def test_the_asset_is_shared_between_two_objects_using_the_same_picture(deck):
    data = tiny_gif(300, 150)
    first = add_image(deck, w=300, h=150, data=data, alt="a")
    second = add_image(deck, x=500, w=300, h=150, data=data, alt="b")
    assert first != second
    assert len(call(deck, "images")) == 1, "the identical picture is decoded once and shared"


def test_an_image_keeps_its_proportions(deck):
    added = add_image(deck, data=tiny_gif(400, 200), w=400, h=200)
    with pytest.raises(RequestError, match="proportions") as caught:
        call(deck, "resize_object", {"id": added, "x": 0, "y": 0, "w": 400, "h": 400})
    assert caught.value.code == "command_error"


def test_add_image_needs_a_real_image_and_a_description(deck):
    with pytest.raises(RequestError) as caught:
        add_image(deck, data="not an image at all!!")
    assert caught.value.code == "bad_request"  # not valid base64

    not_a_picture = base64.b64encode(b"hello, this is not a picture").decode("ascii")
    with pytest.raises(RequestError) as caught:
        add_image(deck, data=not_a_picture)
    assert caught.value.code == "command_error"  # understood as a request, refused as an image

    with pytest.raises(RequestError) as caught:
        add_image(deck, alt="")
    assert caught.value.code == "command_error"  # every imported image needs a description


def test_a_decorative_picture_is_imported_with_no_description(deck):
    add_image(deck, alt="", decorative=True)
    (obj,) = objects(deck)
    assert obj["decorative"] is True and obj["description"] == "" and obj["imported"]["alt"] == ""


def test_a_decorative_picture_is_not_also_described(deck):
    with pytest.raises(RequestError, match="decorative") as caught:
        add_image(deck, alt="a flourish", decorative=True)
    assert caught.value.code == "command_error"
    assert objects(deck) == []


def test_a_picture_that_is_not_decorative_needs_its_description_and_says_so(deck):
    with pytest.raises(RequestError, match="decorative") as caught:
        add_image(deck, alt="   ")
    assert caught.value.code == "command_error", "the message names the way out: mark it decorative"


# -- what an object says to someone who cannot see it (BITV 1.1.1) ------------------------------------------------
def test_an_object_is_described_and_the_slide_lists_the_description(deck):
    box = add_shape(deck)
    assert (objects(deck)[0]["description"], objects(deck)[0]["decorative"]) == ("", False)
    added = call(deck, "describe_object", {"id": box, "description": "a grey box that stands for the server"})
    assert added["revision"]
    assert objects(deck)[0]["description"] == "a grey box that stands for the server"
    assert deck.history_for("ann").undo_label == "Describe object"


def test_an_object_is_marked_as_decoration_in_one_step(deck):
    box = add_shape(deck)
    call(deck, "describe_object", {"id": box, "description": "", "decorative": True})
    assert (objects(deck)[0]["description"], objects(deck)[0]["decorative"]) == ("", True)
    assert deck.history_for("ann").undo_label == "Mark as decorative"
    deck.undo("ann")
    assert objects(deck)[0]["decorative"] is False


def test_a_picture_cannot_be_left_with_neither_a_description_nor_the_decorative_mark(deck):
    """The model allows an object not described yet; the way in for a person or the ai does not for a picture."""
    picture = add_image(deck)
    with pytest.raises(RequestError, match="decorative") as caught:
        call(deck, "describe_object", {"id": picture, "description": ""})
    assert caught.value.code == "command_error"
    assert objects(deck)[0]["description"] == "a sample picture", "a refused request changes nothing"


def test_describing_an_object_that_is_not_there_is_refused(deck):
    with pytest.raises(RequestError, match="ghost") as caught:
        call(deck, "describe_object", {"id": "ghost", "description": "x"})
    assert caught.value.code == "command_error"


def test_add_object_refuses_kind_image_and_points_to_add_image(deck):
    with pytest.raises(RequestError, match="add_image") as caught:
        call(deck, "add_object", {"slide": "s1", "kind": "image", "x": 0, "y": 0, "w": 100, "h": 50})
    assert caught.value.code == "bad_request"


@pytest.mark.parametrize(("kind", "pointer"), [("chart", "computes"), ("container", "add_container")])
def test_add_object_refuses_the_kinds_it_cannot_make_and_says_where_they_come_from(deck, kind, pointer):
    """A chart or a container is made from a definition, which `add_object` has none of. Since the containers
    came (D390) the object kinds include "container", and both kinds reached a lookup of the kind's style that failed
    with an internal error, after a message that listed them as allowed."""
    with pytest.raises(RequestError, match=pointer) as caught:
        call(deck, "add_object", {"slide": "s1", "kind": kind, "x": 0, "y": 0, "w": 100, "h": 50})
    assert caught.value.code == "bad_request"
    assert objects(deck) == [], "a refused request changes nothing"


def test_a_saved_source_path_is_the_same_for_everyone(deck):
    add_image(deck, source_path="/Users/ann/Documents/chart.gif")  # imported by ANN (the default account)
    for account in (ANN, BEN, VERA):
        (seen,) = call(deck, "slide", {"slide": "s1"}, account=account)["objects"]
        assert seen["imported"]["source_path"] == "/Users/ann/Documents/chart.gif", account.user


def test_viewers_may_look_at_images_but_not_add_one(deck):
    assert call(deck, "images", account=VERA) == []
    with pytest.raises(RequestError) as caught:
        call(
            deck,
            "add_image",
            {"slide": "s1", "x": 0, "y": 0, "w": 100, "h": 50, "data": tiny_gif(), "alt": "x", "source_name": "x"},
            account=VERA,
        )
    assert caught.value.code == "forbidden"


def test_adding_an_image_is_one_step_in_the_history_and_undo_takes_both_away(deck):
    add_image(deck)
    assert deck.history_for("ann").undo_label == "Add image"
    deck.undo("ann")
    assert objects(deck) == [] and call(deck, "images") == []


def test_a_presentation_with_an_image_comes_back_after_a_restart(tmp_path):
    from claudia_server.filestore import FileProvider

    deck = FileProvider(tmp_path, SlideModel).create("talk")
    add_image(deck)
    before = {"objects": objects(deck), "images": call(deck, "images")}

    back = FileProvider(tmp_path, SlideModel).open("talk")
    assert objects(back) == before["objects"]
    assert call(back, "images") == before["images"]


# ----------------------------------------------------------------------------- export to PowerPoint (D212)
def test_export_office_returns_pptx_bytes_that_round_trip(deck):
    from claudia_creates_io import pptx_to_slides

    add_text(deck, text="Hello there")
    answer = call(deck, "export_office", {"format": "pptx"})
    assert answer["format"] == "pptx"
    assert answer["content_type"] == "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    raw = base64.b64decode(answer["data"])
    assert raw[:2] == b"PK"  # a pptx is a zip
    reloaded = pptx_to_slides(raw)
    assert len(reloaded.order) == 1


def test_a_pptx_says_who_made_it_when_and_not_what_wrote_it(deck):
    from claudia_opc_io import read_parts

    add_text(deck, text="Hello there")
    core = read_parts(base64.b64decode(call(deck, "export_office", {"format": "pptx"})["data"]))["docProps/core.xml"]
    assert b">ann</dc:creator>" in core and b">ann</cp:lastModifiedBy>" in core
    assert b"python-pptx" not in core and b"<dcterms:created" in core


def test_export_office_returns_an_odp_that_round_trips_and_says_who_made_it_when(deck):
    from claudia_creates_io import odp_to_slides

    from claudia_odf_io import problems, read_info
    from claudia_opc_io import read_parts

    add_text(deck, text="Hello there")
    answer = call(deck, "export_office", {"format": "odp"})
    assert answer["format"] == "odp"
    assert answer["content_type"] == "application/vnd.oasis.opendocument.presentation"
    raw = base64.b64decode(answer["data"])
    assert problems(raw) == []
    assert [o.body.paragraph.text for o in odp_to_slides(raw).objects.values()] == ["Hello there"]
    info = read_info(read_parts(raw)["meta.xml"])
    assert info.creator == "ann" and info.modifier == "ann"
    assert info.created and info.modified
    # who typed which words is not something an odp keeps
    assert {"kind": "authorship", "detail": "", "count": 1} in answer["losses"]


def test_a_viewers_pptx_and_odp_say_nothing_the_history_holds(deck):
    """SEC-26 (D2008): a viewer cannot read the history, so her export says neither who made or changed the deck nor
    when."""
    from claudia_odf_io import read_info
    from claudia_opc_io import read_parts

    add_text(deck, text="Hello there")
    pptx = read_parts(base64.b64decode(call(deck, "export_office", {"format": "pptx"}, VERA)["data"]))
    assert b">ann<" not in pptx["docProps/core.xml"] and b"<dcterms:created" not in pptx["docProps/core.xml"]
    odp = read_parts(base64.b64decode(call(deck, "export_office", {"format": "odp"}, VERA)["data"]))
    info = read_info(odp["meta.xml"])
    assert (info.creator, info.created, info.modifier, info.modified) == (None, None, None, None)


def test_export_office_to_pptx_says_what_it_could_not_keep(deck):
    add_text(deck, text="Hello there")
    # who typed which words is not something a pptx keeps either
    assert call(deck, "export_office", {"format": "pptx"})["losses"] == [
        {"kind": "authorship", "detail": "", "count": 1}
    ]


def test_export_office_rejects_an_unknown_format(deck):
    with pytest.raises(RequestError):
        call(deck, "export_office", {"format": "key"})


def test_a_new_shapes_words_start_under_shape_label_and_a_text_boxs_under_body_text(deck):
    """D310: a shape has an outline style and its words a paragraph style of their own (``shape-label``)."""
    shape, text = add_shape(deck, text="a label"), add_text(deck, text="words")
    assert (deck.model.get(shape).body.style, deck.model.get(shape).body.paragraph.style) == (
        "plain-shape",
        "shape-label",
    )
    assert deck.model.get(text).body.paragraph.style == "body-text"


def test_deviating_a_shapes_style_keeps_its_kind(deck):
    """A deviation is a style of the same kind as its parent (D305): changing a shape's outline makes an outline."""
    shape = add_shape(deck)
    made = call(
        deck, "deviate_object_style", {"parent": "plain-shape", "objects": [shape], "set": {"stroke-width": "9px"}}
    )
    assert deck.model.styles.get(made["style"]).kind == "outline"
    with pytest.raises(RequestError, match="font-size"):
        call(deck, "deviate_object_style", {"parent": "plain-shape", "objects": [shape], "set": {"font-size": "9px"}})


def test_the_words_of_an_object_are_restyled_through_the_shared_method(deck):
    """`set_paragraph_style` is one of the shared style methods now, so all three apps have it (plan, step 1.4)."""
    shape = add_shape(deck, text="a label")
    call(deck, "set_paragraph_style", {"id": shape, "style": "body-text"})
    assert deck.model.get(shape).body.paragraph.style == "body-text"
    with pytest.raises(RequestError, match="cannot be put into the label"):
        call(deck, "set_paragraph_style", {"id": shape, "style": "plain-shape"})
    with pytest.raises(RequestError, match="nope"):
        call(deck, "set_paragraph_style", {"id": "nope", "style": "body-text"})


def test_every_app_offers_the_same_object_style_methods():
    from claudia_server.apps.composes.methods import composes_methods
    from claudia_server.apps.computes.methods import computes_methods

    for methods in (creates_methods, computes_methods, composes_methods):
        assert {"set_object_style", "set_paragraph_style", "deviate_object_style"} <= set(methods.names())


# ------------------------------------------------------------------------------ printing (D917)
def test_a_presentation_prints_slide_sized_until_someone_sets_it_up_otherwise(deck):
    setup = call(deck, "print_setup")
    assert setup["layout"] == "slides"
    assert setup["page"]["paper"] == "slide" and setup["page"]["orientation"] == "landscape"
    assert setup["page"]["margins"] == [0, 0, 0, 0]
    handouts = {
        "layout": "handouts-6",
        "page": {
            **setup["page"],
            "paper": "a4",
            "width": 595276,
            "height": 841890,
            "orientation": "portrait",
            "margins": [36000] * 4,
        },
    }
    call(deck, "set_print_setup", {"setup": handouts}, BEN)
    assert call(deck, "print_setup", account=VERA) == handouts
    assert list(deck.log)[-1].command.summary == "set printing to 6 slides a page on A4, portrait"
    call(deck, "undo", {})  # nothing of ann's to undo; ben's step stays
    assert call(deck, "print_setup")["layout"] == "handouts-6"


@pytest.mark.parametrize(
    "setup",
    [
        {"layout": "handouts-5", "page": {"paper": "a4", "width": 595276, "height": 841890}},
        {"layout": "slides", "page": {"paper": "a4", "width": 1, "height": 841890}},
        {"layout": "slides"},
        "slides",
    ],
)
def test_a_print_setup_that_cannot_be_used_is_refused(deck, setup):
    with pytest.raises(RequestError) as caught:
        call(deck, "set_print_setup", {"setup": setup})
    assert caught.value.code in ("command_error", "bad_request")


def test_viewers_and_the_ai_do_not_change_how_a_deck_prints_or_its_language(deck):
    setup = call(deck, "print_setup")
    with pytest.raises(RequestError) as caught:
        call(deck, "set_print_setup", {"setup": setup}, VERA)
    assert caught.value.code == "forbidden"
    with pytest.raises(RequestError) as caught:
        call(deck, "set_language", {"language": "de"}, Account("ai", "editor", is_ai=True))
    assert caught.value.code == "forbidden"


def test_a_presentation_has_a_language_like_a_text(deck):
    assert call(deck, "language") == {"language": None}
    call(deck, "set_language", {"language": "EN-gb"}, BEN)
    assert call(deck, "language") == {"language": "en-GB"}
    with pytest.raises(RequestError) as caught:
        call(deck, "set_language", {"language": "english!"})
    assert caught.value.code == "command_error"


# ----------------------------------------------------------------------------- turning an object (rotation-ui)
def frame_of(doc, object_id):
    (box,) = [o for o in objects(doc) if o["id"] == object_id]
    return box["anchor"]["x"], box["anchor"]["y"], box["w"], box["h"], box["rotation"]


def test_an_object_is_turned_about_its_centre_and_stays_where_it_is(deck):
    box = add_text(deck, x=600, y=400, w=300, h=100)
    call(deck, "rotate_object", {"id": box, "rotation": 37})
    assert frame_of(deck, box) == (600, 400, 300, 100, 37)


def test_any_whole_number_of_degrees_is_read_modulo_a_whole_turn(deck):
    box = add_text(deck, x=600, y=400, w=300, h=100)
    call(deck, "rotate_object", {"id": box, "rotation": -20})
    assert frame_of(deck, box)[4] == 340
    call(deck, "rotate_object", {"id": box, "rotation": 360})
    assert frame_of(deck, box)[4] == 0


def test_a_turn_that_would_push_the_outline_off_the_slide_moves_the_object_in_the_same_step(deck):
    box = add_text(deck, x=0, y=0, w=300, h=100)
    call(deck, "rotate_object", {"id": box, "rotation": 90})
    assert frame_of(deck, box) == (0, 100, 300, 100, 90)
    call(deck, "undo")
    assert frame_of(deck, box) == (0, 0, 300, 100, 0), "one undo takes back the turn and the move"


def test_an_object_that_cannot_be_turned_to_fit_the_slide_is_refused_and_stays_as_it_was(deck):
    box = add_text(deck, x=0, y=0, w=1600, h=100)
    with pytest.raises(RequestError, match="too large to turn") as caught:
        call(deck, "rotate_object", {"id": box, "rotation": 90})
    assert caught.value.code == "command_error"
    assert frame_of(deck, box) == (0, 0, 1600, 100, 0)


def test_a_viewer_cannot_turn_an_object(deck):
    box = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "rotate_object", {"id": box, "rotation": 10}, account=VERA)
    assert caught.value.code == "forbidden"


# -- the stack (E10.33, D1741) ----------------------------------------------------------------------------------
def test_an_object_is_brought_to_the_front_and_undo_puts_it_back(deck):
    back, front = add_text(deck), add_text(deck, x=700)
    assert [o["id"] for o in objects(deck)] == [front, back]
    answer = call(deck, "restack_object", {"id": back, "place": 0})
    assert answer["revision"]
    assert [o["id"] for o in objects(deck)] == [back, front]
    assert deck.history_for("ann").undo_label == "Bring to front"
    deck.undo("ann")
    assert [o["id"] for o in objects(deck)] == [front, back]


def test_a_place_the_object_has_already_is_no_step(deck):
    back, front = add_text(deck), add_text(deck, x=700)
    before = call(deck, "slide", {"slide": "s1"})["revision"]
    assert call(deck, "restack_object", {"id": front, "place": 0})["revision"] == before
    assert [o["id"] for o in objects(deck)] == [front, back]


def test_a_place_the_stack_does_not_have_is_a_command_error(deck):
    box = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "restack_object", {"id": box, "place": 5})
    assert caught.value.code == "command_error"


def test_a_viewer_cannot_change_the_order(deck):
    back, _front = add_text(deck), add_text(deck, x=700)
    with pytest.raises(RequestError) as caught:
        call(deck, "restack_object", {"id": back, "place": 0}, account=VERA)
    assert caught.value.code == "forbidden"


# -- several objects at once (E10.34, D1745) ---------------------------------------------------------------------
def test_several_objects_move_as_one_step(deck):
    one, two = add_text(deck, x=0, y=0), add_text(deck, x=700, y=0)
    call(deck, "move_objects", {"moves": [{"id": one, "x": 100, "y": 50}, {"id": two, "x": 800, "y": 50}]})
    assert (frame_of(deck, one)[:2], frame_of(deck, two)[:2]) == ((100, 50), (800, 50))
    assert deck.history_for("ann").undo_label == "Moved 2 objects"
    deck.undo("ann")
    assert (frame_of(deck, one)[:2], frame_of(deck, two)[:2]) == ((0, 0), (700, 0))


def test_a_move_of_several_that_cannot_all_be_done_changes_nothing(deck):
    one, two = add_text(deck, x=0, y=0), add_text(deck, x=700, y=0)
    with pytest.raises(RequestError):
        call(deck, "move_objects", {"moves": [{"id": one, "x": 100, "y": 50}, {"id": two, "x": 99999, "y": 0}]})
    assert (frame_of(deck, one)[:2], frame_of(deck, two)[:2]) == ((0, 0), (700, 0))


def test_members_moved_together_keep_their_group_around_them(deck):
    """CODE-157: the members moved, and their group kept its frame, so that they lay outside it."""
    back, front = add_text(deck, x=0, y=0), add_text(deck, x=500, y=0)
    group = call(deck, "group_objects", {"ids": [back, front]})["group"]
    model = deck.model
    call(deck, "move_objects", {"moves": [{"id": back, "x": 0, "y": 300}, {"id": front, "x": 500, "y": 300}]})
    assert frame_of(deck, group)[:2] == (0, 300), "the group lies where its members went"
    assert {model.get_object(m).anchor.y for m in (back, front)} == {0}, "in the group's plane, they did not move"
    deck.undo("ann")
    assert frame_of(deck, group)[:2] == (0, 0)


@pytest.mark.parametrize("moves", [[], ["o1"], [{"x": 1, "y": 1}]])
def test_a_move_of_several_needs_an_id_and_a_place_for_each(deck, moves):
    with pytest.raises(RequestError) as caught:
        call(deck, "move_objects", {"moves": moves})
    assert caught.value.code == "bad_request"


def test_several_objects_are_removed_as_one_step_and_come_back_in_their_order(deck):
    back, middle, front = add_text(deck), add_text(deck, x=400), add_text(deck, x=800)
    call(deck, "remove_objects", {"ids": [front, back]})
    assert [o["id"] for o in objects(deck)] == [middle]
    assert deck.history_for("ann").undo_label == "Removed 2 objects"
    deck.undo("ann")
    assert [o["id"] for o in objects(deck)] == [front, middle, back]


def test_several_objects_are_brought_to_the_front_together(deck):
    back, middle, front = add_text(deck), add_text(deck, x=400), add_text(deck, x=800)
    call(deck, "restack_objects", {"ids": [back, middle], "to": "front"})
    assert [o["id"] for o in objects(deck)] == [middle, back, front]
    assert deck.history_for("ann").undo_label == "Brought 2 objects to the front"


def test_several_objects_that_lie_there_already_are_no_step(deck):
    _back, middle, front = add_text(deck), add_text(deck, x=400), add_text(deck, x=800)
    before = call(deck, "slide", {"slide": "s1"})["revision"]
    assert call(deck, "restack_objects", {"ids": [front, middle], "to": "front"})["revision"] == before


def test_a_viewer_cannot_move_remove_or_arrange_several(deck):
    one, two = add_text(deck), add_text(deck, x=700)
    for method, params in (
        ("move_objects", {"moves": [{"id": one, "x": 5, "y": 5}]}),
        ("remove_objects", {"ids": [one, two]}),
        ("restack_objects", {"ids": [one], "to": "front"}),
    ):
        with pytest.raises(RequestError) as caught:
            call(deck, method, params, account=VERA)
        assert caught.value.code == "forbidden"


# -- aligning the objects of a selection (E10.37, D2501) ----------------------------------------------------------
@pytest.mark.must_not_break("E10.37")
def test_objects_aligned_are_one_step_named_for_the_alignment_and_undone_together(deck):
    """The key risk of E10.37: an alignment that is several steps, or that undo does not take back whole."""
    heat, rail, solar = add_text(deck, x=100, y=200), add_text(deck, x=400, y=260), add_text(deck, x=700, y=230)
    moves = [{"id": rail, "x": 400, "y": 200}, {"id": solar, "x": 700, "y": 200}]
    call(deck, "align_objects", {"moves": moves, "edge": "top"})
    assert [frame_of(deck, o)[1] for o in (heat, rail, solar)] == [200, 200, 200]
    assert deck.history_for("ann").undo_label == "Aligned 2 objects at the top"
    deck.undo("ann")
    assert [frame_of(deck, o)[1] for o in (heat, rail, solar)] == [200, 260, 230]


def test_an_alignment_touching_an_object_a_colleague_holds_moves_nothing_and_names_her(deck):
    """D2501: refused whole, not carried out for the others."""
    rail, solar = add_text(deck, x=400, y=260), add_text(deck, x=700, y=230)
    call(deck, "lock", {"regions": [{"kind": "objects", "holder": "s1", "ids": [solar]}]}, account=BEN)
    moves = [{"id": rail, "x": 400, "y": 200}, {"id": solar, "x": 700, "y": 200}]
    with pytest.raises(RequestError) as caught:
        call(deck, "align_objects", {"moves": moves, "edge": "top"})
    assert caught.value.code == "locked"
    assert "ben" in str(caught.value)
    assert (frame_of(deck, rail)[1], frame_of(deck, solar)[1]) == (260, 230)


@pytest.mark.parametrize("edge", ["", "up", None])
def test_an_alignment_names_one_of_the_six_edges(deck, edge):
    rail = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "align_objects", {"moves": [{"id": rail, "x": 0, "y": 0}], "edge": edge})
    assert caught.value.code == "bad_request"


def test_a_viewer_cannot_align(deck):
    rail = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "align_objects", {"moves": [{"id": rail, "x": 0, "y": 0}], "edge": "left"}, account=VERA)
    assert caught.value.code == "forbidden"


# -- distributing the objects of a selection (E10.37, D2503) ----------------------------------------------------------
@pytest.mark.must_not_break("E10.37")
def test_objects_distributed_are_one_step_named_for_the_distribution_and_undone_together(deck):
    a, b, c = add_text(deck, x=100, y=200), add_text(deck, x=350, y=300), add_text(deck, x=700, y=100)
    call(deck, "distribute_objects", {"moves": [{"id": b, "x": 400, "y": 300}], "axis": "across"})
    assert [frame_of(deck, o)[0] for o in (a, b, c)] == [100, 400, 700]
    assert deck.history_for("ann").undo_label == "Distributed 1 object across, evenly"
    moves = [{"id": b, "x": 320, "y": 300}, {"id": c, "x": 540, "y": 100}]
    call(deck, "distribute_objects", {"moves": moves, "axis": "across", "gap": 20})
    assert deck.history_for("ann").undo_label == "Distributed 2 objects across, 20 apart"
    deck.undo("ann")
    assert [frame_of(deck, o)[0] for o in (a, b, c)] == [100, 400, 700]


def test_a_distribution_touching_an_object_a_colleague_holds_moves_nothing(deck):
    """D2501, as for aligning."""
    b, c = add_text(deck, x=350, y=300), add_text(deck, x=700, y=100)
    call(deck, "lock", {"regions": [{"kind": "objects", "holder": "s1", "ids": [c]}]}, account=BEN)
    moves = [{"id": b, "x": 320, "y": 300}, {"id": c, "x": 540, "y": 100}]
    with pytest.raises(RequestError) as caught:
        call(deck, "distribute_objects", {"moves": moves, "axis": "down", "gap": 0})
    assert caught.value.code == "locked"
    assert "ben" in str(caught.value)
    assert (frame_of(deck, b)[0], frame_of(deck, c)[0]) == (350, 700)


@pytest.mark.parametrize(("axis", "gap"), [("", None), ("sideways", None), ("across", -1)])
def test_a_distribution_names_across_or_down_and_a_gap_of_zero_or_more(deck, axis, gap):
    b = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "distribute_objects", {"moves": [{"id": b, "x": 0, "y": 0}], "axis": axis, "gap": gap})
    assert caught.value.code == "bad_request"


def test_a_viewer_cannot_distribute(deck):
    b = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "distribute_objects", {"moves": [{"id": b, "x": 0, "y": 0}], "axis": "down"}, account=VERA)
    assert caught.value.code == "forbidden"


# -- same width, height or size (E10.37, D2504) ----------------------------------------------------------------------
@pytest.mark.must_not_break("E10.37")
def test_objects_sized_alike_are_one_step_named_for_it_and_undone_together(deck):
    a, b = add_text(deck, x=100, y=100, w=400, h=100), add_text(deck, x=600, y=100, w=100, h=300)
    call(deck, "size_objects", {"sizes": [{"id": a, "w": 100, "h": 100}], "measure": "width"})
    assert frame_of(deck, a)[:4] == (100, 100, 100, 100), "the top-left corner stays"
    assert deck.history_for("ann").undo_label == "Made 1 object the same width"
    call(
        deck,
        "size_objects",
        {"sizes": [{"id": a, "w": 100, "h": 300}, {"id": b, "w": 100, "h": 300}], "measure": "size"},
    )
    assert deck.history_for("ann").undo_label == "Made 2 objects the same size"
    deck.undo("ann")
    deck.undo("ann")
    assert frame_of(deck, a)[:4] == (100, 100, 400, 100)


def test_members_of_a_group_sized_alike_refit_their_group_in_the_same_step(deck):
    back, front = add_text(deck, x=100, y=100, w=200, h=100), add_text(deck, x=400, y=100, w=100, h=100)
    group = call(deck, "group_objects", {"ids": [back, front]})["group"]
    call(deck, "size_objects", {"sizes": [{"id": front, "w": 200, "h": 100}], "measure": "width"})
    assert frame_of(deck, front)[2:4] == (200, 100)
    assert frame_of(deck, group)[2] == 500, "the group grows to the right around the wider member"
    deck.undo("ann")
    assert frame_of(deck, group)[2] == 400


def test_a_group_sized_alike_scales_with_its_members(deck):
    back, front = add_text(deck, x=100, y=100, w=200, h=100), add_text(deck, x=400, y=100, w=100, h=100)
    group = call(deck, "group_objects", {"ids": [back, front]})["group"]
    other = add_text(deck, x=100, y=500, w=800, h=200)
    call(deck, "size_objects", {"sizes": [{"id": group, "w": 800, "h": 200}], "measure": "size"})
    assert frame_of(deck, group)[2:4] == (800, 200)
    assert frame_of(deck, back)[2:4] == (400, 200), "its members scale with it (D1746)"
    assert frame_of(deck, other)[2:4] == (800, 200)


def test_a_picture_sized_out_of_its_proportions_is_refused_and_nothing_changes(deck):
    text, picture = add_text(deck, w=400, h=100), add_image(deck)
    with pytest.raises(RequestError):
        call(
            deck,
            "size_objects",
            {"sizes": [{"id": text, "w": 100, "h": 100}, {"id": picture, "w": 100, "h": 200}], "measure": "size"},
        )
    assert frame_of(deck, text)[2:4] == (400, 100)


def test_sizing_alike_touching_an_object_a_colleague_holds_changes_nothing(deck):
    """D2501, as for aligning."""
    a, b = add_text(deck, w=400, h=100), add_text(deck, w=100, h=300)
    call(deck, "lock", {"regions": [{"kind": "objects", "holder": "s1", "ids": [b]}]}, account=BEN)
    with pytest.raises(RequestError) as caught:
        call(
            deck,
            "size_objects",
            {"sizes": [{"id": a, "w": 100, "h": 100}, {"id": b, "w": 100, "h": 100}], "measure": "size"},
        )
    assert caught.value.code == "locked"
    assert "ben" in str(caught.value)
    assert frame_of(deck, a)[2:4] == (400, 100)


@pytest.mark.parametrize(("measure", "w"), [("", 100), ("area", 100), ("width", 0)])
def test_sizing_alike_names_a_measure_and_a_size_of_one_or_more(deck, measure, w):
    a = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "size_objects", {"sizes": [{"id": a, "w": w, "h": 100}], "measure": measure})
    assert caught.value.code == "bad_request"


def test_a_viewer_cannot_size_alike(deck):
    a = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "size_objects", {"sizes": [{"id": a, "w": 100, "h": 100}], "measure": "width"}, account=VERA)
    assert caught.value.code == "forbidden"


# -- stack, dock, swap, fill and stretch (E10.37, D2505–D2508) -------------------------------------------------------
@pytest.mark.must_not_break("E10.37")
def test_stacked_docked_and_swapped_objects_are_one_step_each_named_for_it(deck):
    heat, rail, solar = add_text(deck, x=100, y=200), add_text(deck, x=400, y=260), add_text(deck, x=700, y=230)
    call(
        deck,
        "stack_objects",
        {
            "moves": [
                {"id": solar, "x": 0, "y": 230},
                {"id": heat, "x": 200, "y": 200},
                {"id": rail, "x": 400, "y": 260},
            ],
            "axis": "across",
        },
    )
    assert [frame_of(deck, o)[0] for o in (heat, rail, solar)] == [200, 400, 0]
    # the whole row is sent, the anchor staying where it is: the step is named for every object in it
    assert deck.history_for("ann").undo_label == "Stacked 3 objects across"
    call(deck, "dock_objects", {"moves": [{"id": solar, "x": 400, "y": 110}], "axis": "down"})
    assert deck.history_for("ann").undo_label == "Docked 1 object down"
    call(deck, "swap_objects", {"moves": [{"id": heat, "x": 400, "y": 260}, {"id": rail, "x": 200, "y": 200}]})
    assert deck.history_for("ann").undo_label == "Swapped 2 objects"
    assert frame_of(deck, heat)[:2] == (400, 260)
    for _ in range(3):
        deck.undo("ann")
    assert [frame_of(deck, o)[:2] for o in (heat, rail, solar)] == [(100, 200), (400, 260), (700, 230)]


def test_a_stack_whose_staying_object_somebody_else_holds_is_refused_whole(deck):
    heat, rail = add_text(deck, x=100, y=200), add_text(deck, x=400, y=260)
    call(deck, "lock", {"regions": [{"kind": "objects", "holder": "s1", "ids": [rail]}]}, account=BEN)
    row = [{"id": heat, "x": 200, "y": 200}, {"id": rail, "x": 400, "y": 260}]
    with pytest.raises(RequestError) as caught:
        call(deck, "stack_objects", {"moves": row, "axis": "across"})
    assert caught.value.code == "locked"
    assert frame_of(deck, heat)[:2] == (100, 200)


def test_a_swap_names_two_objects(deck):
    a, b, c = add_text(deck), add_text(deck), add_text(deck)
    moves = [{"id": o, "x": 0, "y": 0} for o in (a, b, c)]
    with pytest.raises(RequestError) as caught:
        call(deck, "swap_objects", {"moves": moves})
    assert caught.value.code == "bad_request"


@pytest.mark.must_not_break("E10.37")
def test_objects_filled_or_stretched_take_their_new_frames_in_one_step(deck):
    heat, solar = add_text(deck, x=100, y=200, w=200, h=150), add_text(deck, x=700, y=230, w=200, h=150)
    frames = [
        {"id": heat, "x": 100, "y": 200, "w": 300, "h": 150},
        {"id": solar, "x": 600, "y": 230, "w": 300, "h": 150},
    ]
    call(deck, "fill_objects", {"frames": frames, "axis": "across"})
    assert frame_of(deck, heat)[:4] == (100, 200, 300, 150)
    assert frame_of(deck, solar)[:4] == (600, 230, 300, 150), "the left edge moved, the right edge kept"
    assert deck.history_for("ann").undo_label == "Filled 2 objects across"
    call(deck, "stretch_objects", {"frames": [{"id": heat, "x": 100, "y": 200, "w": 500, "h": 150}], "axis": "across"})
    assert deck.history_for("ann").undo_label == "Stretched 1 object across"
    deck.undo("ann")
    deck.undo("ann")
    assert frame_of(deck, solar)[:4] == (700, 230, 200, 150)


def test_a_group_filled_scales_from_its_new_corner_and_a_member_refits_its_group(deck):
    back, front = add_text(deck, x=100, y=100, w=200, h=100), add_text(deck, x=400, y=100, w=100, h=100)
    group = call(deck, "group_objects", {"ids": [back, front]})["group"]
    call(deck, "fill_objects", {"frames": [{"id": group, "x": 50, "y": 100, "w": 450, "h": 100}], "axis": "across"})
    assert frame_of(deck, group)[:4] == (50, 100, 450, 100)
    assert frame_of(deck, back)[2] == 225, "its members scale with it (D1746)"
    deck.undo("ann")
    x, y = frame_of(deck, front)[:2]  # a member's place, in its group's plane
    call(deck, "fill_objects", {"frames": [{"id": front, "x": x, "y": y, "w": 200, "h": 100}], "axis": "across"})
    assert frame_of(deck, group)[2] == 500, "the group grows around the wider member"


def test_a_fill_touching_an_object_a_colleague_holds_changes_nothing(deck):
    """D2501, as for aligning."""
    a, b = add_text(deck, x=100, y=100, w=100, h=100), add_text(deck, x=500, y=100, w=100, h=100)
    call(deck, "lock", {"regions": [{"kind": "objects", "holder": "s1", "ids": [b]}]}, account=BEN)
    frames = [{"id": a, "x": 100, "y": 100, "w": 200, "h": 100}, {"id": b, "x": 300, "y": 100, "w": 300, "h": 100}]
    with pytest.raises(RequestError) as caught:
        call(deck, "fill_objects", {"frames": frames, "axis": "across"})
    assert caught.value.code == "locked"
    assert frame_of(deck, a)[2] == 100


@pytest.mark.parametrize(
    ("method", "words"),
    [
        ("stack_objects", {"axis": "sideways"}),
        ("dock_objects", {"axis": ""}),
        ("fill_objects", {"axis": "up"}),
        ("stretch_objects", {"axis": "across", "frames": [{"id": "x", "x": 0, "y": 0, "w": 0, "h": 10}]}),
        ("fill_objects", {"axis": "across", "frames": [{"id": "x", "w": 10, "h": 10}]}),
    ],
)
def test_a_step_names_across_or_down_and_whole_frames(deck, method, words):
    a = add_text(deck)
    if method in ("fill_objects", "stretch_objects"):
        params = {"frames": [{"id": a, "x": 0, "y": 0, "w": 10, "h": 10}], **words}
    else:
        params = {"moves": [{"id": a, "x": 0, "y": 0}], **words}
    with pytest.raises(RequestError) as caught:
        call(deck, method, params)
    assert caught.value.code == "bad_request"


@pytest.mark.parametrize("method", ["stack_objects", "dock_objects", "swap_objects", "fill_objects", "stretch_objects"])
def test_a_viewer_cannot_stack_dock_swap_fill_or_stretch(deck, method):
    a = add_text(deck)
    if method in ("fill_objects", "stretch_objects"):
        params = {"frames": [{"id": a, "x": 0, "y": 0, "w": 10, "h": 10}], "axis": "across"}
    else:
        params = {"moves": [{"id": a, "x": 0, "y": 0}], "axis": "across"}
        if method == "swap_objects":
            params = {"moves": [{"id": a, "x": 0, "y": 0}, {"id": a, "x": 0, "y": 0}]}
    with pytest.raises(RequestError) as caught:
        call(deck, method, params, account=VERA)
    assert caught.value.code == "forbidden"


# -- groups (E10.34, D1746, D1747) -------------------------------------------------------------------------------
def test_objects_are_grouped_with_a_free_name_and_ungrouped_in_one_step_each(deck):
    back, front = add_text(deck, x=0, y=0), add_text(deck, x=500, y=0)
    answer = call(deck, "group_objects", {"ids": [back, front]})
    group = answer["group"]
    listed = objects(deck)
    assert [o["id"] for o in listed] == [group, front, back], "a slide is sent with what its groups hold (D1746)"
    assert [o["anchor"]["kind"] for o in listed] == ["slide", "group", "group"]
    assert deck.model.get_object(group).body.name == "Group 1"
    assert deck.history_for("ann").undo_label == "Group"
    call(deck, "ungroup_object", {"id": group})
    assert [o["id"] for o in objects(deck)] == [front, back]
    assert deck.history_for("ann").undo_label == "Ungroup"


def test_a_row_dropped_on_another_makes_a_group_or_joins_one_in_one_step(deck):
    back, middle, front = (add_text(deck, x=100 * n, y=0) for n in (1, 2, 3))
    made = call(deck, "drop_object", {"id": back, "on": front})
    assert made["group"] and made["joined"] is None
    assert deck.model.get_object(made["group"]).body.name == "Group 1"
    assert [o.id for o in deck.model.objects_on(made["group"])] == [front, back]
    joined = call(deck, "drop_object", {"id": middle, "on": made["group"]})
    assert joined == {"revision": joined["revision"], "group": None, "joined": made["group"]}
    assert [o.id for o in deck.model.objects_on(made["group"])] == [front, back, middle]
    assert deck.history_for("ann").undo_label == "Change group"


def test_a_member_taken_out_and_the_group_that_goes(deck):
    back, middle, front = (add_text(deck, x=100 * n, y=0) for n in (1, 2, 3))
    group = call(deck, "group_objects", {"ids": [back, middle, front]})["group"]
    assert call(deck, "take_out_object", {"id": back})["gone"] is None
    assert [o.id for o in deck.model.objects_on("s1")] == [group, back]
    assert call(deck, "take_out_object", {"id": middle})["gone"] == group
    assert [o.id for o in deck.model.objects_on("s1")] == [front, middle, back]


def test_a_viewer_cannot_drop_or_take_out(deck):
    back, front = add_text(deck), add_text(deck, x=300)
    for method, params in (("drop_object", {"id": back, "on": front}), ("take_out_object", {"id": back})):
        with pytest.raises(RequestError) as caught:
            call(deck, method, params, account=VERA)
        assert caught.value.code == "forbidden"


def test_one_object_is_no_group(deck):
    box = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "group_objects", {"ids": [box]})
    assert caught.value.code == "command_error"


def test_only_a_group_is_ungrouped(deck):
    box = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "ungroup_object", {"id": box})
    assert caught.value.code == "command_error"


def test_a_viewer_cannot_group_or_ungroup(deck):
    one, two = add_text(deck), add_text(deck, x=700)
    for method, params in (("group_objects", {"ids": [one, two]}), ("ungroup_object", {"id": one})):
        with pytest.raises(RequestError) as caught:
            call(deck, method, params, account=VERA)
        assert caught.value.code == "forbidden"


# -- cut, copy and paste of any object (E10.34, D1751) ------------------------------------------------------------
def _tree(doc, object_id):
    """What a client copies: the object as it was sent, and what it holds (members in walk order)."""
    model = doc.model
    return {
        "object": model.get_object(object_id).to_data(),
        "members": [model.get_object(m).to_data() for m in model.walk(object_id)],
    }


def test_a_copied_group_is_pasted_whole_in_front_with_free_generic_names(deck):
    back, front = add_text(deck, x=0, y=0), add_text(deck, x=500, y=0)
    group = call(deck, "group_objects", {"ids": [back, front]})["group"]
    other = add_text(deck, x=900)
    answer = call(deck, "paste_objects", {"objects": [_tree(deck, group)], "holder": "s1"})
    (pasted,) = answer["objects"]
    model = deck.model
    assert pasted != group and model.is_group(pasted)
    assert [o.id for o in model.objects_on("s1")] == [pasted, other, group], "in front of everything"
    members = model.stack_of(pasted)
    assert len(members) == 2 and not set(members) & {back, front}
    names = {model.get_object(i).body.name for i in (pasted, *members)}
    assert "Group 2" in names and not names & {model.get_object(i).body.name for i in (group, back, front)}
    for member in members:
        assert model.get_object(member).body.paragraph.id == member
    assert deck.history_for("ann").undo_label == "Paste"
    deck.undo("ann")
    assert [o.id for o in model.objects_on("s1")] == [other, group]


def test_several_copied_objects_are_pasted_in_their_order(deck):
    back, front = add_text(deck, x=0, y=0), add_text(deck, x=500, y=0)
    answer = call(deck, "paste_objects", {"objects": [_tree(deck, front), _tree(deck, back)], "holder": "s1"})
    first, second = answer["objects"]
    assert [o.id for o in deck.model.objects_on("s1")][:2] == [first, second]


def test_each_pasted_object_gets_a_name_of_its_own_kind(deck):
    back, front = add_text(deck, x=0, y=0), add_text(deck, x=500, y=0)
    group = call(deck, "group_objects", {"ids": [back, front]})["group"]
    lone = add_text(deck, x=900)
    answer = call(deck, "paste_objects", {"objects": [_tree(deck, group), _tree(deck, lone)], "holder": "s1"})
    pasted_group, pasted_lone = answer["objects"]
    model = deck.model
    assert model.get_object(pasted_group).body.name.startswith("Group")
    assert not model.get_object(pasted_lone).body.name.startswith("Group")


def test_rows_of_the_objects_list_are_put_in_order_and_a_held_one_keeps_its_place(deck):
    back, middle, front = (add_text(deck, x=100 * n, y=100) for n in (1, 2, 3))
    deck.lock("ben", deck.model.selection_of(middle), 30)
    call(deck, "reorder_objects", {"ids": [back, front, middle]})
    assert [o.id for o in deck.model.objects_on("s1")] == [back, middle, front]
    assert deck.history_for("ann").undo_label == "Changed the order of 2 objects"


def test_rows_already_in_order_are_no_step(deck):
    back, front = add_text(deck), add_text(deck, x=300)
    revision = call(deck, "reorder_objects", {"ids": [front, back]})["revision"]
    assert revision == str(deck.revision) and deck.history_for("ann").undo_label != "Changed the order of 2 objects"


def test_a_viewer_cannot_reorder(deck):
    back, front = add_text(deck), add_text(deck, x=300)
    with pytest.raises(RequestError) as caught:
        call(deck, "reorder_objects", {"ids": [back, front]}, account=VERA)
    assert caught.value.code == "forbidden"


def _corner(doc, object_id):
    anchor = doc.model.get_object(object_id).anchor
    return anchor.x, anchor.y


def test_a_paste_over_its_original_is_shifted_one_grid_step_each_time(deck):
    box = add_text(deck, x=100, y=100)
    first = call(deck, "paste_objects", {"objects": [_tree(deck, box)], "holder": "s1"})["objects"][0]
    second = call(deck, "paste_objects", {"objects": [_tree(deck, box)], "holder": "s1"})["objects"][0]
    assert _corner(deck, first) == (150, 150)
    assert _corner(deck, second) == (200, 200)


def test_a_paste_where_nothing_lies_keeps_its_place(deck):
    box = add_text(deck, x=100, y=100)
    copied = _tree(deck, box)
    call(deck, "remove_object", {"id": box})
    pasted = call(deck, "paste_objects", {"objects": [copied], "holder": "s1"})["objects"][0]
    assert _corner(deck, pasted) == (100, 100)


def test_a_shifted_paste_stays_on_the_slide(deck):
    box = add_text(deck, x=1200, y=780)  # 400 by 120: it touches the right and the bottom edge
    pasted = call(deck, "paste_objects", {"objects": [_tree(deck, box)], "holder": "s1"})["objects"][0]
    assert _corner(deck, pasted) == (1200, 780)


@pytest.mark.parametrize("objects", [[], ["o1"], [{"object": {}}]])
def test_a_paste_needs_objects_as_they_were_sent(deck, objects):
    with pytest.raises(RequestError) as caught:
        call(deck, "paste_objects", {"objects": objects, "holder": "s1"})
    assert caught.value.code in ("bad_request", "command_error")


def test_a_viewer_cannot_paste(deck):
    box = add_text(deck)
    with pytest.raises(RequestError) as caught:
        call(deck, "paste_objects", {"objects": [_tree(deck, box)], "holder": "s1"}, account=VERA)
    assert caught.value.code == "forbidden"
