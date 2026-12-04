"""Where a drawing of a kept OpenDocument file is, as its file says it, and what is written when it is turned or made
another size in claudia but not moved (D1724): it turns about the centre it has in the file, in the file's own
coordinates."""

from __future__ import annotations

import pytest
from lxml import etree

from claudia_odf_io import NS, OwnBox, own_box, place_on, transform_of, turned_box, turned_in_place

_DECLARED = f'xmlns:draw="{NS["draw"]}" xmlns:svg="{NS["svg"]}"'


def frame(attributes: str) -> etree._Element:
    return etree.fromstring(f"<draw:frame {_DECLARED} {attributes}/>")


def _said(element: etree._Element, name: str) -> str | None:
    prefix, local = name.split(":")
    return element.get(f"{{{NS[prefix]}}}{local}")


def test_an_upright_frame_is_where_its_attributes_say():
    box = own_box(frame('svg:x="1in" svg:y="2cm" svg:width="30mm" svg:height="1cm"'))
    assert (box.x, box.y, box.w, box.h, box.angle) == pytest.approx((2.54, 2.0, 3.0, 1.0, 0.0))


def test_a_turned_frame_is_at_the_corner_its_transform_gives_the_unturned_frame():
    transform = transform_of(30, (2.0, 1.0, 4.0, 2.0))
    box = own_box(frame(f'svg:width="4cm" svg:height="2cm" draw:transform="{transform}"'))
    assert (box.x, box.y, box.w, box.h, box.angle) == pytest.approx((2.0, 1.0, 4.0, 2.0, 30.0), abs=1e-4)
    assert box.degrees == 30


@pytest.mark.parametrize(
    "attributes",
    [
        'svg:width="4cm" svg:height="2cm" draw:transform="scale (2 2)"',
        'svg:x="1cm" svg:width="4cm" svg:height="2cm" draw:transform="rotate (0.5) translate (1cm 1cm)"',
        'svg:width="4cm" draw:transform="rotate (0.5) translate (1cm 1cm)"',
    ],
    ids=["no-rotation", "beside-a-place", "no-height"],
)
def test_a_transform_that_is_no_rotation_the_model_holds_has_no_angle(attributes):
    assert own_box(frame(attributes)).angle is None
    assert own_box(frame(attributes)).degrees == 0


def test_a_frame_that_says_nothing_of_its_place_has_none():
    assert own_box(frame("")) == OwnBox(None, None, None, None, 0.0)


def test_a_turn_alone_turns_a_frame_about_the_centre_it_has_in_the_file():
    original = frame('svg:x="2cm" svg:y="1cm" svg:width="4cm" svg:height="2cm"')
    attributes, taken = turned_in_place(original, 30)
    assert taken == ("svg:x", "svg:y") and set(attributes) == {"draw:transform"}
    turned = turned_box(attributes["draw:transform"], 4.0, 2.0)
    assert turned == pytest.approx((30.0, 2.0, 1.0), abs=1e-4)


def test_turned_back_upright_it_stands_on_its_unturned_frame_and_a_new_size_keeps_the_corner():
    transform = transform_of(20, (2.0, 1.0, 4.0, 2.0))
    turned = frame(f'svg:width="4cm" svg:height="2cm" draw:transform="{transform}"')
    assert turned_in_place(turned, 0) == ({"svg:x": "2cm", "svg:y": "1cm"}, ("draw:transform",))
    attributes, _ = turned_in_place(turned, 0, (5.0, 2.5))
    assert attributes == {"svg:width": "5cm", "svg:height": "2.5cm", "svg:x": "2cm", "svg:y": "1cm"}


def test_a_placing_is_written_on_a_copy():
    element = frame('svg:x="2cm" svg:y="1cm" svg:width="4cm" svg:height="2cm" draw:name="Box"')
    place_on(element, turned_in_place(element, 90))
    assert _said(element, "svg:x") is None and _said(element, "draw:transform") is not None
    assert _said(element, "draw:name") == "Box"
