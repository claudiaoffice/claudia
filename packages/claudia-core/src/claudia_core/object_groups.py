"""Object groups (D1746): the anchor of a member, and the geometry of putting objects into a group and taking them out.

A group is an object of the kind ``group``. Its members are objects whose anchor is a :class:`GroupAnchor`: their place
in the group's upright frame. The group is their holder, as a slide is the holder of what lies on it, so the members'
order is the group's own object stack (``ObjectStacks``, D1753). A group turns about its centre and its members keep
their own angle relative to it.

Everything here is plain geometry in whole units; :class:`~claudia_core.ObjectModel` does the bookkeeping.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import ClassVar

from .turning import turned_extent

__all__ = [
    "GROUP",
    "MAX_GROUP_DEPTH",
    "Frame",
    "GroupAnchor",
    "box_around",
    "into_group",
    "into_turned_group",
    "out_of_group",
    "outline_box",
    "refitted",
    "scaled",
]

#: The kind of an object group.
GROUP = "group"
#: How deep groups may nest: a group in a group … eight deep (D1746).
MAX_GROUP_DEPTH = 8


@dataclass(frozen=True)
class GroupAnchor:
    """Where a member of a group sits: the top-left corner of its (unturned) frame in the group's upright frame, in
    whole units. Its holder is the group, so the core reads this anchor itself, before an app's reader is asked."""

    kind: ClassVar[str] = GROUP
    group: str
    x: int
    y: int

    @property
    def holder(self) -> str:
        """The group the member belongs to."""
        return self.group

    def to_data(self) -> dict:
        """The plain-data form: ``holder`` is the group, as every anchor names its holder."""
        return {"kind": self.kind, "holder": self.group, "x": self.x, "y": self.y}

    @classmethod
    def from_data(cls, data: dict) -> GroupAnchor:
        """Read a member's anchor; ``ValueError`` if it is not one."""
        if data.get("kind") != GROUP or set(data) != {"kind", "holder", "x", "y"}:
            raise ValueError("a member's anchor has kind 'group', holder, x and y")
        holder, x, y = data["holder"], data["x"], data["y"]
        if not isinstance(holder, str) or type(x) is not int or type(y) is not int:
            raise ValueError("a member's anchor names its group and has whole x and y")
        return cls(holder, x, y)


@dataclass(frozen=True)
class Frame:
    """An upright box: its top-left corner, width and height, in whole units."""

    x: int
    y: int
    w: int
    h: int


def outline_box(x: int, y: int, w: int, h: int, rotation: int) -> Frame:
    """The upright box around the outline of a ``w`` by ``h`` frame at ``(x, y)`` turned ``rotation`` degrees about its
    centre: the frame itself when it is upright. Rounded outwards, so the outline never reaches further."""
    out_w, out_h = turned_extent(w, h, rotation)
    return Frame(x + (w - out_w) // 2, y + (h - out_h) // 2, out_w, out_h)


def box_around(boxes: list[Frame]) -> Frame:
    """The smallest upright box around these boxes."""
    left, top = min(b.x for b in boxes), min(b.y for b in boxes)
    right, bottom = max(b.x + b.w for b in boxes), max(b.y + b.h for b in boxes)
    return Frame(left, top, right - left, bottom - top)


def into_group(x: int, y: int, box: Frame) -> tuple[int, int]:
    """Where a corner at ``(x, y)`` of the holder lies in an upright group whose frame is ``box`` there."""
    return x - box.x, y - box.y


def _turned(dx: float, dy: float, degrees: int) -> tuple[float, float]:
    """The offset ``(dx, dy)`` from a centre, turned ``degrees`` clockwise about it (y grows downwards)."""
    radians = math.radians(degrees)
    return dx * math.cos(radians) - dy * math.sin(radians), dx * math.sin(radians) + dy * math.cos(radians)


def out_of_group(member: Frame, rotation: int, group: Frame, turn: int) -> tuple[int, int, int]:
    """Where a member with the frame ``member`` (in its group) and its own ``rotation`` lies in the group's holder, when
    the group's frame there is ``group``, turned ``turn`` degrees: the top-left corner of its unturned frame and its
    angle. Its centre turns about the group's centre; the place is rounded to whole units (an ungrouped member of a
    turned group can move by half a unit at most)."""
    dx, dy = _turned(member.x + member.w / 2 - group.w / 2, member.y + member.h / 2 - group.h / 2, turn)
    cx, cy = group.x + group.w / 2 + dx, group.y + group.h / 2 + dy
    return round(cx - member.w / 2), round(cy - member.h / 2), (rotation + turn) % 360


def into_turned_group(own: Frame, rotation: int, group: Frame, turn: int) -> tuple[int, int, int]:
    """Where an object with the frame ``own`` and the angle ``rotation`` in the holder lies in a group whose frame there
    is ``group``, turned ``turn`` degrees: its corner in the group's upright frame and its angle relative to the
    group's, so that it stays where it lies on the page (the inverse of :func:`out_of_group`, rounded the same way)."""
    dx, dy = _turned(own.x + own.w / 2 - (group.x + group.w / 2), own.y + own.h / 2 - (group.y + group.h / 2), -turn)
    cx, cy = group.w / 2 + dx, group.h / 2 + dy
    return round(cx - own.w / 2), round(cy - own.h / 2), (rotation - turn) % 360


def refitted(group: Frame, rotation: int, box: Frame) -> Frame:
    """The frame of a group (``group`` in its holder, turned ``rotation``) that fits its members again, whose outlines
    take up ``box`` of its upright frame: the members stay where they are on the page. A turned group turns about
    another centre, so its corner is rounded to whole units (the group can move by half a unit at most, its members
    never against each other)."""
    if not rotation:
        return Frame(group.x + box.x, group.y + box.y, box.w, box.h)
    dx, dy = _turned(box.x + box.w / 2 - group.w / 2, box.y + box.h / 2 - group.h / 2, rotation)
    cx, cy = group.x + group.w / 2 + dx, group.y + group.h / 2 + dy
    return Frame(round(cx - box.w / 2), round(cy - box.h / 2), box.w, box.h)


def scaled(frame: Frame, sx: float, sy: float) -> Frame:
    """A member's frame in a group scaled by ``sx`` and ``sy``: its place and size, whole units, never below 1."""
    return Frame(round(frame.x * sx), round(frame.y * sy), max(1, round(frame.w * sx)), max(1, round(frame.h * sy)))
