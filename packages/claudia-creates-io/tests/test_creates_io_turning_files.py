"""Turned objects of a pptx or an odp through claudia (E10.32; D1720 to D1722; CODE-119, CODE-123 to CODE-125).

The scenarios of ``claudiaoffice-log/specs/objects/turning-files.feature`` that concern a deck: a kept file changes only
where the person changed it, pptx and odp read a turned object alike, and a flip is reported and kept."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from io import BytesIO

import pytest
from claudia_creates_io import (
    PPTX,
    apply_edits_to_odp,
    apply_edits_to_pptx,
    odp_import_losses,
    odp_to_slides,
    pptx_import_losses,
    pptx_to_slides,
)
from claudia_office_io import ExportJob, Kept, LossLog
from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu

from claudia_core import SLIDE_HEIGHT, SLIDE_WIDTH, VisualObject, blank_png, nudge_into, paragraph_for
from claudia_creates import SlideAnchor, SlideModel
from claudia_odf_io import NS, new_package, own_box, transform_of
from claudia_opc_io import DRAWINGML, read_parts
from claudia_test_documents.libreoffice import round_trip

#: EMU in one unit of a 16:9 slide 12192000 EMU wide, as PowerPoint makes it.
_UNIT = 12_192_000 // SLIDE_WIDTH
_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_XFRM = etree.XPath("./p:spPr/a:xfrm", namespaces={"p": _P, **DRAWINGML})
#: Centimetres in one unit of a 28 cm wide slide.
_CM = 28 / SLIDE_WIDTH


# -- making and reading the files ------------------------------------------------------------------------------------
def _pptx(build, layout: int = 6) -> bytes:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12_192_000), Emu(6_858_000)
    build(prs.slides.add_slide(prs.slide_layouts[layout]))
    out = BytesIO()
    prs.save(out)
    return out.getvalue()


def _box(slide, x: int, y: int, w: int, h: int, rotation: float = 0, words: str = "Turned"):
    """A text box at ``x``, ``y`` EMU, ``w`` by ``h`` EMU, turned ``rotation`` degrees."""
    box = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h))
    box.text_frame.text = words
    box.rotation = rotation
    return box


def _rectangle(slide, units: tuple[int, int, int, int], rotation: float, kind=MSO_SHAPE.RECTANGLE):
    shape = slide.shapes.add_shape(kind, *(Emu(value * _UNIT) for value in units))
    shape.rotation = rotation
    return shape


def _flip(shape, side: str) -> None:
    _XFRM(shape._element)[0].set(side, "1")


def _frames(data: bytes) -> list[dict[str, str]]:
    """The ``a:xfrm`` of every text box, shape and picture of the first slide, as its attributes and those of its
    ``a:off`` and ``a:ext``."""
    root = etree.fromstring(read_parts(data)["ppt/slides/slide1.xml"])
    found = []
    for shape in root.iter(f"{{{_P}}}sp", f"{{{_P}}}pic"):
        transforms = _XFRM(shape)
        if not transforms:
            found.append({})
            continue
        transform = transforms[0]
        said = dict(transform.attrib)
        for child in transform:
            said.update({f"{etree.QName(child).localname}.{key}": value for key, value in child.attrib.items()})
        found.append(said)
    return found


def _words(data: bytes) -> list[str]:
    return [shape.text_frame.text for shape in Presentation(BytesIO(data)).slides[0].shapes if shape.has_text_frame]


def _retext(model: SlideModel, object_id: str, text: str) -> None:
    old = model.objects[object_id]
    paragraph = paragraph_for(object_id, old.body.paragraph.style, text)
    model.replace_object(VisualObject(replace(old.body, paragraph=paragraph), old.anchor))


def _redescribe(model: SlideModel, object_id: str, text: str) -> None:
    old = model.objects[object_id]
    model.replace_object(VisualObject(replace(old.body, description=text), old.anchor))


def _turn(model: SlideModel, object_id: str, rotation: int) -> None:
    old = model.objects[object_id]
    model.replace_object(VisualObject(replace(old.body, rotation=rotation), old.anchor))


def _move(model: SlideModel, object_id: str, x: int, y: int) -> None:
    old = model.objects[object_id]
    model.replace_object(VisualObject(old.body, SlideAnchor(old.anchor.slide, x, y)))


def _edited(original: bytes, change, read=pptx_to_slides, patch=apply_edits_to_pptx) -> tuple[bytes, LossLog]:
    baseline, current, losses = read(original), read(original), LossLog()
    change(current)
    return patch(original, baseline, current, losses=losses), losses


def _kinds(losses) -> dict[str, int]:
    return {loss.kind: loss.count for loss in (losses.result() if isinstance(losses, LossLog) else losses)}


def _frame(model: SlideModel, object_id: str = "o1") -> tuple[int, int, int, int, int]:
    obj = model.objects[object_id]
    return obj.anchor.x, obj.anchor.y, obj.body.w, obj.body.h, obj.body.rotation


def _odp(*elements: str, pictures: bool = False) -> bytes:
    """A 28 × 15.75 cm deck of one page with ``elements`` on it (a picture's ``Pictures/a.png`` when asked)."""
    declared = " ".join(f'xmlns:{prefix}="{uri}"' for prefix, uri in NS.items() if prefix != "xml")
    styles = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<office:document-styles {declared} office:version="1.3">'
        '<office:automatic-styles><style:page-layout style:name="PM1"><style:page-layout-properties '
        'fo:page-width="28cm" fo:page-height="15.75cm"/></style:page-layout></office:automatic-styles>'
        '<office:master-styles><style:master-page style:name="Default" style:page-layout-name="PM1"/>'
        "</office:master-styles></office:document-styles>"
    )
    content = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<office:document-content {declared} office:version="1.3">'
        '<office:body><office:presentation><draw:page draw:name="page1" draw:master-page-name="Default">'
        f"{''.join(elements)}</draw:page></office:presentation></office:body></office:document-content>"
    )
    extra = {"Pictures/a.png": (blank_png(400, 200), "image/png")} if pictures else None
    return new_package("presentation", content.encode(), styles.encode(), extra=extra)


def _turned_rect(units: tuple[int, int, int, int], rotation: int) -> str:
    """A rectangle at ``units`` of the slide turned ``rotation`` degrees, as LibreOffice writes one."""
    x, y, w, h = (value * _CM for value in units)
    transform = transform_of(rotation, (x, y, w, h))
    return f'<draw:rect svg:width="{w}cm" svg:height="{h}cm" draw:transform="{transform}"/>'


def _drawn(data: bytes) -> list[etree._Element]:
    """The drawn things of the first page of an odp."""
    page = etree.fromstring(read_parts(data)["content.xml"]).find(".//draw:page", NS)
    assert page is not None
    return [child for child in page if isinstance(child.tag, str) and etree.QName(child).namespace == NS["draw"]]


def _placed(data: bytes) -> list[tuple[str, ...]]:
    """Where each drawn thing of the first page of an odp is: its size and its place or transform."""
    root = etree.fromstring(read_parts(data)["content.xml"])
    names = ("svg:x", "svg:y", "svg:width", "svg:height", "draw:transform")
    page = root.find(".//draw:page", NS)
    assert page is not None
    return [
        tuple(child.get(f"{{{NS[name.split(':')[0]]}}}{name.split(':')[1]}") or "" for name in names)
        for child in page
        if isinstance(child.tag, str)
    ]


# -- a kept file changes only where I changed it ----------------------------------------------------------------------
def _pptx_turned_text_and_picture() -> bytes:
    """A turned text box and a turned picture, at places and sizes that are no whole units of a slide (as PowerPoint
    places them)."""

    def build(slide) -> None:
        _box(slide, 1_234_567, 2_345_678, 3_048_001, 762_003, 30)
        picture = slide.shapes.add_picture(
            BytesIO(blank_png(400, 200)), Emu(7_000_001), Emu(1_500_003), Emu(3_048_000), Emu(1_524_000)
        )
        picture.rotation = 30

    return _pptx(build)


_ODP_TURNED = (
    '<draw:frame draw:style-name="gr1" svg:width="7.001cm" svg:height="1.763cm" '
    'draw:transform="rotate (-0.523598775598299) translate (2.929cm 1.2cm)"><draw:text-box><text:p>Turned</text:p>'
    "</draw:text-box></draw:frame>"
    '<draw:frame svg:width="7cm" svg:height="3.5cm" draw:transform="rotate (-0.523598775598299) translate (14.25cm '
    '2.4cm)"><draw:image xlink:href="Pictures/a.png"/></draw:frame>'
)


@pytest.mark.must_not_break("E10.32")
@pytest.mark.parametrize(
    ("original", "read", "patch", "placed"),
    [
        pytest.param(_pptx_turned_text_and_picture(), pptx_to_slides, apply_edits_to_pptx, _frames, id="pptx"),
        pytest.param(_odp(_ODP_TURNED, pictures=True), odp_to_slides, apply_edits_to_odp, _placed, id="odp"),
    ],
)
def test_a_turned_object_of_a_kept_deck_stays_as_the_file_had_it(original, read, patch, placed):
    """The key risk of E10.32: an export of an imported deck moves or turns what the person did not move or turn."""

    def other_words_and_description(model: SlideModel) -> None:
        _retext(model, "o1", "Other words")
        _redescribe(model, "o2", "A picture that says something")

    edited, _ = _edited(original, other_words_and_description, read, patch)
    assert placed(edited) == placed(original)
    again = read(edited)
    assert again.objects["o1"].body.paragraph.text == "Other words"
    assert again.objects["o2"].body.description == "A picture that says something"


def test_libreoffice_reads_a_kept_odp_turned_object_where_the_file_had_it(tmp_path):
    """Review answer 7: where LibreOffice is on the machine, the kept odp is opened in it, and what it makes of the two
    turned objects is what it makes of them in the original."""
    original = _odp(_ODP_TURNED, pictures=True)

    def other_words_and_description(model: SlideModel) -> None:
        _retext(model, "o1", "Other words")
        _redescribe(model, "o2", "A picture that says something")

    edited, _ = _edited(original, other_words_and_description, odp_to_slides, apply_edits_to_odp)
    before = round_trip(original, "deck.odp", "odp", tmp_path / "before")
    after = round_trip(edited, "deck.odp", "odp", tmp_path / "after")
    boxes = [[own_box(element) for element in _drawn(data)] for data in (before, after)]
    flat = [[value for b in found for value in (b.x, b.y, b.w, b.h, b.angle)] for found in boxes]
    assert flat[1] == pytest.approx(flat[0], abs=0.01)
    assert [round(b.angle or 0) for b in boxes[1]] == [30, 30]


# -- CODE-119: an object read upright keeps the file's turn -----------------------------------------------------------
def _too_large_to_turn() -> bytes:
    """A text box 1200 × 700 units turned by 45°: turned so, it cannot lie on a slide of 1600 × 900 (by 10° it can)."""
    return _pptx(lambda slide: _box(slide, 200 * _UNIT, 100 * _UNIT, 1200 * _UNIT, 700 * _UNIT, 45))


def test_an_object_read_upright_keeps_the_files_turn_when_its_words_change():
    original = _too_large_to_turn()
    assert _frame(pptx_to_slides(original)) == (200, 100, 1200, 700, 0)
    assert _kinds(pptx_import_losses(original)) == {"turn": 1}
    edited, losses = _edited(original, lambda model: _retext(model, "o1", "New words"))
    assert _words(edited) == ["New words"]
    assert _frames(edited) == _frames(original)
    assert _frames(edited)[0]["rot"] == str(45 * 60_000)
    assert "turn" not in _kinds(losses)


def test_turning_an_object_read_upright_writes_my_turn():
    edited, losses = _edited(_too_large_to_turn(), lambda model: _turn(model, "o1", 10))
    assert _frames(edited)[0]["rot"] == str(10 * 60_000)
    assert "turn" not in _kinds(losses)


@pytest.mark.parametrize("change", ["move", "resize"])
def test_moving_an_object_read_upright_writes_it_upright_and_says_so(change):
    """Owner, 2026-11-30 (CODE-119): moved or made another size, it is written as claudia holds it."""

    def moved(model: SlideModel) -> None:
        if change == "move":
            _move(model, "o1", 60, 70)
        else:
            old = model.objects["o1"]
            model.replace_object(VisualObject(replace(old.body, w=1100), old.anchor))

    edited, losses = _edited(_too_large_to_turn(), moved)
    frame = _frames(edited)[0]
    assert "rot" not in frame or frame["rot"] == "0"
    assert _frame(pptx_to_slides(edited)) == ((60, 70, 1200, 700, 0) if change == "move" else (200, 100, 1100, 700, 0))
    assert _kinds(losses) == {"turn": 1}


def test_a_words_only_edit_leaves_a_nudged_object_where_the_file_has_it():
    """Folded into CODE-119: a turned shape nudged onto the slide on import stays where the file has it."""
    original = _pptx(lambda slide: _rectangle(slide, (0, 0, 400, 200), 30))
    edited, _ = _edited(original, lambda model: _retext(model, "o1", "Words"))
    assert _frames(edited) == _frames(original)


# -- CODE-124: pptx and odp read a turned object alike ----------------------------------------------------------------
def _same_deck(units: tuple[int, int, int, int], rotation: int) -> dict[str, bytes]:
    return {
        "pptx": _pptx(lambda slide: _rectangle(slide, units, rotation)),
        "odp": _odp(_turned_rect(units, rotation)),
    }


_IMPORT = {"pptx": (pptx_to_slides, pptx_import_losses), "odp": (odp_to_slides, odp_import_losses)}


@pytest.mark.parametrize("format_", ["pptx", "odp"])
def test_a_turned_object_that_sticks_out_is_moved_in_in_either_format(format_):
    # 400 × 200 at the top left, turned by 30°: its outline reaches above the slide and left of it
    data = _same_deck((0, 0, 400, 200), 30)[format_]
    read, lost = _IMPORT[format_]
    nudged = nudge_into(0, 0, 400, 200, 30, SLIDE_WIDTH, SLIDE_HEIGHT)
    assert nudged is not None and nudged != (0, 0)
    x, y, w, h, rotation = _frame(read(data))
    assert (w, h, rotation) == (400, 200, 30)
    assert abs(x - nudged[0]) <= 1 and abs(y - nudged[1]) <= 1
    assert _kinds(lost(data)) == {}


@pytest.mark.parametrize("format_", ["pptx", "odp"])
def test_a_turned_object_that_can_never_fit_comes_in_upright_in_either_format(format_):
    data = _same_deck((50, 50, 1500, 800), 45)[format_]
    read, lost = _IMPORT[format_]
    assert _frame(read(data)) == (50, 50, 1500, 800, 0)
    assert _kinds(lost(data)) == {"turn": 1}


def test_an_odp_object_read_upright_keeps_its_transform_until_it_is_moved():
    """Folded in: the odp patch takes off a transform the file has and the model does not (D1720)."""
    other = '<draw:rect svg:x="1cm" svg:y="1cm" svg:width="2cm" svg:height="2cm"/>'
    original = _odp(_turned_rect((50, 50, 1500, 800), 45), other)
    elsewhere, _ = _edited(original, lambda model: _move(model, "o2", 200, 200), odp_to_slides, apply_edits_to_odp)
    assert _placed(elsewhere)[0] == _placed(original)[0]
    moved, losses = _edited(original, lambda model: _move(model, "o1", 60, 40), odp_to_slides, apply_edits_to_odp)
    assert _placed(moved)[0][-1] == ""  # (no transform: upright)
    assert _frame(odp_to_slides(moved)) == (60, 40, 1500, 800, 0)
    assert _kinds(losses) == {"turn": 1}


# -- CODE-123: an empty placeholder is no lost turn -------------------------------------------------------------------
def test_an_empty_placeholder_is_no_lost_turn():
    def build(slide) -> None:
        title = slide.shapes.title
        title.left, title.top, title.width, title.height = (Emu(value * _UNIT) for value in (50, 50, 1500, 800))
        title.rotation = 45

    data = _pptx(build, layout=5)  # "Title Only": a title placeholder and nothing else
    assert "turn" not in _kinds(pptx_import_losses(data))


# -- CODE-125: a flip is reported, and kept ----------------------------------------------------------------------------
def _flipped() -> bytes:
    def build(slide) -> None:
        _flip(_rectangle(slide, (100, 100, 300, 200), 0, MSO_SHAPE.ISOSCELES_TRIANGLE), "flipV")
        _flip(_box(slide, 800 * _UNIT, 100 * _UNIT, 400 * _UNIT, 100 * _UNIT), "flipH")

    return _pptx(build)


def test_a_flipped_shape_comes_in_unflipped_and_the_kept_file_keeps_the_flip():
    original = _flipped()
    model = pptx_to_slides(original)
    assert [(obj.body.kind, obj.body.rotation) for obj in model.objects.values()] == [("shape", 0), ("text", 0)]
    assert _kinds(pptx_import_losses(original)) == {"flip": 2}
    edited, losses = _edited(original, lambda model: _retext(model, "o2", "Other words"))
    triangle, box = _frames(edited)
    assert (triangle.get("flipV"), box.get("flipH")) == ("1", "1")
    assert _words(edited)[1] == "Other words"
    assert "flip" not in _kinds(losses)


@pytest.mark.parametrize("change", ["move", "resize", "turn"])
def test_a_flipped_object_that_is_changed_is_written_unflipped_and_the_export_says_so(change):
    def changed(model: SlideModel) -> None:
        old = model.objects["o1"]
        if change == "move":
            _move(model, "o1", 120, 110)
        elif change == "resize":
            model.replace_object(VisualObject(replace(old.body, w=320), old.anchor))
        else:
            _turn(model, "o1", 15)

    edited, losses = _edited(_flipped(), changed)
    assert "flipV" not in _frames(edited)[0]
    assert _frames(edited)[1].get("flipH") == "1"
    assert _kinds(losses) == {"flip": 1}


def test_the_pptx_format_says_what_the_patch_itself_lost():
    """D1722: what the patch could not keep is in what the export answers, as with the other formats."""
    original = _flipped()
    baseline, current = pptx_to_slides(original), pptx_to_slides(original)
    _move(current, "o1", 50, 50)
    job = ExportJob(
        state=current.serialize(), kept=Kept(original, baseline.serialize(), hashlib.sha256(original).hexdigest())
    )
    exported = PPTX.write(job)
    assert exported.patched
    assert _kinds(exported.losses) == {"flip": 1}


def test_a_flipped_and_turned_text_box_keeps_its_turning_angle_and_only_the_flip_is_lost():
    original = _pptx(lambda slide: _flip(_box(slide, 800 * _UNIT, 300 * _UNIT, 400 * _UNIT, 100 * _UNIT, 30), "flipH"))
    assert _frame(pptx_to_slides(original)) == (800, 300, 400, 100, 30)
    assert _kinds(pptx_import_losses(original)) == {"flip": 1}


def test_a_flipped_picture_is_refused_as_before():
    def build(slide) -> None:
        picture = slide.shapes.add_picture(BytesIO(blank_png(400, 200)), *(Emu(v * _UNIT) for v in (1, 1, 400, 200)))
        _flip(picture, "flipH")

    data = _pptx(build)
    assert pptx_to_slides(data).objects == {}
    assert _kinds(pptx_import_losses(data)) == {"picture": 1}
