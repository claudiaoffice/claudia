"""How the text flows round a floating object, in a docx and in an odt (D1061, D1066).

The model has four modes (:data:`claudia_composes.WRAPS`) and a gap, how far the words keep from the object, in CSS
pixels. Each office format has its own words for them:

* ``over``: docx ``wrapNone`` with ``behindDoc="0"``; odt ``wrap="run-through"`` with ``run-through="foreground"``;
* ``around``: docx ``wrapSquare`` and distances all round; odt ``wrap="parallel"`` and margins all round;
* ``above-below``: docx ``wrapTopAndBottom`` and distances above and below; odt ``wrap="none"`` and margins above and
  below;
* ``behind``: docx ``wrapNone`` with ``behindDoc="1"``; odt ``wrap="run-through"`` with
  ``run-through="background"``.

(ODF's ``wrap="none"`` is *not* "nothing wraps": it keeps the words off both sides of the frame, which is
*above and below*. Until D1066 the export wrote it for every picture and box, and a program that reads it as the
standard says pushed the text down.) What a file says that these words cannot hold (tight wrapping along an outline,
text only on the left or the right) reads as the nearest mode, ``around``."""

from __future__ import annotations

from collections.abc import Mapping

from lxml import etree

from claudia_composes import DEFAULT_WRAP_GAP, MAX_WRAP_GAP, ParagraphAnchor
from claudia_core import VisualObject, frame_changed, turned_extent
from claudia_odf_io import NS
from claudia_odf_io.transform import own_box, place_on, transform_of, turned_in_place
from claudia_opc_io import EMU_PER_PIXEL

_NS_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
_WRAP_TAGS = ("wrapNone", "wrapSquare", "wrapTight", "wrapThrough", "wrapTopAndBottom")
_AROUND_TAGS = ("wrapSquare", "wrapTight", "wrapThrough")


def _wp(name: str) -> str:
    return f"{{{_NS_WP}}}{name}"


def clamped(pixels: int) -> int:
    """``pixels`` as a gap the model accepts."""
    return max(0, min(MAX_WRAP_GAP, pixels))


# ------------------------------------------------------------------------------------------------------------- docx
def _distances(anchor: ParagraphAnchor) -> dict[str, str]:
    """The ``distT`` ``distB`` ``distL`` ``distR`` of a ``wp:anchor`` (EMU_PER_PIXEL): how far the words keep away."""
    around, above_below = anchor.wrap == "around", anchor.wrap == "above-below"
    side = anchor.gap * EMU_PER_PIXEL if around else 0
    vertical = anchor.gap * EMU_PER_PIXEL if around or above_below else 0
    return {"distT": str(vertical), "distB": str(vertical), "distL": str(side), "distR": str(side)}


def docx_wrap_element(anchor: ParagraphAnchor) -> str:
    """The ``wp:wrap…`` element of ``anchor``, written as XML."""
    return {
        "around": '<wp:wrapSquare wrapText="bothSides"/>',
        "above-below": "<wp:wrapTopAndBottom/>",
    }.get(anchor.wrap, "<wp:wrapNone/>")


def docx_frame_open(anchor: ParagraphAnchor, number: int) -> str:
    """The opening tag of the ``wp:anchor`` of a drawing numbered ``number`` that floats as ``anchor`` says."""
    distances = " ".join(f'{name}="{value}"' for name, value in _distances(anchor).items())
    behind = "1" if anchor.wrap == "behind" else "0"
    return (
        f'<wp:anchor {distances} simplePos="0" relativeHeight="{number}" '
        f'behindDoc="{behind}" locked="0" layoutInCell="1" allowOverlap="1">'
    )


def docx_position(anchor: ParagraphAnchor) -> str:
    """The ``wp:positionH`` and ``wp:positionV`` of a ``wp:anchor``: the object's top left corner sits ``dx`` to the
    right of its character and ``dy`` below its line (D1067)."""
    across, down = anchor.dx * EMU_PER_PIXEL, anchor.dy * EMU_PER_PIXEL
    return (
        f'<wp:positionH relativeFrom="character"><wp:posOffset>{across}</wp:posOffset></wp:positionH>'
        f'<wp:positionV relativeFrom="line"><wp:posOffset>{down}</wp:posOffset></wp:positionV>'
    )


def _offset(frame: etree._Element, name: str, relative_from: str) -> int:
    """The ``wp:posOffset`` (pixels) of ``wp:positionH``/``V`` ``name`` when it is measured from ``relative_from``; an
    offset measured from the column, the page or a margin is not one of ours, and reads as none."""
    found = frame.find(_wp(name))
    if found is None or found.get("relativeFrom") != relative_from:
        return 0
    offset = found.find(_wp("posOffset"))
    return round(_int(offset.text if offset is not None else None) / EMU_PER_PIXEL)


def docx_offset_of(frame: etree._Element) -> tuple[int, int]:
    """``(dx, dy)`` a ``wp:anchor`` says: how far its top left corner is from its character, to the right, and from
    its line, down. A ``wp:inline`` has none."""
    if frame.tag != _wp("anchor"):
        return 0, 0
    return _offset(frame, "positionH", "character"), _offset(frame, "positionV", "line")


def docx_set_position(frame: etree._Element, anchor: ParagraphAnchor) -> None:
    """Make an existing ``wp:anchor`` measure its place from the character and the line, as ``anchor`` says."""
    if frame.tag != _wp("anchor"):
        return
    fresh = etree.fromstring(f'<wp:x xmlns:wp="{_NS_WP}">{docx_position(anchor)}</wp:x>')
    old = [child for child in frame if child.tag in (_wp("positionH"), _wp("positionV"))]
    at = list(frame).index(old[0]) if old else (1 if frame.find(_wp("simplePos")) is not None else 0)
    for each in old:
        frame.remove(each)
    for number, element in enumerate(fresh):
        frame.insert(at + number, element)


def docx_wrap_of(frame: etree._Element) -> tuple[str, int]:
    """``(wrap, gap)`` a ``wp:anchor`` (or a ``wp:inline``, which floats over the text in the model) says."""
    if frame.tag != _wp("anchor"):
        return "over", DEFAULT_WRAP_GAP
    kind = next((child.tag for child in frame if child.tag in {_wp(each) for each in _WRAP_TAGS}), _wp("wrapNone"))
    local = etree.QName(kind).localname
    if local in _AROUND_TAGS:
        return "around", clamped(round(_int(frame.get("distL")) / EMU_PER_PIXEL))
    if local == "wrapTopAndBottom":
        return "above-below", clamped(round(_int(frame.get("distT")) / EMU_PER_PIXEL))
    behind = frame.get("behindDoc") in ("1", "true")
    return ("behind" if behind else "over"), DEFAULT_WRAP_GAP


def docx_set_wrap(frame: etree._Element, anchor: ParagraphAnchor) -> None:
    """Make an existing ``wp:anchor`` say what ``anchor`` says about its wrapping: its distances, ``behindDoc`` and its
    ``wp:wrap…`` element, which stays where it is among the others (the schema orders them)."""
    if frame.tag != _wp("anchor"):
        return
    for name, value in _distances(anchor).items():
        frame.set(name, value)
    frame.set("behindDoc", "1" if anchor.wrap == "behind" else "0")
    fresh = etree.fromstring(docx_wrap_element(anchor).replace("/>", f' xmlns:wp="{_NS_WP}"/>'))
    old = [child for child in frame if child.tag in {_wp(each) for each in _WRAP_TAGS}]
    if old:
        frame.replace(old[0], fresh)
        for extra in old[1:]:
            frame.remove(extra)
        return
    after = frame.find(_wp("effectExtent"))
    after = after if after is not None else frame.find(_wp("extent"))
    frame.insert(len(frame) if after is None else list(frame).index(after) + 1, fresh)


def docx_effect_extent(w: int, h: int, rotation: int, line_width: int = 0) -> tuple[int, int, int, int]:
    """The ``l``, ``t``, ``r`` and ``b`` (EMU) of the ``wp:effectExtent`` of a drawing ``w`` by ``h`` EMU turned by
    ``rotation`` degrees with a line ``line_width`` EMU wide (D1226, D1725): how far the box that holds the turned frame
    reaches beyond the frame, and half the line, on each side, as LibreOffice writes it (so Word wraps the words round
    the box, not round the unturned frame). Whole EMU, from :func:`~claudia_core.turned_extent` (D910), never less
    than 0. An upright drawing has none, as claudia has always written it."""
    if rotation % 360 == 0:
        return 0, 0, 0, 0
    out_w, out_h = turned_extent(w, h, rotation)
    side = max(0, -(-(out_w - w + line_width) // 2))
    top = max(0, -(-(out_h - h + line_width) // 2))
    return side, top, side, top


def docx_effect_extent_element(extent: tuple[int, int, int, int]) -> str:
    """The ``wp:effectExtent`` of ``extent`` (:func:`docx_effect_extent`), written as XML."""
    return '<wp:effectExtent l="{}" t="{}" r="{}" b="{}"/>'.format(*extent)


def docx_set_effect_extent(frame: etree._Element, extent: tuple[int, int, int, int]) -> None:
    """Make an existing ``wp:anchor`` or ``wp:inline`` say ``extent`` in its ``wp:effectExtent``, made after its
    ``wp:extent`` when it has none (the schema orders them)."""
    found = frame.find(_wp("effectExtent"))
    if found is None:
        extent_element = frame.find(_wp("extent"))
        found = etree.Element(_wp("effectExtent"))
        frame.insert(len(frame) if extent_element is None else list(frame).index(extent_element) + 1, found)
    for side, value in zip(("l", "t", "r", "b"), extent, strict=True):
        found.set(side, str(value))


def _int(value: str | None) -> int:
    try:
        return int(value or 0)
    except ValueError:
        return 0


# -------------------------------------------------------------------------------------------------------------- odt
#: ``style:wrap`` and ``style:run-through`` of each mode.
_ODF = {
    "over": ("run-through", "foreground"),
    "around": ("parallel", "foreground"),
    "above-below": ("none", "foreground"),
    "behind": ("run-through", "background"),
}
_ODF_AROUND = {"parallel", "dynamic", "left", "right", "biggest"}


def odf_name(base: str, anchor: ParagraphAnchor) -> str:
    """The name of the graphic style that ``base`` (the style of a picture or a box) is given to wrap as ``anchor``
    says: ``base`` itself where the words stay over the text, else ``base`` and the mode, and the gap if it is not the
    usual one."""
    if anchor.wrap == "over":
        return base
    gap = "" if anchor.gap == DEFAULT_WRAP_GAP else f"_{anchor.gap}"
    return f"{base}_{anchor.wrap.replace('-', '_')}{gap}"


def odf_attributes(anchor: ParagraphAnchor) -> str:
    """``style:wrap``, ``style:run-through`` and the margins of the graphic properties for ``anchor``."""
    wrap, through = _ODF[anchor.wrap]
    cm = f"{anchor.gap / 96 * 2.54:.3f}cm"
    margins = ""
    if anchor.wrap == "around":
        margins = f'fo:margin-left="{cm}" fo:margin-right="{cm}" fo:margin-top="{cm}" fo:margin-bottom="{cm}"'
    elif anchor.wrap == "above-below":
        margins = f'fo:margin-left="0cm" fo:margin-right="0cm" fo:margin-top="{cm}" fo:margin-bottom="{cm}"'
    return f'style:wrap="{wrap}" style:run-through="{through}" {margins}'.strip()


def odf_wrap_of(properties: Mapping[str, str]) -> tuple[str, int]:
    """``(wrap, gap)`` the graphic properties of a frame say (by ``prefix:name``, as the readers collect them)."""
    wrap = properties.get("style:wrap")
    if wrap in _ODF_AROUND:
        return "around", clamped(round(_length_px(properties.get("fo:margin-left", properties.get("fo:margin")))))
    if wrap == "none":
        return "above-below", clamped(round(_length_px(properties.get("fo:margin-top", properties.get("fo:margin")))))
    if wrap == "run-through" and properties.get("style:run-through") == "background":
        return "behind", DEFAULT_WRAP_GAP
    return "over", DEFAULT_WRAP_GAP


def _length_px(text: str | None) -> float:
    """A length of an odf attribute (``0.212cm``, ``2mm``, ``0.1in``, ``6pt``, ``8px``; the first of several) in CSS
    pixels."""
    if not text:
        return 0.0
    first = text.split()[0]
    for unit, per_inch in (("cm", 2.54), ("mm", 25.4), ("in", 1.0), ("pt", 72.0), ("px", 96.0)):
        if first.endswith(unit):
            try:
                return float(first[: -len(unit)]) / per_inch * 96
            except ValueError:
                return 0.0
    return 0.0


#: Where a frame of ours stands: ``svg:x`` right of its character and ``svg:y`` measured from its line. LibreOffice
#: (and so every file it writes) counts ``svg:y`` against a *line* **upwards**: an object 40 px below its line has
#: ``svg:y="-0.4165in"`` there (checked with LibreOffice 24.2, which also draws ours this way and writes it back
#: unchanged), so :func:`odf_place` writes ``-dy`` and :func:`odf_offset_of` reads it back (D1067).
ODF_POSITION = (
    'style:horizontal-pos="from-left" style:horizontal-rel="char" style:vertical-pos="from-top" '
    'style:vertical-rel="line"'
)
_PX = 96
_CM = 2.54


def _cm(pixels: float) -> str:
    """A length in pixels as centimetres, to four places."""
    text = f"{pixels / _PX * _CM:.4f}".rstrip("0").rstrip(".")
    return f"{text or '0'}cm"


def odf_place(element: etree._Element, w: int, h: int, rotation: int, *, dx: int = 0, dy: int = 0) -> None:
    """Give a frame or a shape its size, its turn and its place ``(dx, dy)`` off the character it hangs from, in the
    attributes where the format keeps them: ``svg:x`` and ``svg:y`` for one that is not turned, a ``draw:transform``
    for one that is. ``svg:y`` is counted upwards from the line, see :data:`ODF_POSITION`."""
    element.set(f"{{{NS['svg']}}}width", _cm(w))
    element.set(f"{{{NS['svg']}}}height", _cm(h))
    turn = transform_of(rotation, (dx / _PX * _CM, -dy / _PX * _CM, w / _PX * _CM, h / _PX * _CM))
    transform, x, y = (f"{{{NS['draw']}}}transform", f"{{{NS['svg']}}}x", f"{{{NS['svg']}}}y")
    if turn is None:
        element.set(x, _cm(dx))
        element.set(y, _cm(-dy))
        element.attrib.pop(transform, "")
    else:
        element.set(transform, turn)
        element.attrib.pop(x, "")
        element.attrib.pop(y, "")


def odf_offset_of(element: etree._Element, properties: Mapping[str, str]) -> tuple[int, int]:
    """``(dx, dy)`` of a frame or a shape: its top left corner (before it is turned) from its character and its line.
    A place measured from anything else (the paragraph, the page) is not one of ours, and reads as none."""
    own = own_box(element)
    x, y = ((own.x or 0.0) / _CM * _PX, (own.y or 0.0) / _CM * _PX) if own.angle is not None else (0.0, 0.0)
    horizontal = (properties.get("style:horizontal-pos"), properties.get("style:horizontal-rel"))
    vertical = (properties.get("style:vertical-pos"), properties.get("style:vertical-rel"))
    from_char, from_line = horizontal == ("from-left", "char"), vertical == ("from-top", "line")
    return (round(x) if from_char else 0), (-round(y) if from_line else 0)


def odf_reframe(element: etree._Element, before: VisualObject, after: VisualObject, wraps: WrapStyles) -> None:
    """Give ``element`` (a copy of a frame or a shape of a kept file) what the person changed of its frame and its
    wrapping from ``before`` to ``after`` (D1720): a move puts it where claudia holds it, measured from its character
    and line (D1067); a turn or a new size alone keeps the corner it has in the file, so it turns about the centre it
    has there, whatever its place is measured from, and keeps its style (D1724)."""
    change = frame_changed(before, after)
    anchor, body = after.anchor, after.body
    wrapped = (anchor.wrap, anchor.gap) != (before.anchor.wrap, before.anchor.gap)
    if wrapped or change.moved:
        wraps.give(element, anchor, wrap=wrapped, position=change.moved)
    if change.moved:
        odf_place(element, body.w, body.h, body.rotation, dx=anchor.dx, dy=anchor.dy)
    elif change.resized or change.turned:
        size = (body.w / _PX * _CM, body.h / _PX * _CM) if change.resized else None
        place_on(element, turned_in_place(element, body.rotation, size))


def odf_wrap_style_xml(
    name: str, anchor: ParagraphAnchor, parent: str | None = None, *, wrap: bool = True, position: bool = False
) -> str:
    """A graphic style called ``name`` that says only how the words flow round a frame as ``anchor`` says (when
    ``wrap``) and that its place is measured from its character and line (when ``position``), on top of its
    ``parent``'s look (a file's own style for a frame it has, kept as it is)."""
    inherits = f' style:parent-style-name="{parent}"' if parent else ""
    said = " ".join(part for part in (odf_attributes(anchor) if wrap else "", ODF_POSITION if position else "") if part)
    return (
        f'<style:style xmlns:style="{NS["style"]}" xmlns:fo="{NS["fo"]}" style:name="{name}" '
        f'style:family="graphic"{inherits}><style:graphic-properties {said}/></style:style>'
    )


class WrapStyles:
    """The graphic styles a kept file needs for frames whose wrapping changed: one for each wrapping and each style
    the frame had, based on that style, so its look stays as it was."""

    def __init__(self, taken: set[str] | None = None) -> None:
        self.taken = taken if taken is not None else set()
        self.new: dict[str, bytes] = {}  # by name

    def give(
        self, element: etree._Element, anchor: ParagraphAnchor, *, wrap: bool = True, position: bool = False
    ) -> None:
        """Make ``element`` (a frame or a shape, a copy of the file's) wrap as ``anchor`` says (when ``wrap``) and have
        its place measured from its character and line (when ``position``, D1067)."""
        key = f"{{{NS['draw']}}}style-name"
        parent = element.get(key)
        said = ([f"{anchor.wrap.replace('-', '_')}_{anchor.gap}"] if wrap else []) + (["at"] if position else [])
        name = f"{parent or 'Claudia_20_wrap'}_{'_'.join(said)}"
        if name not in self.taken:
            self.taken.add(name)
            self.new[name] = odf_wrap_style_xml(name, anchor, parent, wrap=wrap, position=position).encode()
        element.set(key, name)


__all__ = [
    "clamped",
    "docx_effect_extent",
    "docx_effect_extent_element",
    "docx_set_effect_extent",
    "docx_frame_open",
    "docx_offset_of",
    "docx_position",
    "docx_set_position",
    "docx_set_wrap",
    "docx_wrap_element",
    "docx_wrap_of",
    "ODF_POSITION",
    "WrapStyles",
    "odf_attributes",
    "odf_name",
    "odf_offset_of",
    "odf_place",
    "odf_reframe",
    "odf_wrap_of",
    "odf_wrap_style_xml",
]
