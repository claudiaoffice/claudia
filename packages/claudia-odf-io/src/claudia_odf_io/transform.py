"""How an OpenDocument drawing object is turned (D459, D464).

A file turns an object with ``draw:transform="rotate (a) translate (x y)"`` and no ``svg:x`` or ``svg:y``: the object is
drawn at its own size with its top left corner at the origin, turned about that corner by ``a``, and then moved by
``(x, y)``. ``a`` is in radians and counts *counter*-clockwise; the model counts whole degrees clockwise (as PowerPoint
does), and its box (``x``, ``y``, ``w``, ``h``) is the box before it is turned, which the object turns about the centre
of. LibreOffice writes exactly this form (checked with LibreOffice 24.2: a rectangle turned by 30 degrees in a pptx
comes out of it as ``rotate (-0.523598775598299) translate (2.929cm 1.2cm)``).

A transform of any other kind (a skew, a scale, a translation alone) is not a rotation the model can hold.
All lengths here are in centimetres, except what :func:`inches` reads.

:func:`own_box` is the one reader of where a drawing is as its file says it (D1724), and :func:`turned_in_place` what a
kept file writes for an object that was turned or made another size in claudia but not moved: about the centre, at the
corner, it has in the file, in the file's own coordinates.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from lxml import etree

from .names import NS

#: Centimetres in an inch, and in a pixel (96 to the inch).
CM_PER_INCH = 2.54
CM_PER_PIXEL = CM_PER_INCH / 96
_INCHES = {"cm": 1 / 2.54, "mm": 1 / 25.4, "in": 1.0, "pt": 1 / 72, "pc": 1 / 6, "px": 1 / 96}
_NUMBER = r"-?(?:\d+\.?\d*|\.\d+)"
_LENGTH = re.compile(rf"\s*({_NUMBER})\s*(cm|mm|in|pt|pc|px)\s*")
#: LibreOffice writes ``skewX (-5.2E-017)`` before a rotation: a skew of nothing, which is none.
_NEGLIGIBLE_SKEW = 1e-9
_ANGLE = rf"({_NUMBER}(?:[eE][-+]?\d+)?)"
_LONG = rf"({_NUMBER}(?:cm|mm|in|pt|pc|px))"
_TRANSFORM = re.compile(
    rf"\s*(?:skewX\s*\(\s*{_ANGLE}\s*\)\s*)?rotate\s*\(\s*{_ANGLE}\s*\)\s*"
    rf"translate\s*\(\s*{_LONG}\s*[ ,]\s*{_LONG}\s*\)\s*"
)


def inches(value: str | None) -> float | None:
    """A length of the format (``"2.5cm"``, ``"1in"``) in inches, or ``None`` if it is not one."""
    match = _LENGTH.fullmatch(value) if value else None
    return float(match.group(1)) * _INCHES[match.group(2)] if match else None


def pixels(value: str | None) -> float | None:
    """A length of the format in pixels (96 to the inch); ``None`` when it is none."""
    found = inches(value)
    return None if found is None else found * 96


def _cm(length: str) -> float:
    in_inches = inches(length)
    assert in_inches is not None  # (the pattern only lets lengths through)
    return in_inches * 2.54


def _text(value: float) -> str:
    """A length of the format's centimetres to four places, without the zeros after them."""
    text = f"{value + 0.0:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _rotation(transform: str) -> tuple[float, str, str] | None:
    """``(angle in radians counter-clockwise, x, y)`` of a rotation and a translation, or ``None`` for any other
    transform (a skew that is more than rounding included)."""
    match = _TRANSFORM.fullmatch(transform)
    if match is None or (match.group(1) is not None and abs(float(match.group(1))) > _NEGLIGIBLE_SKEW):
        return None
    return float(match.group(2)), match.group(3), match.group(4)


def angle_of(transform: str) -> float | None:
    """The angle of a ``draw:transform`` that is a rotation and a translation, in degrees clockwise (0 up to 360), or
    ``None`` for any other transform."""
    found = _rotation(transform)
    return None if found is None else math.degrees(-found[0]) % 360


def transform_of(degrees: int, box: tuple[float, float, float, float]) -> str | None:
    """The ``draw:transform`` that turns the box ``(x, y, w, h)`` (cm) by ``degrees`` clockwise about its centre;
    ``None`` for an object that is not turned (it has its place and its size as attributes)."""
    if degrees % 360 == 0:
        return None
    x, y, w, h = box
    angle = math.radians(degrees)
    cos, sin = math.cos(angle), math.sin(angle)
    half_w, half_h = w / 2, h / 2
    # the corner goes where the centre's own turn leaves it: centre - R(angle) * (half the size)
    corner_x = x + half_w - (cos * half_w - sin * half_h)
    corner_y = y + half_h - (sin * half_w + cos * half_h)
    return f"rotate ({-angle:.15g}) translate ({_text(corner_x)}cm {_text(corner_y)}cm)"


def turned_box(transform: str, w: float, h: float) -> tuple[float, float, float] | None:
    """What a rotation-and-translation transform of an object ``w`` by ``h`` (cm) says: the angle in degrees clockwise
    and the top left corner (cm) of the box the object has before it is turned; ``None`` if it is no such transform."""
    found = _rotation(transform)
    if found is None:
        return None
    angle = -found[0]
    cos, sin = math.cos(angle), math.sin(angle)
    corner_x, corner_y = _cm(found[1]), _cm(found[2])
    half_w, half_h = w / 2, h / 2
    centre_x = corner_x + cos * half_w - sin * half_h
    centre_y = corner_y + sin * half_w + cos * half_h
    return math.degrees(angle) % 360, centre_x - half_w, centre_y - half_h


@dataclass(frozen=True)
class OwnBox:
    """A drawing's frame as its file says it, in centimetres, in the file's own coordinates (from whatever the file
    measures it from): the corner of the frame before it is turned, its size and the angle it is turned by (degrees
    clockwise). ``None`` where the file does not say; an ``angle`` of ``None`` is a transform that is no rotation (or
    one beside a ``svg:x`` or ``svg:y``, which LibreOffice never writes)."""

    x: float | None
    y: float | None
    w: float | None
    h: float | None
    angle: float | None

    @property
    def degrees(self) -> int:
        """The angle in whole degrees, 0 to 359 (0 for none, or for a transform that is no rotation)."""
        return round(self.angle or 0.0) % 360


def _length(element: etree._Element, name: str) -> float | None:
    found = inches(element.get(f"{{{NS['svg']}}}{name}"))
    return None if found is None else found * CM_PER_INCH


def own_box(element: etree._Element) -> OwnBox:
    """Where a frame or a shape is, as its attributes say (D1724): its ``svg:x``, ``svg:y``, ``svg:width`` and
    ``svg:height``, or for a turned one the corner its ``draw:transform`` puts the unturned frame at."""
    x, y, w, h = (_length(element, name) for name in ("x", "y", "width", "height"))
    transform = element.get(f"{{{NS['draw']}}}transform")
    if transform is None:
        return OwnBox(x, y, w, h, 0.0)
    turned = None if x is not None or y is not None or w is None or h is None else turned_box(transform, w, h)
    if turned is None:
        return OwnBox(x, y, w, h, None)
    angle, corner_x, corner_y = turned
    return OwnBox(corner_x, corner_y, w, h, angle)


#: What to write on a drawing: the attributes to set (by ``prefix:name``) and those to take off.
Placing = tuple[dict[str, str], tuple[str, ...]]


def turned_in_place(element: etree._Element, rotation: int, size: tuple[float, float] | None = None) -> Placing:
    """What to write on a frame or a shape of a kept file that was turned by ``rotation`` degrees in claudia, or made
    ``size`` (cm) there, but not moved (D1724): it keeps the corner of its unturned frame in the file's own
    coordinates -- so a turn alone turns it about the centre it has in the file -- and the size the file gives it
    unless ``size`` is another. Turned back to 0° it stands where the file has its unturned frame, by ``svg:x`` and
    ``svg:y``. Nothing else of it changes: its style, so what its place is measured from, is the file's."""
    box = own_box(element)
    w, h = size if size is not None else (box.w or 0.0, box.h or 0.0)
    attributes = {} if size is None else {"svg:width": f"{_text(w)}cm", "svg:height": f"{_text(h)}cm"}
    corner = (box.x or 0.0, box.y or 0.0)
    transform = transform_of(rotation, (*corner, w, h))
    if transform is None:
        return {**attributes, "svg:x": f"{_text(corner[0])}cm", "svg:y": f"{_text(corner[1])}cm"}, ("draw:transform",)
    return {**attributes, "draw:transform": transform}, ("svg:x", "svg:y")


def place_on(element: etree._Element, placing: Placing) -> None:
    """Write ``placing`` on ``element`` itself (a copy that is not yet in the file: one in the file is changed through
    its part, :meth:`~claudia_odf_io.XmlPart.set_attributes`)."""
    attributes, taken = placing
    for name in taken:
        prefix, local = name.split(":")
        if (key := f"{{{NS[prefix]}}}{local}") in element.attrib:
            del element.attrib[key]
    for name, value in attributes.items():
        prefix, local = name.split(":")
        element.set(f"{{{NS[prefix]}}}{local}", value)
