"""Objects added to and removed from a kept pptx are patched into it (CODE-166): the file is not written anew, so
what claudia does not show of it (a custom part, its layouts and masters, a table) stays."""

from __future__ import annotations

import hashlib
import struct
from collections import Counter
from io import BytesIO

import pptx
from claudia_creates_io import PPTX, apply_edits_to_pptx, odp_to_slides, pptx_to_slides
from claudia_office_io import NOT_PATCHED, Exported, ExportJob, Kept, Loss
from lxml import etree
from pptx.util import Emu

from claudia_core import (
    GROUP,
    ContainerDefinition,
    ImageAsset,
    ObjectBody,
    VisualObject,
    blank_png,
    decode_image,
    paragraph_for,
    picture_body,
)
from claudia_creates import ShapeDefinition, SlideAnchor, SlideModel
from claudia_opc_io import read_parts, write_parts
from claudia_test_documents.libreoffice import round_trip

_UNIT = 12_192_000 // 1600  # EMU per unit of the model, on a 16:9 deck
_CUSTOM = "customXml/item1.xml"
_CUSTOM_XML = b'<?xml version="1.0" encoding="UTF-8"?><b:Sources xmlns:b="urn:example:sources"/>'
_CIRCLE = ShapeDefinition(id="circle", name="Circle", path="M50 0 A50 50 0 1 1 50 100 A50 50 0 1 1 50 0 Z", aspect=1)
_DRAWING = b'<svg xmlns="http://www.w3.org/2000/svg" width="30" height="10"><path d="M0 0L5 5"/></svg>'


class _Context:
    """Just enough of a document for a command to run on a bare model."""

    def __init__(self, model: SlideModel) -> None:
        self.model = model

    def emit(self, event: object) -> None:
        pass


def a_picture(shade: int = 0) -> ImageAsset:
    """A tiny, valid GIF (the shade makes its bytes differ)."""
    header = b"GIF89a" + struct.pack("<HHBBB", 40, 20, 0, 0, 0)
    frame = b"\x2c" + struct.pack("<HHHH", 0, 0, 40, 20) + b"\x00" + b"\x02\x01" + bytes([shade]) + b"\x00"
    return decode_image(header + frame + b"\x3b")


def a_kept_deck() -> bytes:
    """A deck of two slides, "Opening" and "Closing", each with a text box, from a layout of the file's master; the
    first has a table, which claudia does not show, and the package has a custom XML part."""
    prs = pptx.Presentation()
    prs.slide_width, prs.slide_height = Emu(12_192_000), Emu(6_858_000)
    for words in ("Opening", "Closing"):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.shapes.add_textbox(*(Emu(v * _UNIT) for v in (100, 100, 600, 100))).text_frame.text = words
    prs.slides[0].shapes.add_table(2, 2, *(Emu(v * _UNIT) for v in (100, 400, 600, 200)))
    out = BytesIO()
    prs.save(out)
    parts = read_parts(out.getvalue())
    parts[_CUSTOM] = _CUSTOM_XML
    rels = etree.fromstring(parts["ppt/_rels/presentation.xml.rels"])
    etree.SubElement(
        rels,
        f"{{{rels.nsmap[None]}}}Relationship",
        Id="rIdCustom1",
        Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml",
        Target="../customXml/item1.xml",
    )
    parts["ppt/_rels/presentation.xml.rels"] = etree.tostring(rels, xml_declaration=True, encoding="UTF-8")
    return write_parts(parts)


def a_picture_object(object_id: str, asset: ImageAsset, box: tuple[int, int, int, int]) -> VisualObject:
    x, y, w, h = box
    return VisualObject(picture_body(object_id, asset, (w, h), name="Added picture"), SlideAnchor("s1", x, y))


def an_object(object_id: str, kind: str, box: tuple[int, int, int, int], words: str = "", **more) -> VisualObject:
    x, y, w, h = box
    style = {"text": "body-text", "shape": "plain-shape"}.get(kind, "plain-image")
    paragraph = paragraph_for(object_id, "shape-label" if kind == "shape" else style, words) if words else None
    return VisualObject(ObjectBody(object_id, kind, w, h, style, paragraph, **more), SlideAnchor("s1", x, y))


def add_one_of_each(model: SlideModel) -> None:
    """A text box, a shape, a picture and a container on the first slide."""
    model.shapes.define(_CIRCLE)
    picture, drawing = a_picture(), decode_image(_DRAWING, checked_drawing=True)
    model.images.define(picture)
    model.images.define(drawing)
    model.containers.define(ContainerDefinition("r1", "typst", "= Hi", image=drawing.id))
    model.insert_object(an_object("n1", "text", (100, 250, 400, 80), "Added words"))
    model.insert_object(an_object("n2", "shape", (600, 250, 200, 200), "Added shape", ref="circle"))
    model.insert_object(a_picture_object("n3", picture, (900, 250, 200, 100)))
    model.insert_object(an_object("n4", "container", (1200, 250, 300, 100), ref="r1"))


def exported(original: bytes, edit, rasterise=None) -> Exported:  # noqa: ANN001
    baseline, current = pptx_to_slides(original), pptx_to_slides(original)
    edit(current)
    kept = Kept(original, baseline.serialize(), hashlib.sha256(original).hexdigest())
    made = PPTX.write(ExportJob(state=current.serialize(), kept=kept, rasterise=rasterise))
    assert made.patched, made.losses
    assert not [loss for loss in made.losses if loss.kind == NOT_PATCHED]
    return made


def kinds_on_first_slide(data: bytes) -> Counter:
    model = pptx_to_slides(data)
    return Counter(obj.body.kind for obj in model.objects_on("s1"))


def words_on_first_slide(data: bytes) -> list[str]:
    model = pptx_to_slides(data)
    return [obj.body.paragraph.text for obj in model.objects_on("s1") if obj.body.paragraph is not None]


def test_a_text_box_a_shape_a_picture_and_a_container_added_to_a_kept_pptx_are_in_it_once_each():
    """The key risk: an object added to an opened pptx made the export write the file anew, and what claudia does not
    show of it (a custom part, its layouts and masters, a table) was gone."""
    original = a_kept_deck()
    made = exported(original, add_one_of_each)
    assert kinds_on_first_slide(made.data) == Counter({"text": 2, "shape": 1, "image": 2})  # a container is a picture
    assert sorted(words_on_first_slide(made.data)) == ["Added shape", "Added words", "Opening"]
    before, after = read_parts(original), read_parts(made.data)
    assert after[_CUSTOM] == _CUSTOM_XML
    for name in before:
        if name.startswith(("ppt/slideLayouts/", "ppt/slideMasters/", "ppt/theme/")):
            assert after[name] == before[name], name
    assert b"<a:tbl>" in after["ppt/slides/slide1.xml"]
    assert after["ppt/slides/slide2.xml"] == before["ppt/slides/slide2.xml"]


def test_the_added_objects_lie_where_the_model_has_them_and_in_front():
    made = exported(a_kept_deck(), add_one_of_each)
    model = pptx_to_slides(made.data)
    front_first = model.objects_on("s1")
    assert [(obj.anchor.x, obj.anchor.y) for obj in front_first[:4]] == [
        (1200, 250),
        (900, 250),
        (600, 250),
        (100, 250),
    ]
    assert front_first[2].body.shape == "circle"


def test_a_picture_added_twice_is_one_part_of_the_file():
    def add(model: SlideModel) -> None:
        picture = a_picture(shade=3)
        model.images.define(picture)
        model.insert_object(a_picture_object("n1", picture, (100, 250, 200, 100)))
        model.insert_object(a_picture_object("n2", picture, (400, 250, 200, 100)))

    made = exported(a_kept_deck(), add)
    assert kinds_on_first_slide(made.data)["image"] == 2
    media = [name for name in read_parts(made.data) if name.startswith("ppt/media/")]
    assert len(media) == 1


def test_an_object_removed_from_a_kept_pptx_is_gone_and_the_rest_stays():
    made = exported(a_kept_deck(), lambda model: model.delete_object(model.objects_on("s1")[0].id))
    assert words_on_first_slide(made.data) == []
    assert words_on_first_slide(a_kept_deck()) == ["Opening"]
    assert b"<a:tbl>" in read_parts(made.data)["ppt/slides/slide1.xml"]
    assert read_parts(made.data)[_CUSTOM] == _CUSTOM_XML


def test_a_removed_picture_takes_its_relationship_with_it():
    with_picture = exported(a_kept_deck(), lambda model: add_one_of_each(model)).data
    pictures = [o.id for o in pptx_to_slides(with_picture).objects_on("s1") if o.body.kind == "image"]
    made = exported(with_picture, lambda model: [model.delete_object(each) for each in pictures])
    rels = read_parts(made.data)["ppt/slides/_rels/slide1.xml.rels"]
    assert b"relationships/image" not in rels
    assert kinds_on_first_slide(made.data)["image"] == 0


def test_an_added_object_can_be_grouped_with_one_the_file_had():
    def group(model: SlideModel) -> None:
        kept = model.objects_on("s1")[0]
        model.insert_object(an_object("n1", "text", (100, 250, 400, 80), "Added words"))
        model.group_command([kept.id, "n1"], "g1", "Group 1").apply(_Context(model))

    made = exported(a_kept_deck(), group)
    model = pptx_to_slides(made.data)
    (grouped,) = [obj for obj in model.objects_on("s1") if obj.body.kind == GROUP]
    assert sorted(o.body.paragraph.text for o in model.objects_on(grouped.id) if o.body.paragraph) == [
        "Added words",
        "Opening",
    ]


def test_the_patch_alone_adds_and_removes_too():
    original = a_kept_deck()
    baseline, current = pptx_to_slides(original), pptx_to_slides(original)
    add_one_of_each(current)
    current.delete_object(current.objects_on("s2")[0].id)
    data = apply_edits_to_pptx(original, baseline, current)
    assert kinds_on_first_slide(data) == Counter({"text": 2, "shape": 1, "image": 2})
    assert pptx_to_slides(data).objects_on("s2") == []


def test_libreoffice_opens_the_patched_file_with_what_was_added(tmp_path):
    """The new parts, their relationships and their content types make a package another program reads."""
    made = exported(a_kept_deck(), add_one_of_each)
    again = odp_to_slides(round_trip(made.data, "kept.pptx", "odp", tmp_path))
    words = sorted(o.body.paragraph.text for o in again.objects_on("s1") if o.body.paragraph and o.body.paragraph.text)
    assert words == ["Added shape", "Added words", "Opening"]
    assert Counter(o.body.kind for o in again.objects_on("s1"))["image"] == 2


def test_an_added_container_is_said_to_show_empty_elsewhere_unless_it_can_be_drawn():
    """As for a new file: the drawing beside an empty picture without a rasteriser, its picture with one."""
    without = exported(a_kept_deck(), add_one_of_each)
    assert Loss("svg-fallback") in without.losses
    assert [name for name in read_parts(without.data) if name.endswith(".svg")]
    drawn = exported(a_kept_deck(), add_one_of_each, rasterise=lambda svg, width, height: blank_png(width, height))
    assert Loss("svg-fallback") not in drawn.losses
    assert not [name for name in read_parts(drawn.data) if name.endswith(".svg")]


def test_a_link_that_goes_with_a_removed_text_box_is_said():
    prs = pptx.Presentation(BytesIO(a_kept_deck()))
    run = prs.slides[0].shapes[0].text_frame.paragraphs[0].runs[0]
    run.hyperlink.address = "https://example.org"
    out = BytesIO()
    prs.save(out)
    made = exported(out.getvalue(), lambda model: model.delete_object(model.objects_on("s1")[0].id))
    assert Loss("removed-link") in made.losses
