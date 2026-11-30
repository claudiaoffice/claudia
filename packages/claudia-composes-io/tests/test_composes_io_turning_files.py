"""Turned objects of a docx or an odt through claudia (E10.32; D1720, D1724, D1725; CODE-120, CODE-121).

The scenarios of ``claudiaoffice-log/specs/objects/turning-files.feature`` that concern a text: a kept file changes only
where the person changed it, a frame of an odt turns about its own centre, and Word gets a transform to turn and the
box of a turned drawing to wrap the words round."""

from __future__ import annotations

import math
import re
from dataclasses import replace
from pathlib import Path

import pytest
from claudia_composes_io import (
    apply_edits_to_docx,
    apply_edits_to_odt,
    docx_to_text,
    odt_to_text,
    text_to_docx,
    text_to_odt,
)
from lxml import etree

from claudia_composes import DEFAULT_STYLE, Paragraph, ParagraphAnchor, TextModel
from claudia_core import ObjectBody, Run, VisualObject, decode_image, paragraph_for, picture_body
from claudia_odf_io import NS, inches, turned_box
from claudia_opc_io import read_parts, write_parts
from claudia_test_documents.libreoffice import round_trip

ROOT = Path(__file__).resolve().parents[3]
_W = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "wps": "http://schemas.microsoft.com/office/word/2010/wordprocessingShape",
}
EMU = 9525  # in a pixel
_GIF = b"GIF89a\x28\x00\x14\x00\x00\x00\x00,\x00\x00\x00\x00\x28\x00\x14\x00\x00\x02\x01\x00\x00;"


# -- making and reading the files ------------------------------------------------------------------------------------
def _text(*objects: tuple[str, int, int, int]) -> TextModel:
    """Two paragraphs, and on the first the objects ``(kind, w, h, rotation)``: ``"box"`` a text box, ``"picture"`` a
    picture, the words going over them."""
    model = TextModel([Paragraph("b1", DEFAULT_STYLE, "Hello world"), Paragraph("b2", DEFAULT_STYLE, "More words")])
    for number, (kind, w, h, rotation) in enumerate(objects, start=1):
        object_id = f"o{number}"
        if kind == "box":
            body = ObjectBody(object_id, "text", w, h, "plain-box", paragraph_for(object_id, "body", "In a box"))
        else:
            asset = decode_image(_GIF)
            if asset.id not in model.images:
                model.images.define(asset)
            body = picture_body(object_id, asset, (w, h))
        body = replace(body, rotation=rotation)
        model.insert_object(VisualObject(body, ParagraphAnchor("b1", 3 + number, dx=12 * number, dy=7)))
    return model


def _edited(original: bytes, change, read, patch) -> bytes:
    baseline, current = read(original), read(original)
    change(current)
    return patch(original, baseline, current)


def _reworded(model: TextModel, object_id: str, text: str) -> None:
    old = model.get_object(object_id)
    assert old.body.paragraph is not None
    paragraph = replace(old.body.paragraph, text=text, runs=(Run(len(text), None),))
    model.replace_object(VisualObject(replace(old.body, paragraph=paragraph), old.anchor))


def _changed(model: TextModel, object_id: str, **body) -> None:
    old = model.get_object(object_id)
    model.replace_object(VisualObject(replace(old.body, **body), old.anchor))


def _docx_drawings(data: bytes) -> list[etree._Element]:
    return etree.fromstring(read_parts(data)["word/document.xml"]).findall(".//wp:anchor", _W)


def _docx_place(anchor: etree._Element) -> tuple:
    """What says where a drawing is and how it is turned: its positions, its extents and its ``a:xfrm``."""
    said = [etree.tostring(child) for child in anchor if etree.QName(child).localname.startswith(("position", "ext"))]
    transform = anchor.find(".//a:xfrm", _W)
    return (*said, None if transform is None else etree.tostring(transform))


def _odt_frames(data: bytes) -> list[etree._Element]:
    content = etree.fromstring(read_parts(data)["content.xml"])
    return list(content.iter(f"{{{NS['draw']}}}frame", f"{{{NS['draw']}}}rect"))


def _attribute(element: etree._Element, name: str) -> str | None:
    prefix, local = name.split(":")
    return element.get(f"{{{NS[prefix]}}}{local}")


def _odt_place(frame: etree._Element) -> tuple:
    names = ("svg:x", "svg:y", "svg:width", "svg:height", "draw:transform", "draw:style-name")
    return tuple(_attribute(frame, name) for name in names)


def _cm(length: str | None) -> float:
    found = inches(length)
    assert found is not None
    return found * 2.54


def _centre(frame: etree._Element) -> tuple[float, float, float]:
    """The centre of a frame (cm, in its own coordinates) and its angle (degrees clockwise)."""
    w, h = _cm(_attribute(frame, "svg:width")), _cm(_attribute(frame, "svg:height"))
    transform = _attribute(frame, "draw:transform")
    if transform:
        turned = turned_box(transform, w, h)
        assert turned is not None
        angle, x, y = turned
    else:
        angle, x, y = 0.0, _cm(_attribute(frame, "svg:x")), _cm(_attribute(frame, "svg:y"))
    return x + w / 2, y + h / 2, angle


# -- a kept file changes only where I changed it ----------------------------------------------------------------------
_FORMATS = {
    "docx": (
        text_to_docx,
        docx_to_text,
        apply_edits_to_docx,
        lambda data: [_docx_place(a) for a in _docx_drawings(data)],
    ),
    "odt": (text_to_odt, odt_to_text, apply_edits_to_odt, lambda data: [_odt_place(f) for f in _odt_frames(data)]),
}


@pytest.mark.must_not_break("E10.32")
@pytest.mark.parametrize("format_", ["docx", "odt"])
def test_a_turned_object_of_a_kept_text_stays_as_the_file_had_it(format_):
    """The key risk of E10.32: an export of an imported text moves or turns what the person did not move or turn."""
    write, read, patch, placed = _FORMATS[format_]
    original = write(_text(("box", 240, 60, 30), ("picture", 200, 100, 30)))

    box, picture = (obj.id for obj in read(original).objects.values())

    def other_words_and_description(model: TextModel) -> None:
        _reworded(model, box, "Other words")
        _changed(model, picture, description="A picture that says something")

    edited = _edited(original, other_words_and_description, read, patch)
    assert placed(edited) == placed(original)
    again = read(edited)
    assert again.get_object(picture).body.description == "A picture that says something"


@pytest.mark.parametrize(("format_", "source"), [("docx", "docx/boxes/source.docx"), ("odt", "odt/boxes/source.odt")])
def test_a_turned_shape_of_a_libreoffice_file_stays_as_the_file_had_it(format_, source):
    """The same, for the turned rectangle LibreOffice wrote (``x4``, 20°, placed from the column and the paragraph)."""
    _, read, patch, placed = _FORMATS[format_]
    original = (ROOT / "test-documents" / source).read_bytes()
    edited = _edited(original, lambda model: _reworded(model, "x4", "Other words"), read, patch)
    assert placed(edited)[-1] == placed(original)[-1]


# -- CODE-120: turning a frame of an odt does not move it -------------------------------------------------------------
def _odt_measured_from(kind: str, measured_from: str) -> bytes:
    """An odt with one upright ``kind`` (``"picture"``, ``"text box"``) placed 2 cm right of and 1 cm below the corner
    of its paragraph or of the page, as LibreOffice places one."""
    data = text_to_odt(_text(("picture", 200, 100, 0) if kind == "picture" else ("box", 240, 60, 0)))
    parts = read_parts(data)
    for name in ("content.xml", "styles.xml"):
        text = parts[name].decode()
        text = text.replace('style:horizontal-rel="char"', f'style:horizontal-rel="{measured_from}"')
        text = text.replace('style:vertical-rel="line"', f'style:vertical-rel="{measured_from}"')
        parts[name] = text.encode()
    content = parts["content.xml"].decode()
    content = re.sub(r'svg:x="[^"]*"', 'svg:x="2cm"', content, count=1)
    content = re.sub(r'svg:y="[^"]*"', 'svg:y="1cm"', content, count=1)
    parts["content.xml"] = content.encode()
    return write_parts(parts)


_MEASURED = pytest.mark.parametrize(
    ("kind", "measured_from"),
    [("picture", "paragraph"), ("picture", "page"), ("text box", "paragraph"), ("text box", "page")],
)


@_MEASURED
def test_turning_an_odt_frame_does_not_move_it(kind, measured_from):
    original = _odt_measured_from(kind, measured_from)
    (before,) = _odt_frames(original)
    object_id = next(iter(odt_to_text(original).objects))
    turned = _edited(original, lambda model: _changed(model, object_id, rotation=30), odt_to_text, apply_edits_to_odt)
    (after,) = _odt_frames(turned)
    assert _centre(after) == pytest.approx((*_centre(before)[:2], 30), abs=0.001)
    assert _attribute(after, "draw:style-name") == _attribute(before, "draw:style-name")
    upright = _edited(original, lambda model: _changed(model, object_id, rotation=0), odt_to_text, apply_edits_to_odt)
    assert _odt_place(_odt_frames(upright)[0]) == _odt_place(before)


@_MEASURED
def test_libreoffice_shows_a_turned_odt_frame_about_the_centre_it_had(kind, measured_from, tmp_path):
    original = _odt_measured_from(kind, measured_from)
    object_id = next(iter(odt_to_text(original).objects))
    turned = _edited(original, lambda model: _changed(model, object_id, rotation=30), odt_to_text, apply_edits_to_odt)
    (before,) = _odt_frames(round_trip(original, "frame.odt", "odt", tmp_path / "before"))
    (after,) = _odt_frames(round_trip(turned, "frame.odt", "odt", tmp_path / "after"))
    assert _centre(after) == pytest.approx((*_centre(before)[:2], 30), abs=0.01)


def test_a_turned_frame_of_a_libreoffice_file_turned_upright_stands_on_its_unturned_box():
    """D1724: back at 0°, an object stands where the file has its unturned frame (here LibreOffice's ``x4``)."""
    original = (ROOT / "test-documents" / "odt" / "boxes" / "source.odt").read_bytes()
    edited = _edited(original, lambda model: _changed(model, "x4", rotation=0), odt_to_text, apply_edits_to_odt)
    before, after = _odt_frames(original)[-1], _odt_frames(edited)[-1]
    x, y, angle = _centre(after)
    assert (x, y, angle) == pytest.approx((*_centre(before)[:2], 0), abs=0.001)
    assert _attribute(after, "draw:transform") is None
    assert _attribute(after, "draw:style-name") == _attribute(before, "draw:style-name")


# -- CODE-121: Word gets a transform to turn, and the box of a turned drawing to wrap round ----------------------------
def _without_transform(data: bytes) -> bytes:
    """``data`` with the ``a:xfrm`` of every drawing taken out, as Word writes some."""
    parts = read_parts(data)
    document = etree.fromstring(parts["word/document.xml"])
    for transform in document.findall(".//a:xfrm", _W):
        transform.getparent().remove(transform)
    parts["word/document.xml"] = etree.tostring(document, xml_declaration=True, encoding="UTF-8", standalone=True)
    return write_parts(parts)


@pytest.mark.parametrize("kind", ["box", "picture"])
def test_a_word_drawing_without_a_transform_of_its_own_is_turned(kind):
    original = _without_transform(text_to_docx(_text((kind, 240, 60, 0) if kind == "box" else (kind, 200, 100, 0))))
    object_id = next(iter(docx_to_text(original).objects))
    edited = _edited(original, lambda model: _changed(model, object_id, rotation=30), docx_to_text, apply_edits_to_docx)
    (anchor,) = _docx_drawings(edited)
    properties = anchor.find(".//wps:spPr" if kind == "box" else ".//pic:spPr", _W)
    transform = properties[0]
    assert etree.QName(transform).localname == "xfrm" and transform.get("rot") == str(30 * 60_000)
    extent = anchor.find("wp:extent", _W)
    assert (transform.find("a:ext", _W).get("cx"), transform.find("a:ext", _W).get("cy")) == (
        extent.get("cx"),
        extent.get("cy"),
    )
    assert docx_to_text(edited).get_object(object_id).body.rotation == 30


def _effect(anchor: etree._Element) -> tuple[int, int, int, int]:
    effect = anchor.find("wp:effectExtent", _W)
    return tuple(int(effect.get(side)) for side in ("l", "t", "r", "b"))


def _box_beyond(w: int, h: int, degrees: float, line: int = 0) -> tuple[float, float]:
    """How far the box that holds a ``w`` × ``h`` frame turned by ``degrees`` reaches beyond it, on the left and on the
    top, with half the line (all in EMU, as a float: the test's own sum, from the true sine; the file's whole EMU come
    from sines to a millionth and are rounded up, so they agree to two EMU)."""
    sine, cosine = abs(math.sin(math.radians(degrees))), abs(math.cos(math.radians(degrees)))
    return (w * cosine + h * sine - w) / 2 + line / 2, (w * sine + h * cosine - h) / 2 + line / 2


@pytest.mark.parametrize("how", ["to a new file", "to its kept file"])
def test_word_wraps_the_words_round_the_box_of_a_turned_drawing(how):
    model = _text(("picture", 200, 100, 45))
    model.replace_object(replace(model.get_object("o1"), anchor=ParagraphAnchor("b1", 4, wrap="around", gap=8)))
    if how == "to a new file":
        data = text_to_docx(model)
    else:
        upright = text_to_docx(_text(("picture", 200, 100, 0)))
        data = _edited(upright, lambda model: _changed(model, "o1", rotation=45), docx_to_text, apply_edits_to_docx)
    left, top = _box_beyond(200 * EMU, 100 * EMU, 45)
    (anchor,) = _docx_drawings(data)
    assert _effect(anchor) == pytest.approx((left, top, left, top), abs=2)


def test_the_box_of_a_turned_drawing_is_what_libreoffice_writes():
    """LibreOffice 24.2 wrote 73025/187960 EMU (left/top) for its turned rectangle (``x4``: 1143000 × 571500 EMU, 20°,
    a line of 19050 EMU); the same drawing turned once more in claudia gets the box it has then, to a twip."""
    original = (ROOT / "test-documents" / "docx" / "boxes" / "source.docx").read_bytes()
    assert _box_beyond(1_143_000, 571_500, 20, 19_050) == pytest.approx((73_025, 187_960), abs=635)
    edited = _edited(original, lambda model: _changed(model, "x4", rotation=25), docx_to_text, apply_edits_to_docx)
    left, top = _box_beyond(1_143_000, 571_500, 25, 19_050)
    assert _effect(_docx_drawings(edited)[3]) == pytest.approx((left, top, left, top), abs=2)
