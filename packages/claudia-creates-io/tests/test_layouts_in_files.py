"""A slide that follows a layout is written with what the layout shows beneath it (E10.4, D1530, D1534): a presentation
file has no layouts of Claudia's kind yet (E10.24), so the slide carries the logo itself, and what is lost is said."""

from __future__ import annotations

from io import BytesIO

import pptx
from claudia_creates_io import odp_unwritten_changes, pptx_unwritten_changes, slides_to_odp, slides_to_pptx
from lxml import etree
from test_creates_pictures import a_picture

from claudia_core import AddObject, Document, ImageImport, ObjectBody, paragraph_for
from claudia_creates import DefineLayout, SetSlideLayout, SlideAnchor, SlideModel
from claudia_creates.layout_plans import mark_placeholder, put_picture
from claudia_odf_io import NS
from claudia_opc_io import read_parts


def a_deck_on_a_layout_with_a_logo() -> SlideModel:
    """A layout "Branded" with a title placeholder and a logo; slide s1 follows it, heading bound."""
    doc = Document(SlideModel.empty())

    def text(object_id: str, slide: str, words: str, anchor: SlideAnchor, w: int = 300, h: int = 80) -> AddObject:
        body = ObjectBody(object_id, "text", w, h, "body-text", paragraph_for(object_id, "body-text", words, "ana"))
        return AddObject(body, anchor.to_data())

    doc.execute(DefineLayout("branded", "Branded"), author="ana")
    doc.execute(text("title", "branded", "", SlideAnchor("branded", 100, 50, "Title")), author="ana")
    doc.execute(text("logo", "branded", "Acme", SlideAnchor("branded", 800, 20), 100, 40), author="ana")
    doc.execute(SetSlideLayout("s1", "branded"), author="ana")
    doc.execute(text("heading", "s1", "Hello", SlideAnchor("s1", 100, 50, "", "title")), author="ana")
    return doc.model


def test_the_logo_of_the_layout_is_written_beneath_the_objects_of_the_slide_in_a_pptx():
    prs = pptx.Presentation(BytesIO(slides_to_pptx(a_deck_on_a_layout_with_a_logo())))
    assert [shape.text_frame.text for shape in prs.slides[0].shapes] == ["Acme", "Hello"], "the placeholder is no shape"


def test_the_logo_of_the_layout_is_written_beneath_the_objects_of_the_slide_in_an_odp():
    parts = read_parts(slides_to_odp(a_deck_on_a_layout_with_a_logo()))
    root = etree.fromstring(parts["content.xml"])
    page = root.find(".//draw:page", NS)
    assert [etree.tostring(frame, method="text", encoding="unicode") for frame in page] == ["Acme", "Hello"]


def test_what_the_file_cannot_keep_of_the_layouts_is_said_and_a_deck_on_the_basic_layout_loses_nothing():
    deck = a_deck_on_a_layout_with_a_logo()
    for unwritten in (pptx_unwritten_changes, odp_unwritten_changes):
        assert [(loss.kind, loss.detail, loss.count) for loss in unwritten(deck)] == [("not-written", "layouts", 1)]
        assert unwritten(SlideModel.empty()) == ()


# -- E10.27: a picture in a picture box is cut to fill its frame ----------------------------------------------------
def a_deck_with_a_tall_picture_in_a_wide_picture_box() -> SlideModel:
    """ "Content and picture" with a picture placeholder of 400 × 200; slide s1's box holds a picture of 20 × 80."""
    doc = Document(SlideModel.empty())
    doc.execute(DefineLayout("content", "Content and picture"), author="ana")
    wide = a_picture(40, 20)
    doc.model.images.define(wide)
    body = ObjectBody("pic", "image", 400, 200, "plain-image", ref=wide.id, imported=_import(wide.id))
    doc.execute(AddObject(body, SlideAnchor("content", 100, 150).to_data()), author="ana")
    doc.execute(mark_placeholder(doc.model, "pic", "Picture"), author="ana")
    doc.execute(SetSlideLayout("s1", "content"), author="ana")
    box = ObjectBody("box", "image", 400, 200, "plain-image")
    doc.execute(AddObject(box, SlideAnchor("s1", 100, 150, "", "pic").to_data()), author="ana")
    tall = a_picture(20, 80, shade=1)
    doc.execute(put_picture(doc.model, "box", tall, _import(tall.id), decorative=False), author="ana")
    return doc.model


def _import(asset: str) -> ImageImport:
    return ImageImport.from_data(
        {
            "asset": asset,
            "alt": "a tall tower",
            "imported_by": "ana",
            "imported_at": "2026-12-06T00:00:00Z",
            "source": "disk",
            "source_name": "tower.gif",
            "source_path": None,
        }
    )


def test_a_picture_in_a_picture_box_is_cropped_to_fill_its_frame_in_a_pptx():
    prs = pptx.Presentation(BytesIO(slides_to_pptx(a_deck_with_a_tall_picture_in_a_wide_picture_box())))
    picture = next(shape for shape in prs.slides[0].shapes if shape.shape_type == 13)  # a picture
    # 1:4 into 2:1: as wide as the box, so an eighth of its height is shown, the middle; the sides stay
    assert (round(picture.crop_left, 4), round(picture.crop_right, 4)) == (0, 0)
    assert (round(picture.crop_top, 4), round(picture.crop_bottom, 4)) == (0.4375, 0.4375)


def test_a_picture_in_a_picture_box_is_clipped_to_fill_its_frame_in_an_odp():
    parts = read_parts(slides_to_odp(a_deck_with_a_tall_picture_in_a_wide_picture_box()))
    root = etree.fromstring(parts["content.xml"])
    frame = next(f for f in root.iter(f"{{{NS['draw']}}}frame") if f.find("draw:image", NS) is not None)
    name = frame.get(f"{{{NS['draw']}}}style-name")
    style = next(s for s in root.iter(f"{{{NS['style']}}}style") if s.get(f"{{{NS['style']}}}name") == name)
    clip = style.find("style:graphic-properties", NS).get(f"{{{NS['fo']}}}clip")
    # the GIF is 20 × 80 px, 0.5292 × 2.1167 cm at 96 dpi: 0.4375 of its height off the top and the bottom
    assert clip == "rect(0.926cm, 0cm, 0.926cm, 0cm)"
