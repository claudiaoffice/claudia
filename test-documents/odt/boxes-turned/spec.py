"""The text box and the turned rectangle LibreOffice wrote into ``odt/boxes/source.odt``, both placed from their
paragraph, turned in claudia: the text box by 30°, the rectangle (20° in the file) back to 0°. Each turns about the
centre it has in the file and keeps its style, so nothing jumps (CODE-120, D1724)."""

from __future__ import annotations

import math
from dataclasses import replace

from lxml import etree

from claudia_composes import TextModel
from claudia_core import VisualObject
from claudia_odf_io import NS, own_box
from claudia_opc_io import read_parts
from claudia_test_documents.case import Case


def _turned(model: TextModel, object_id: str, rotation: int) -> None:
    found = model.get_object(object_id)
    model.replace_object(VisualObject(replace(found.body, rotation=rotation), found.anchor))


def modify(model: TextModel) -> TextModel:
    _turned(model, "x1", 30)
    _turned(model, "x4", 0)
    return model


def after_checks(model: TextModel) -> None:
    assert [model.get_object(object_id).body.rotation for object_id in ("x1", "x4")] == [30, 0]


def _drawn(data: bytes, name: str) -> etree._Element:
    root = etree.fromstring(read_parts(data)["content.xml"])
    (found,) = root.xpath(f"//*[@draw:name='{name}']", namespaces=NS)
    return found


def _centre(element: etree._Element) -> tuple[float, float]:
    box = own_box(element)
    assert box.x is not None and box.y is not None and box.w is not None and box.h is not None
    return box.x + box.w / 2, box.y + box.h / 2


def preserve_elements(source: bytes, edited: bytes) -> None:
    for name in ("Text box 1", "Shape 4"):
        before, after = _drawn(source, name), _drawn(edited, name)
        assert math.dist(_centre(before), _centre(after)) < 0.001, f"{name} moved"
        style = f"{{{NS['draw']}}}style-name"
        assert before.get(style) == after.get(style), f"{name} has another style"
    angles = [own_box(_drawn(edited, name)).angle for name in ("Text box 1", "Shape 4")]
    assert [round(angle or 0.0, 6) for angle in angles] == [30, 0]


CASE = Case(modify=modify, after_checks=after_checks, preserve_elements=preserve_elements)
