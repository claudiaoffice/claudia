"""The text box and the turned rectangle LibreOffice wrote into ``docx/boxes/source.docx`` turned in claudia: the text
box by 30°, the rectangle from 20° to 25°. Both are turned in the file, keep their place, and say the box Word wraps
the words round, with half their line, as LibreOffice writes it (CODE-121, D1725)."""

from __future__ import annotations

from dataclasses import replace

from lxml import etree

from claudia_composes import TextModel
from claudia_core import VisualObject
from claudia_opc_io import read_parts
from claudia_test_documents.case import Case

_NS = {
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}


def _turned(model: TextModel, object_id: str, rotation: int) -> None:
    found = model.get_object(object_id)
    model.replace_object(VisualObject(replace(found.body, rotation=rotation), found.anchor))


def modify(model: TextModel) -> TextModel:
    _turned(model, "x1", 30)
    _turned(model, "x4", 25)
    return model


def after_checks(model: TextModel) -> None:
    assert [model.get_object(object_id).body.rotation for object_id in ("x1", "x4")] == [30, 25]


def _anchors(data: bytes) -> list[etree._Element]:
    return etree.fromstring(read_parts(data)["word/document.xml"]).findall(".//wp:anchor", _NS)


def _place(anchor: etree._Element) -> list[bytes]:
    return [etree.tostring(child) for child in anchor if etree.QName(child).localname.startswith(("position", "ext"))]


def preserve_elements(source: bytes, edited: bytes) -> None:
    before, after = _anchors(source), _anchors(edited)
    for number in (0, 3):
        assert _place(after[number]) == _place(before[number]), f"drawing {number + 1} moved"
    rotations = [anchor.find(".//a:xfrm", _NS).get("rot") for anchor in after]
    assert rotations == [str(30 * 60_000), None, None, str(25 * 60_000)]
    # 240 × 60 px, no line, by 30°: the box is narrower than the frame (none to the sides, never less than 0) and
    # (w sin 30° + h cos 30° - h) / 2 = 533216.8 EMU higher, to two EMU (the file's sines are to a millionth)
    box = after[0].find("wp:effectExtent", _NS)
    assert int(box.get("l")) == 0 and abs(int(box.get("t")) - 533_217) <= 2


CASE = Case(modify=modify, after_checks=after_checks, preserve_elements=preserve_elements)
