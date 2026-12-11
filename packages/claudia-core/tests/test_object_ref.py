"""An object body points at its definition with one field, ``ref``, whose table the kind names (D1201's lesson: a new
kind of object must not need a new field). Bodies written with one field per kind are refused (D1753)."""

import pytest

from claudia_core import ObjectBody, RetiredSchema, paragraph_for
from claudia_core.commands import core_commands
from claudia_core.testing import body_before_ref

POINTERS = ("shape", "image", "chart", "container", "table")


def body(kind: str, ref: str | None = "x1") -> ObjectBody:
    return ObjectBody("o1", kind, 100, 40, "plain-image", ref=ref)


@pytest.mark.parametrize("kind", POINTERS)
def test_the_kind_says_which_pointer_the_ref_is_and_every_other_pointer_reads_nothing(kind):
    one = body(kind)
    assert getattr(one, kind) == "x1"
    assert [getattr(one, other) for other in POINTERS if other != kind] == [None] * 4


def test_a_text_box_points_at_nothing():
    box = ObjectBody("t1", "text", 100, 40, "body-text", paragraph_for("t1", "body-text", "hi"))
    assert box.ref is None and [getattr(box, name) for name in POINTERS] == [None] * 5


def test_the_plain_data_has_one_pointer_and_none_of_the_old_ones():
    data = body("table").to_data()
    assert data["ref"] == "x1" and not set(POINTERS) & set(data)
    assert ObjectBody.from_data(data) == body("table")


def legacy(kind: str, **more) -> dict:
    return {**body_before_ref(body(kind).to_data()), **more}


@pytest.mark.parametrize("kind", ("shape", "image", "table"))
def test_a_body_written_with_a_field_for_each_kind_is_refused(kind):
    """Old files are not read before the first stable release (D1753): an old form is refused, never guessed at."""
    with pytest.raises(ValueError, match="exactly these fields"):
        ObjectBody.from_data(legacy(kind))


def test_a_body_with_a_field_nobody_knows_is_refused():
    with pytest.raises(ValueError, match="exactly these fields"):
        ObjectBody.from_data({**body("table").to_data(), "colour": "red"})


@pytest.mark.parametrize(("kind", "schema"), [("core.AddObject", 6), ("core.AddObject", 1), ("core.MoveObject", 1)])
def test_a_step_written_when_places_counted_from_the_back_is_refused(kind, schema):
    """A place in the stack counted from the back before D1740; read now it would put the object elsewhere, so a log
    written then is refused (D1753) instead of misread."""
    stored = {"body": body("table").to_data(), "anchor": {"holder": "s1"}, "at": 0, "id": "o1"}
    with pytest.raises(RetiredSchema, match="counts the places of objects in a stack from the back"):
        core_commands.decode({"k": kind, "s": schema, "d": stored})
