"""Object groups in pptx (D1755): a group shape (``p:grpSp``) read as a group with its members, and the frames of the
shapes of a slide written, a group's with the members it holds.

A group shape keeps its frame on its holder (``a:off``, ``a:ext``, the turn ``rot``) apart from the space its members
are placed in (``a:chOff``, ``a:chExt``): PowerPoint leaves the members as they were when a group is resized and says
how the one maps onto the other. claudia writes the two the same, as PowerPoint does for a group it has just made."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from lxml import etree
from pptx.enum.shapes import MSO_SHAPE_TYPE

from claudia_core.object_groups import Frame

from ._groups import Placed, fitted

PNS = "http://schemas.openxmlformats.org/presentationml/2006/main"
ANS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_DEGREE = 60_000  # a turn in DrawingML is in 60 000ths of a degree


def _p(tag: str) -> str:
    return f"{{{PNS}}}{tag}"


def _a(tag: str) -> str:
    return f"{{{ANS}}}{tag}"


@dataclass(frozen=True)
class Plane:
    """How lengths in a space of a pptx (EMU on the slide, or a group's space for its members) are units of the model
    in the upright plane of their holder: ``(length - origin) * scale``."""

    x: float
    y: float
    scale_x: float
    scale_y: float

    def frame(self, x: int, y: int, w: int, h: int) -> Frame:
        return Frame(
            round((x - self.x) * self.scale_x),
            round((y - self.y) * self.scale_y),
            round(w * self.scale_x),
            round(h * self.scale_y),
        )


def is_group(shape) -> bool:  # noqa: ANN001 (python-pptx's own shape classes are not one type)
    return shape.shape_type == MSO_SHAPE_TYPE.GROUP


def placed(  # noqa: ANN001
    shape, plane: Plane, modeled: Callable[[object], bool], turn_of: Callable[[object], int]
) -> Placed | None:
    """``shape`` as the model will hold it, placed in ``plane``; ``None`` for what it does not hold (``modeled`` says
    which shapes that are no group it does, ``turn_of`` how one is turned). A group is held when it holds two or more
    shapes and all of them are held: otherwise it stays whole in the file."""
    if not is_group(shape):
        if not modeled(shape) or None in (shape.left, shape.top, shape.width, shape.height):
            return None
        return Placed(shape, plane.frame(shape.left, shape.top, shape.width, shape.height), turn_of(shape))
    xfrm = shape._element.find(f"{_p('grpSpPr')}/{_a('xfrm')}")  # noqa: SLF001 (python-pptx reads no child space)
    numbers = _group_frame(xfrm)
    if numbers is None:
        return None
    off_x, off_y, cx, cy, ch_x, ch_y, ch_cx, ch_cy, turn = numbers
    inner = Plane(ch_x, ch_y, plane.scale_x * cx / ch_cx, plane.scale_y * cy / ch_cy)
    members = [placed(member, inner, modeled, turn_of) for member in shape.shapes]
    if any(member is None for member in members):
        return None
    return fitted(shape, plane.frame(off_x, off_y, cx, cy), turn, [m for m in members if m is not None])


def _group_frame(xfrm: etree._Element | None) -> tuple[int, ...] | None:
    """``(off x, off y, cx, cy, child x, child y, child cx, child cy, turn)`` of a group's ``a:xfrm``, or ``None`` if it
    does not say all of them (or maps its members onto nothing)."""
    if xfrm is None:
        return None
    parts = [xfrm.find(_a(tag)) for tag in ("off", "ext", "chOff", "chExt")]
    if any(part is None for part in parts):
        return None
    off, ext, ch_off, ch_ext = parts
    names = ("x", "y", "cx", "cy")
    try:
        x, y, cx, cy, ch_x, ch_y, ch_cx, ch_cy = (
            int(part.get(name))  # type: ignore[union-attr,arg-type]
            for pair in ((off, ext), (ch_off, ch_ext))
            for part, name in zip((pair[0], pair[0], pair[1], pair[1]), names, strict=True)
        )
    except (TypeError, ValueError):
        return None
    if ch_cx <= 0 or ch_cy <= 0:
        return None
    return x, y, cx, cy, ch_x, ch_y, ch_cx, ch_cy, round(int(xfrm.get("rot", "0")) / _DEGREE) % 360


def put_frame(element: etree._Element, box: tuple[int, int, int, int], rotation: int) -> None:
    """Write where a shape lies (``box`` in EMU of its holder's space) and how it is turned; a group's members are
    then placed in that same space (its ``a:chOff`` and ``a:chExt`` are its frame). What else the frame says (a flip)
    stays as it is."""
    group = element.tag == _p("grpSp")
    properties = element.find(_p("grpSpPr") if group else _p("spPr"))
    if properties is None:
        raise ValueError("a shape without its properties cannot be placed")
    xfrm = properties.find(_a("xfrm"))
    if xfrm is None:
        xfrm = etree.Element(_a("xfrm"))
        properties.insert(0, xfrm)
    for child in list(xfrm):
        xfrm.remove(child)
    if rotation:
        xfrm.set("rot", str(rotation * _DEGREE))
    else:
        xfrm.attrib.pop("rot", "")
    x, y, w, h = box
    tags = (("off", "ext"), ("chOff", "chExt")) if group else (("off", "ext"),)
    for corner, size in tags:
        etree.SubElement(xfrm, _a(corner), {"x": str(x), "y": str(y)})
        etree.SubElement(xfrm, _a(size), {"cx": str(w), "cy": str(h)})


def new_group(shape_id: int, name: str) -> etree._Element:
    """An empty group shape, as PowerPoint writes one (``put_frame`` places it)."""
    group = etree.Element(_p("grpSp"), nsmap={"p": PNS, "a": ANS})
    names = etree.SubElement(group, _p("nvGrpSpPr"))
    etree.SubElement(names, _p("cNvPr"), {"id": str(shape_id), "name": name})
    etree.SubElement(names, _p("cNvGrpSpPr"))
    etree.SubElement(names, _p("nvPr"))
    etree.SubElement(etree.SubElement(group, _p("grpSpPr")), _a("xfrm"))
    return group


def free_shape_id(tree: etree._Element) -> int:
    """A shape id no shape of the slide has."""
    return 1 + max((int(c.get("id", "0")) for c in tree.iter(_p("cNvPr")) if c.get("id", "").isdigit()), default=0)


def shape_children(container: etree._Element) -> list[etree._Element]:
    """The shapes a slide's shape tree or a group holds, back to front: everything but their own properties."""
    own = (_p("nvGrpSpPr"), _p("grpSpPr"), _p("extLst"))
    return [child for child in container if isinstance(child.tag, str) and child.tag not in own]


def put_children(container: etree._Element, children: list[etree._Element]) -> None:
    """Make ``children`` the shapes ``container`` holds, in this order (taken from wherever they were)."""
    for child in shape_children(container):
        container.remove(child)
    tail = container.find(_p("extLst"))
    for child in children:
        if tail is None:
            container.append(child)
        else:
            tail.addprevious(child)
