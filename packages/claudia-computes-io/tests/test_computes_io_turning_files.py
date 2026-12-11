"""Turned objects of an xlsx or an ods through claudia (E10.32; D1720, D1723, D1724; CODE-122, CODE-126).

The scenarios of ``claudiaoffice-log/specs/objects/turning-files.feature`` that concern a workbook: a kept file changes
only where the person changed it, a turn alone keeps a picture's place in its cell, and a turned chart comes in upright
with its turn reported and kept in the file."""

from __future__ import annotations

from dataclasses import replace

import pytest
from claudia_computes_io import ods_import_losses, xlsx_import_losses
from claudia_office_io import LossLog
from lxml import etree
from test_ods_charts import S1, a_chart_workbook, a_workbook
from test_pictures import FORMATS, X, kinds, put_picture

from claudia_computes import CellAnchor, VisualObject, WorkbookModel
from claudia_odf_io import NS, inches, transform_of, turned_box
from claudia_opc_io import read_parts, write_parts
from claudia_test_documents.libreoffice import round_trip

_POINT_CM = 2.54 / 72


# -- reading and changing the files ----------------------------------------------------------------------------------
def _changed_part(data: bytes, name: str, change) -> bytes:
    parts = read_parts(data)
    root = etree.fromstring(parts[name])
    change(root)
    parts[name] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    return write_parts(parts)


def _drawing(data: bytes) -> etree._Element:
    return etree.fromstring(read_parts(data)["xl/drawings/drawing1.xml"])


def _content(data: bytes) -> etree._Element:
    return etree.fromstring(read_parts(data)["content.xml"])


def _ods_frames(data: bytes) -> list[etree._Element]:
    return _content(data).xpath("//table:shapes/draw:frame", namespaces=NS)


def _attribute(element: etree._Element, name: str) -> str | None:
    prefix, local = name.split(":")
    return element.get(f"{{{NS[prefix]}}}{local}")


def _cm(element: etree._Element, name: str) -> float:
    found = inches(_attribute(element, name))
    assert found is not None
    return found * 2.54


def _corner(frame: etree._Element) -> tuple[float, float, float]:
    """The corner of the unturned frame (cm, from the sheet's corner) and the angle (degrees clockwise)."""
    transform = _attribute(frame, "draw:transform")
    if not transform:
        return _cm(frame, "svg:x"), _cm(frame, "svg:y"), 0.0
    turned = turned_box(transform, _cm(frame, "svg:width"), _cm(frame, "svg:height"))
    assert turned is not None
    angle, x, y = turned
    return x, y, angle


def _xlsx_place(data: bytes) -> list[bytes]:
    """Where each drawing of the first sheet is and how it is turned: its anchor, with what it draws taken out but
    for its transform."""
    found = []
    for anchor in _drawing(data):
        copy = etree.fromstring(etree.tostring(anchor))
        for drawn in copy.findall("xdr:pic", X) + copy.findall("xdr:graphicFrame", X):
            transform = drawn.find(".//a:xfrm", X)
            if transform is None:
                transform = drawn.find("xdr:xfrm", X)
            copy.replace(drawn, transform if transform is not None else etree.Element("none"))
        found.append(etree.tostring(copy))
    return found


def _ods_place(data: bytes) -> list[tuple[str | None, ...]]:
    names = ("svg:x", "svg:y", "svg:width", "svg:height", "draw:transform")
    return [tuple(_attribute(frame, name) for name in names) for frame in _ods_frames(data)]


_PLACE = {"xlsx": _xlsx_place, "ods": _ods_place}


def _edited(fmt: str, original: bytes, change) -> tuple[bytes, dict[str, int]]:
    _, read, patch, _ = FORMATS[fmt]
    baseline, current = read(original), read(original)
    change(current)
    lost = LossLog()
    data = patch(original, baseline, current, losses=lost)
    return data, kinds(lost.result())


def _the(model: WorkbookModel, kind: str) -> VisualObject:
    (found,) = [obj for obj in model.objects.values() if obj.body.kind == kind]
    return found


def _with(model: WorkbookModel, kind: str, *, anchor: CellAnchor | None = None, **body) -> None:
    old = _the(model, kind)
    model.replace_object(VisualObject(replace(old.body, **body), anchor or old.anchor))


# -- a kept file changes only where I changed it ----------------------------------------------------------------------
def _xlsx_off_its_corner(data: bytes) -> bytes:
    """``data`` with the corner of its drawing a little into its cell, as Excel places one by hand."""

    def offsets(root: etree._Element) -> None:
        start = root.find(".//xdr:from", X)
        start.find("xdr:colOff", X).text = "123457"
        start.find("xdr:rowOff", X).text = "67891"

    return _changed_part(data, "xl/drawings/drawing1.xml", offsets)


@pytest.mark.must_not_break("E10.32")
@pytest.mark.parametrize("fmt", ["xlsx", "ods"])
def test_a_turned_picture_of_a_kept_workbook_stays_as_the_file_had_it(fmt):
    """The key risk of E10.32: an export of an imported workbook moves or turns what the person did not."""
    model = a_workbook()
    put_picture(model, at=(2, 2), size=(200, 100), rotation=30, name="Logo")
    original = FORMATS[fmt][0](model)
    if fmt == "xlsx":
        original = _xlsx_off_its_corner(original)
    edited, lost = _edited(fmt, original, lambda model: _with(model, "image", description="Our logo, turned"))
    assert _PLACE[fmt](edited) == _PLACE[fmt](original)
    assert _the(FORMATS[fmt][1](edited), "image").body.description == "Our logo, turned"
    assert lost == {}


# -- CODE-122: a turn alone keeps an ods picture's place in its cell --------------------------------------------------
def test_turning_a_picture_of_a_kept_ods_keeps_its_place_in_the_cell():
    model = a_workbook()
    put_picture(model, at=(2, 2), size=(200, 100))

    def off_the_corner(root: etree._Element) -> None:
        (frame,) = root.xpath("//table:shapes/draw:frame", namespaces=NS)
        frame.set(f"{{{NS['svg']}}}x", f"{_cm(frame, 'svg:x') + 10 * _POINT_CM:.4f}cm")
        frame.set(f"{{{NS['svg']}}}y", f"{_cm(frame, 'svg:y') + 5 * _POINT_CM:.4f}cm")

    original = _changed_part(FORMATS["ods"][0](model), "content.xml", off_the_corner)
    edited, lost = _edited("ods", original, lambda model: _with(model, "image", rotation=30))
    ((before,), (after,)) = _ods_frames(original), _ods_frames(edited)
    assert _corner(after) == pytest.approx((*_corner(before)[:2], 30), abs=0.0005)
    assert lost == {}


def test_libreoffice_shows_the_turned_ods_picture_where_the_file_had_it(tmp_path):
    """Review answer 7: the kept ods opened in LibreOffice, where it is on the machine."""
    model = a_workbook()
    put_picture(model, at=(2, 2), size=(200, 100))
    original = FORMATS["ods"][0](model)
    edited, _ = _edited("ods", original, lambda model: _with(model, "image", rotation=30))
    (before,) = _ods_frames(round_trip(original, "pictures.ods", "ods", tmp_path / "before"))
    (after,) = _ods_frames(round_trip(edited, "pictures.ods", "ods", tmp_path / "after"))
    assert _corner(after) == pytest.approx((*_corner(before)[:2], 30), abs=0.01)


# -- CODE-126: a turned chart comes in upright, and the kept file keeps its turn ---------------------------------------
def _turned_chart(fmt: str) -> bytes:
    """A workbook with a chart at B6, 480 × 300 pixels, turned by 30° in the file."""
    data = FORMATS[fmt][0](a_chart_workbook())
    if fmt == "xlsx":
        return _changed_part(
            data,
            "xl/drawings/drawing1.xml",
            lambda root: root.find(".//xdr:graphicFrame/xdr:xfrm", X).set("rot", "1800000"),
        )

    def turn(root: etree._Element) -> None:
        (frame,) = root.xpath("//table:shapes/draw:frame", namespaces=NS)
        box = (_cm(frame, "svg:x"), _cm(frame, "svg:y"), _cm(frame, "svg:width"), _cm(frame, "svg:height"))
        for side in ("x", "y"):
            del frame.attrib[f"{{{NS['svg']}}}{side}"]
        frame.set(f"{{{NS['draw']}}}transform", transform_of(30, box))

    return _changed_part(data, "content.xml", turn)


def _chart_turn(fmt: str, data: bytes) -> float:
    if fmt == "xlsx":
        return int(_drawing(data).find(".//xdr:graphicFrame/xdr:xfrm", X).get("rot", "0")) / 60_000
    (frame,) = _ods_frames(data)
    return _corner(frame)[2]


_IMPORT_LOSSES = {"xlsx": xlsx_import_losses, "ods": ods_import_losses}


@pytest.mark.parametrize("fmt", ["xlsx", "ods"])
def test_a_turned_chart_comes_in_upright_and_the_kept_file_keeps_its_turn(fmt):
    original = _turned_chart(fmt)
    chart = _the(FORMATS[fmt][1](original), "chart")
    assert (chart.anchor, chart.body.rotation) == (CellAnchor(S1, 5, 1), 0)
    assert kinds(_IMPORT_LOSSES[fmt](original)).get("turn") == 1

    def a_cell_elsewhere(model: WorkbookModel) -> None:
        model.store(model.sheets[S1], 20, 6, {"t": "int", "v": 7})
        model.calculate_loaded()

    edited, lost = _edited(fmt, original, a_cell_elsewhere)
    assert _chart_turn(fmt, edited) == pytest.approx(30)
    assert _PLACE[fmt](edited) == _PLACE[fmt](original)
    assert "turn" not in lost


def test_libreoffice_keeps_the_turn_of_the_kept_ods_chart(tmp_path):
    """Review answer 7: the kept ods opened in LibreOffice, where it is on the machine: the chart is still turned."""

    def a_cell_elsewhere(model: WorkbookModel) -> None:
        model.store(model.sheets[S1], 20, 6, {"t": "int", "v": 7})

    edited, _ = _edited("ods", _turned_chart("ods"), a_cell_elsewhere)
    assert _chart_turn("ods", round_trip(edited, "chart.ods", "ods", tmp_path)) == pytest.approx(30, abs=0.01)


@pytest.mark.parametrize("fmt", ["xlsx", "ods"])
@pytest.mark.parametrize("change", ["move", "resize"])
def test_a_turned_chart_that_is_moved_or_resized_is_written_upright_and_the_export_says_so(fmt, change):
    """Owner, 2026-11-30 (CODE-126): changed, a chart is written as claudia holds it."""

    def changed(model: WorkbookModel) -> None:
        if change == "move":
            _with(model, "chart", anchor=CellAnchor(S1, 8, 3))
        else:
            _with(model, "chart", w=520)

    edited, lost = _edited(fmt, _turned_chart(fmt), changed)
    assert _chart_turn(fmt, edited) == 0
    chart = _the(FORMATS[fmt][1](edited), "chart")
    assert (chart.anchor, chart.body.w) == (
        (CellAnchor(S1, 8, 3), 480) if change == "move" else (CellAnchor(S1, 5, 1), 520)
    )
    assert lost.get("turn") == 1
