"""The order objects lie in survives the office files (E10.33, D1740): a file lists a slide's objects back to front,
claudia's stack is front first, and an import or export turns one into the other.

Bound to the file scenarios of specs/creates/stack-order.feature."""

from __future__ import annotations

from io import BytesIO

import pytest
from claudia_creates_io import odp_to_slides, pptx_to_slides, slides_to_odp, slides_to_pptx
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu
from test_odp import an_odp, custom, ellipse, page

from claudia_core import ObjectBody, VisualObject, paragraph_for
from claudia_creates import SlideAnchor, SlideModel


def _three_overlapping() -> SlideModel:
    """The text boxes "Back", "Middle" and "Front" at one spot, put there in that order."""
    model = SlideModel.empty()
    for name in ("Back", "Middle", "Front"):
        words = paragraph_for(name.lower(), "body-text", name, "ana")
        body = ObjectBody(name.lower(), "text", 300, 200, "plain-box", words)
        model.insert_object(VisualObject(body, SlideAnchor("s1", 400, 300)))
    return model


def _words_front_first(model: SlideModel) -> list[str]:
    (slide,) = model.order
    return [o.body.paragraph.text for o in model.objects_on(slide)]


@pytest.mark.parametrize(("export", "read"), [(slides_to_pptx, pptx_to_slides), (slides_to_odp, odp_to_slides)])
def test_the_order_set_survives_the_file(export, read):
    model = _three_overlapping()
    model.restack_object("back", 0)
    assert _words_front_first(read(export(model))) == ["Back", "Front", "Middle"]


def _pptx_with_a_triangle_over_a_circle() -> bytes:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12_192_000), Emu(6_858_000)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    for kind in (MSO_SHAPE.OVAL, MSO_SHAPE.ISOSCELES_TRIANGLE):  # a file lists what lies behind first
        slide.shapes.add_shape(kind, Emu(2_000_000), Emu(1_000_000), Emu(3_000_000), Emu(3_000_000))
    out = BytesIO()
    prs.save(out)
    return out.getvalue()


def _odp_with_a_triangle_over_a_circle() -> bytes:
    return an_odp(page(ellipse(x="5cm", y="3cm") + custom("isosceles-triangle", x="5cm", y="3cm", w="4cm", h="4cm")))


@pytest.mark.parametrize(
    ("made", "read"),
    [(_pptx_with_a_triangle_over_a_circle, pptx_to_slides), (_odp_with_a_triangle_over_a_circle, odp_to_slides)],
)
def test_a_file_from_another_program_keeps_its_order(made, read):
    model = read(made())
    (slide,) = model.order
    assert [o.body.shape for o in model.objects_on(slide)] == ["triangle", "circle"]
