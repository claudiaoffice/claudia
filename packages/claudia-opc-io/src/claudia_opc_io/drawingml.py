"""What a DrawingML drawing says of itself, the same in a docx, an xlsx and a pptx (D464, D1478): how it is turned,
whether it is cropped, which part a picture draws and whether it is decorative. Each format finds these elements where
it keeps them (``wp:docPr`` or ``xdr:cNvPr``, ``pic:spPr`` or ``xdr:spPr``) and asks here what they say."""

from __future__ import annotations

from lxml import etree

#: The namespaces of the parts of a drawing every format shares.
DRAWINGML = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "asvg": "http://schemas.microsoft.com/office/drawing/2016/SVG/main",
    "adec": "http://schemas.microsoft.com/office/drawing/2017/decorative",
}
#: English Metric Units in a pixel (at 96 to the inch).
EMU_PER_PIXEL = 9525
#: A turn is said in sixty thousandths of a degree.
ANGLE = 60000
#: How Office 2016 and later draw an SVG: the SVG itself, beside an ordinary picture as its fallback.
SVG_URI = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
#: The mark that says a drawing is decorative (Office 2019 and later).
DECORATIVE_URI = "{C183D7F6-B498-43B3-948B-1728B52AA6E4}"
_SIDES = ("l", "t", "r", "b")
# (compiled: an element of python-docx has an ``xpath`` of its own, which takes no namespaces)
_SVG = etree.XPath("./a:extLst/a:ext/asvg:svgBlip/@r:embed", namespaces=DRAWINGML)
_DECORATIVE = etree.XPath("./a:extLst/a:ext/adec:decorative/@val", namespaces=DRAWINGML)


def flipped(transform: etree._Element | None) -> bool:
    """Does an ``a:xfrm`` flip its drawing (``flipH`` or ``flipV``)? Claudia has no flip (D1722)."""
    return transform is not None and any(transform.get(side) in ("1", "true") for side in ("flipH", "flipV"))


def turning_angle(transform: etree._Element | None) -> int:
    """The whole degrees (clockwise, 0 to 359) an ``a:xfrm`` turns by, whether or not it flips the drawing too; 0 for
    none or for a turn that is no number."""
    if transform is None:
        return 0
    try:
        return round(int(transform.get("rot", "0")) / ANGLE) % 360
    except ValueError:
        return 0


def turn_of(transform: etree._Element | None) -> int | None:
    """The whole degrees (clockwise, 0 to 359) an ``a:xfrm`` turns by; ``None`` when it flips the drawing."""
    return None if flipped(transform) else turning_angle(transform)


def transform_in(properties: etree._Element, cx: int | str, cy: int | str) -> etree._Element:
    """The ``a:xfrm`` of a shape's properties (an ``spPr``), made as their first child, at no offset and ``cx`` by
    ``cy`` EMU, when they have none: Word and Excel write some drawings without one (D1725)."""
    transform = properties.find(f"{_A}xfrm")
    if transform is None:
        transform = etree.Element(f"{_A}xfrm")
        etree.SubElement(transform, f"{_A}off", x="0", y="0")
        etree.SubElement(transform, f"{_A}ext", cx=str(cx), cy=str(cy))
        properties.insert(0, transform)
    return transform


def set_turn(transform: etree._Element, rotation: int) -> None:
    """Turn an ``a:xfrm`` by ``rotation`` whole degrees clockwise (sixty thousandths of a degree); an upright one has
    no ``rot``."""
    if rotation % 360:
        transform.set("rot", str(rotation % 360 * ANGLE))
    elif "rot" in transform.attrib:
        del transform.attrib["rot"]


def unflip(transform: etree._Element | None) -> bool:
    """Take the flip off an ``a:xfrm``; whether it had one (D1722: a changed object is written as claudia holds it)."""
    had = flipped(transform)
    if transform is not None:
        for side in ("flipH", "flipV"):
            if side in transform.attrib:
                del transform.attrib[side]
    return had


def cropped(source: etree._Element | None) -> bool:
    """Does the ``a:srcRect`` of a picture cut something off it?"""
    return source is not None and any(int(source.get(side, "0") or 0) for side in _SIDES)


def shown_part(blip: etree._Element) -> str:
    """The relationship of the part a picture draws (its ``a:blip``): its SVG when it has one beside the ordinary
    picture, else the picture itself."""
    found = _SVG(blip)
    return str(found[0]) if isinstance(found, list) and found else blip.get(f"{{{DRAWINGML['r']}}}embed", "")


def mark_decorative(properties: etree._Element) -> None:
    """Give a drawing's ``docPr`` or ``cNvPr`` Office's mark of a decorative one, and no description."""
    properties.set("descr", "")
    ext = etree.SubElement(etree.SubElement(properties, f"{{{DRAWINGML['a']}}}extLst"), f"{{{DRAWINGML['a']}}}ext")
    ext.set("uri", DECORATIVE_URI)
    etree.SubElement(ext, f"{{{DRAWINGML['adec']}}}decorative", nsmap={"adec": DRAWINGML["adec"]}).set("val", "1")


def add_svg(blip: etree._Element, rid: str) -> None:
    """Put the SVG the relationship ``rid`` points at beside the picture of ``blip``, as Office 2016 and later draw it
    (the picture itself is the fallback of programs that do not)."""
    a = DRAWINGML["a"]
    ext = etree.SubElement(etree.SubElement(blip, f"{{{a}}}extLst"), f"{{{a}}}ext", uri=SVG_URI)
    svg = etree.SubElement(ext, f"{{{DRAWINGML['asvg']}}}svgBlip", nsmap={"asvg": DRAWINGML["asvg"]})
    svg.set(f"{{{DRAWINGML['r']}}}embed", rid)


def is_decorative(properties: etree._Element | None) -> bool:
    """Does the drawing's ``docPr`` or ``cNvPr`` carry Office's mark of a decorative one?"""
    if properties is None:
        return False
    return "1" in _DECORATIVE(properties)  # type: ignore[operator]


# -- the look of a shape (D465, D1479) ---------------------------------------------------------------------------------
#: The colour a file gives a fill or a line that is not a plain colour (a theme's, a gradient): it is not any colour.
UNKNOWN: tuple[int, int, int] = (-1, -1, -1)
#: A line is this many EMU wide to the point.
EMU_PER_POINT = 12700
#: The name DrawingML gives the outline of each shape of the model, and back.
PRESET = {"circle": "ellipse", "rectangle": "rect", "triangle": "triangle"}
SHAPE_OF = {preset: shape for shape, preset in PRESET.items()}
_A = f"{{{DRAWINGML['a']}}}"

Colour = tuple[int, int, int] | None


def solid(colour: Colour) -> str:
    """The fill of a shape for ``colour`` (``None``: none)."""
    if colour is None:
        return "<a:noFill/>"
    return f'<a:solidFill><a:srgbClr val="{colour[0]:02X}{colour[1]:02X}{colour[2]:02X}"/></a:solidFill>'


def outline(colour: Colour, width: int) -> str:
    """The line round a shape: ``colour`` (``None``: none), ``width`` EMU wide."""
    return f'<a:ln w="{width}">{solid(colour)}</a:ln>' if colour else "<a:ln><a:noFill/></a:ln>"


def _colour_in(properties: etree._Element | None) -> Colour:
    """The colour of the ``a:solidFill`` of ``properties``: ``None`` for none or ``a:noFill``, ``UNKNOWN`` for one
    that is not plain."""
    if properties is None or properties.find(f"{_A}noFill") is not None:
        return None
    fill = properties.find(f"{_A}solidFill")
    if fill is None:
        return None
    plain = fill.find(f"{_A}srgbClr")
    value = "" if plain is None else plain.get("val", "")
    try:
        return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
    except ValueError:
        return UNKNOWN


def look_in(properties: etree._Element | None, *, styled: bool) -> tuple[Colour, Colour, int]:
    """``(fill, line, line width in EMU)`` a shape's properties (its ``spPr``) say it has. A shape ``styled`` (it has a
    style of the theme) whose properties do not say is given what the style says: ``UNKNOWN``."""
    fill = _colour_in(properties)
    if styled and (properties is None or all(properties.find(f"{_A}{tag}") is None for tag in ("solidFill", "noFill"))):
        fill = UNKNOWN
    line_element = None if properties is None else properties.find(f"{_A}ln")
    line = _colour_in(line_element)
    if styled and line_element is None:
        line = UNKNOWN
    width = 0
    if line is not None and line_element is not None:
        try:
            width = int(line_element.get("w", "0"))
        except ValueError:
            width = 0
    return fill, line, width
