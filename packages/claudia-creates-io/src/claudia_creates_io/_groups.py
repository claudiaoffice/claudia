"""Object groups in the office files (D1755), what pptx and odp share: a file's object as it is placed in the plane of
its holder, a group with its members, and the fitting of a group read from a file to its members.

A file need not keep a group's frame around its members (PowerPoint keeps the frame a group was last given, LibreOffice
none at all), while the model always does (D1746). So a group read from a file is refitted, innermost first: its frame
becomes the box around its members' outlines, which stay where they lie on the page."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from typing import Any

from claudia_core import GROUP, MAX_GROUP_DEPTH, GroupAnchor, ObjectBody, VisualObject
from claudia_core.object_groups import Frame, box_around, outline_box, refitted


@dataclass(frozen=True)
class Placed:
    """An object of a file as the model will hold it: ``item`` is the file's own (its element, or what the reader
    found of it), ``frame`` its unturned frame in its holder's upright plane, in whole units, and ``rotation`` its
    angle there. A group has ``members``, back to front as the file lists them; anything else has none."""

    item: Any
    frame: Frame
    rotation: int
    members: tuple[Placed, ...] = ()

    @property
    def is_group(self) -> bool:
        return bool(self.members)

    @property
    def nesting(self) -> int:
        """How many groups deep this is in itself: 0 for one that is no group."""
        return 1 + max(member.nesting for member in self.members) if self.members else 0

    def leaves(self) -> Iterator[Placed]:
        """What this is made of, back to front: itself if it is no group, else every member that is no group."""
        if not self.members:
            yield self
        for member in self.members:
            yield from member.leaves()


def fitted(item: Any, frame: Frame, rotation: int, members: list[Placed]) -> Placed | None:
    """A group of a file with these ``members`` (each placed in the group's upright frame ``frame``), refitted around
    them; ``None`` for what the model cannot hold as a group: fewer than two members, or groups more than eight deep
    (D1746). Members found ``None`` by the reader make it ``None`` too: a group with something the model does not show
    stays whole in the file."""
    if len(members) < 2 or 1 + max(member.nesting for member in members) > MAX_GROUP_DEPTH:
        return None
    box = box_around([outline_box(m.frame.x, m.frame.y, m.frame.w, m.frame.h, m.rotation) for m in members])
    moved = tuple(replace(m, frame=replace(m.frame, x=m.frame.x - box.x, y=m.frame.y - box.y)) for m in members)
    return Placed(item, refitted(frame, rotation, box), rotation, moved)


@dataclass(frozen=True)
class Maker:
    """What a format says of the objects it reads: ``body`` makes the body of an object that is no group from its id
    and angle, ``name`` says what a group is called, ``id_of`` what any object's id is (asked a group before its
    members)."""

    body: Callable[[Placed, str, int], ObjectBody]
    name: Callable[[Placed], str]
    id_of: Callable[[Placed], str]


def insert_placed(model: Any, placed: Placed, anchor: Any, rotation: int, maker: Maker) -> None:
    """Put ``placed`` into ``model`` at ``anchor``, turned ``rotation``: a group as a group, its members behind one
    another in the file's order. A group's id is taken before its members'."""
    object_id = maker.id_of(placed)
    if not placed.is_group:
        model.insert_object(VisualObject(maker.body(placed, object_id, rotation), anchor))
        return
    body = ObjectBody(
        object_id, GROUP, placed.frame.w, placed.frame.h, "", rotation=rotation, snap=False, name=maker.name(placed)
    )
    model.insert_object(VisualObject(body, anchor))
    for member in placed.members:
        insert_placed(model, member, GroupAnchor(object_id, member.frame.x, member.frame.y), member.rotation, maker)


def reordered[T](  # noqa: PLR0913 (the holder's things as they were, and the order they are to be in)
    children: list[T],
    id_of: Callable[[T], str | None],
    wanted: list[str],
    element_of: Callable[[str], T],
    host_of: Callable[[str], str | None],
) -> list[T]:
    """What a holder of a file is to list, back to front: the objects ``wanted`` (by id, each by ``element_of``) and
    what the model does not show (``id_of`` is ``None`` for it), which keeps lying in front of the object it lay in
    front of in ``children`` -- or, when that object is now in a group or gone with its group, in front of what
    ``host_of`` says holds it now. What lay behind everything stays behind everything."""
    leading: list[T] = []
    after: dict[str, list[T]] = {}
    last: str | None = None
    for child in children:
        found = id_of(child)
        if found is not None:
            last = found
        elif last is None:
            leading.append(child)
        else:
            after.setdefault(last, []).append(child)
    hosted: dict[str | None, list[T]] = {}
    for object_id, kept in after.items():
        hosted.setdefault(host_of(object_id), []).extend(kept)
    out = list(leading)
    for object_id in wanted:
        out.append(element_of(object_id))
        out.extend(hosted.pop(object_id, []))
    for rest in hosted.values():
        out.extend(rest)
    return out


def stack_in(model: Any, holder: str) -> tuple[str, ...]:
    """The objects of ``holder`` front first, or none for a holder ``model`` does not have (a group not made yet)."""
    return model.stack_of(holder) if holder in model.order or model.is_group(holder) else ()


def holder_now(baseline: Any, current: Any, object_id: str) -> str | None:
    """What holds the object ``object_id`` of ``baseline`` on its slide in ``current``: itself or its outermost group,
    or for a group taken apart what holds its front-most member; ``None`` if it is gone."""
    while object_id not in current.objects:
        members = stack_in(baseline, object_id)
        if not members:
            return None
        object_id = members[0]
    return current.outermost(object_id)


def restacked(baseline: Any, current: Any, slide_id: str) -> bool:
    """Has the order of the objects of the slide changed, or its groups (one made, taken apart, an object put in or
    taken out)? An object added to or removed from the slide itself is no change of order."""
    models = (baseline, current)
    holders = {slide_id, *(o.id for m in models for o in m.all_on(slide_id) if o.body.kind == GROUP)}
    for holder in holders:
        then, now = stack_in(baseline, holder), stack_in(current, holder)
        both = set(then) & set(now)
        if [i for i in then if i in both] != [i for i in now if i in both]:
            return True
        if holder != slide_id and set(then) != set(now):
            return True
    return False
