"""How far a turned object reaches, in whole units and without a floating-point sine (D910, rotation-ui).

A slide keeps its objects on the slide (E10.1). An object that is turned reaches further than its frame, so the
rule has to look at its turned outline; and because every server must reach the same verdict about the same
document, the arithmetic is integer, from a table, never ``math.sin``.
"""

import math
from dataclasses import replace

import pytest

from claudia_core import (
    SINE_MILLIONTHS,
    FrameChange,
    ObjectBody,
    SlideAnchor,
    VisualObject,
    frame_changed,
    nudge_into,
    turned_extent,
)


def test_the_sine_table_holds_one_entry_per_degree_from_0_to_90():
    assert len(SINE_MILLIONTHS) == 91
    assert SINE_MILLIONTHS[0] == 0
    assert SINE_MILLIONTHS[30] == 500_000
    assert SINE_MILLIONTHS[90] == 1_000_000


def test_the_sine_table_agrees_with_the_real_sine_to_a_millionth():
    for degrees, millionths in enumerate(SINE_MILLIONTHS):
        assert abs(millionths - math.sin(math.radians(degrees)) * 1_000_000) <= 0.5


@pytest.mark.parametrize(
    ("w", "h", "rotation", "extent"),
    [
        (300, 100, 0, (300, 100)),
        (300, 100, 90, (100, 300)),
        (300, 100, 180, (300, 100)),
        (300, 100, 270, (100, 300)),
        (100, 100, 45, (142, 142)),  # 141.42, rounded up: the outline never reaches further than this says
        (300, 100, 30, (310, 237)),  # 309.8 and 236.6, rounded up
    ],
)
def test_the_extent_of_a_turned_frame(w, h, rotation, extent):
    assert turned_extent(w, h, rotation) == extent


def test_a_turn_is_read_modulo_a_whole_turn():
    assert turned_extent(300, 100, 360) == (300, 100)
    assert turned_extent(300, 100, 450) == turned_extent(300, 100, 90)
    assert turned_extent(300, 100, -90) == turned_extent(300, 100, 270)


def test_a_turn_and_its_mirror_reach_the_same_distance():
    assert turned_extent(300, 100, 20) == turned_extent(300, 100, 340)
    assert turned_extent(300, 100, 20) == turned_extent(300, 100, 160)


def test_an_object_that_fits_after_its_turn_stays_where_it_is():
    assert nudge_into(600, 400, 300, 100, 90, 1600, 900) == (600, 400)


def test_a_turn_that_would_push_the_outline_off_the_slide_nudges_the_object_inward():
    # turned upright, 300 x 100 at the top left is 100 wide and 300 tall around the same centre: 100 above the slide
    assert nudge_into(0, 0, 300, 100, 90, 1600, 900) == (0, 100)
    assert nudge_into(1300, 800, 300, 100, 90, 1600, 900) == (1300, 700)


def test_an_object_is_moved_no_further_than_it_must_be():
    # at 45 degrees 300 x 100 reaches 283 x 283: only the right edge is in the way
    assert nudge_into(1500, 100, 300, 100, 45, 1600, 900) == (1308, 100)


def test_the_frame_of_a_turned_object_may_lie_outside_the_slide_while_its_outline_does_not():
    x, _ = nudge_into(-150, 400, 400, 100, 90, 1600, 900)
    assert x == -150  # an outline 100 wide around the centre x = 50 is on the slide


def test_an_object_that_cannot_fit_turned_is_refused():
    assert nudge_into(0, 0, 1600, 100, 90, 1600, 900) is None  # a bar 1600 long, upright, is taller than the slide


# -- what a person changed of a frame (D1720) --------------------------------------------------------------------------


class _Anchor:
    """An anchor of an app the kernel does not know: all of its data is its place."""

    def __init__(self, **data: object) -> None:
        self.kind = "other"
        self.data = data

    @property
    def holder(self) -> str:
        return "h"

    def to_data(self) -> dict:
        return {"kind": self.kind, **self.data}


def _on_slide(x: int = 10, y: int = 20, w: int = 300, h: int = 100, rotation: int = 0, **body) -> VisualObject:
    return VisualObject(ObjectBody("o1", "text", w, h, "plain-box", rotation=rotation, **body), SlideAnchor("s1", x, y))


@pytest.mark.parametrize(
    ("after", "change"),
    [
        (_on_slide(), FrameChange(moved=False, resized=False, turned=False)),
        (_on_slide(name="Box", description="a box"), FrameChange(moved=False, resized=False, turned=False)),
        (_on_slide(x=11), FrameChange(moved=True, resized=False, turned=False)),
        (_on_slide(h=101), FrameChange(moved=False, resized=True, turned=False)),
        (_on_slide(rotation=30), FrameChange(moved=False, resized=False, turned=True)),
    ],
    ids=["nothing", "name-and-description", "moved", "resized", "turned"],
)
def test_a_frame_is_changed_by_its_place_its_size_and_its_turn_only(after, change):
    assert frame_changed(_on_slide(), after) == change
    assert frame_changed(_on_slide(), after).any is (change != FrameChange(False, False, False))


def test_an_object_put_on_another_slide_is_moved():
    before = _on_slide()
    assert frame_changed(before, replace(before, anchor=SlideAnchor("s2", 10, 20))).moved


def test_in_a_text_only_dx_and_dy_are_the_place():
    """A paragraph anchor's plain data (composes): the paragraph, the character, the wrapping are not the place."""
    body = ObjectBody("o1", "text", 300, 100, "plain-box")

    def at(**data: object) -> VisualObject:
        anchor = _Anchor(**{"holder": "b1", "offset": 4, "dx": 5, "dy": 6, **data})
        anchor.kind = "paragraph"
        return VisualObject(body, anchor)

    assert not frame_changed(at(), at(holder="b2", offset=9, wrap="around", gap=12)).moved
    assert frame_changed(at(), at(dy=7)).moved


def test_on_a_sheet_the_cell_is_the_place():
    """A cell anchor's plain data (computes)."""
    body = ObjectBody("o1", "image", 300, 100, "plain-image")

    def at(**data: object) -> VisualObject:
        anchor = _Anchor(**{"holder": "s1", "row": 2, "col": 3, **data})
        anchor.kind = "cell"
        return VisualObject(body, anchor)

    assert not frame_changed(at(), at()).moved
    assert frame_changed(at(), at(col=4)).moved
    assert frame_changed(at(), at(holder="s2")).moved


def test_an_anchor_the_kernel_does_not_know_is_moved_by_any_of_its_data():
    body = ObjectBody("o1", "text", 300, 100, "plain-box")
    before = VisualObject(body, _Anchor(a=1))
    assert not frame_changed(before, VisualObject(body, _Anchor(a=1))).moved
    assert frame_changed(before, VisualObject(body, _Anchor(a=2))).moved
