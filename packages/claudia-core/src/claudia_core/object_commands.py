"""The object commands, the same in all three apps (E10.16, D177): add, remove, move, resize, turn, retext and
restyle an object, snap it to the grid, describe it, rename a thing. Each carries final values and returns its exact
inverse; an anchor crosses the log as plain data and is read back by the app's model (:mod:`claudia_core.objects`,
whose model they act on; D1753 moved them here).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, ClassVar, cast

from .asset_store import KIND_BY_OBJECT
from .assets import MAX_ALT_CHARS
from .commands import Batch, Command, CommandRegistry, core_commands
from .errors import Refusal
from .fields import SetField, plain
from .generated import SetGenerated
from .lists import SetListItem
from .names import clean_name
from .object_groups import GROUP
from .object_parts import (
    HoldsObjects,
    MemberPlace,
    ObjectBody,
    ObjectSet,
    Refit,
    ThingDescribed,
    ThingRenamed,
    VisualObject,
    blank_body,
    quoted,
)
from .paragraphs import Paragraph
from .writing import DeleteText, InsertText

if TYPE_CHECKING:
    from .context import Context
    from .objects import ObjectModel
    from .region import Region


# --------------------------------------------------------------------------- the shared commands
def object_model_of(ctx: Context) -> ObjectModel:
    """The object model of the document a command runs on; ``TypeError`` for a model without objects."""
    model = ctx.model
    if not isinstance(model, HoldsObjects):
        raise TypeError(f"The {model.app} model holds no objects, so it cannot use the object commands")
    return cast("ObjectModel", model)


def _anchor_of(ctx: Context, data: dict):
    return object_model_of(ctx).read_anchor(data)


def _target(command: Command) -> str | None:
    """The id of the object a command is about, if it is about one."""
    if isinstance(command, AddObject):
        return command.object_id
    kinds = (
        MoveObject
        | ResizeObject
        | SetText
        | SetParagraph
        | SetSnap
        | DescribeObject
        | SetParagraphStyle
        | RotateObject
        | RemoveObject
        | RenameThing
        | UngroupObject
    )
    if isinstance(command, kinds):
        return command.id
    if isinstance(command, GroupObjects):
        return command.body.id
    return None


def _body_of(data: dict) -> dict:
    """The body's fields of a ``VisualObject``'s plain data (everything but its anchor)."""
    return {name: value for name, value in data.items() if name != "anchor"}


def _refit_data(refit: tuple[Refit, ...]) -> list:
    return [[object_id, dict(anchor), w, h] for object_id, anchor, w, h in refit]


def _refit_from(data: Any) -> tuple[Refit, ...]:
    return tuple(Refit(item[0], dict(item[1]), item[2], item[3]) for item in data)


def _emit_frames(ctx: Context, model: ObjectModel, frames: tuple[Refit, ...]) -> None:
    """Tell views of every object whose frame changed, holder by holder."""
    by_holder: dict[str, list] = {}
    for object_id, *_ in frames:
        obj = model.get_object(object_id)
        by_holder.setdefault(obj.holder, []).append(obj)
    for holder, changed in by_holder.items():
        ctx.emit(model.objects_changed(holder, changed=tuple(changed)))


def _touches(other: Command, object_id: str) -> bool:
    return _target(other) == object_id


def _changes_words(other: Command, object_id: str) -> bool:
    """Did ``other`` change the object's words where they are, as typing, a field or a list item does? Its paragraph has
    the object's id."""
    kinds = InsertText | DeleteText | SetField | SetListItem | SetGenerated
    return isinstance(other, kinds) and other.paragraph == object_id


def _changes_frame(other: Command, object_id: str) -> bool:
    """Did ``other`` place, size, turn, remove or re-create the object? (Its text is another matter.)"""
    kinds = MoveObject | ResizeObject | RotateObject | RemoveObject | AddObject
    return isinstance(other, kinds) and _target(other) == object_id


def _replaces_words(other: Command, object_id: str) -> bool:
    """Would putting back the object's whole paragraph overwrite ``other``? Another text, typing in it, or the object
    taken away or made again."""
    kinds = SetText | SetParagraph | RemoveObject | AddObject
    return (isinstance(other, kinds) and _target(other) == object_id) or _changes_words(other, object_id)


@core_commands.register
@dataclass(frozen=True)
class AddObject(Command):
    """Put a text box, a shape or an image on a slide, a sheet or a paragraph: in front of the others, or at place
    ``at`` of its stack, counted from the front (D1740).

    The body is the shared part; ``anchor`` is plain data the app reads back (see the module description)."""

    kind: ClassVar[str] = "core.AddObject"
    #: Schema 7 counts ``at`` from the front (D1740). A step of an older schema is refused, not read (D1753), as its
    #: place was counted from the back and its body may be of a form that is no longer read.
    schema: ClassVar[int] = 7
    body: ObjectBody
    anchor: dict
    at: int | None = None
    #: What a group holds, as ``ObjectModel.walk`` lists it (each a ``VisualObject``'s plain data): a group comes back
    #: whole (D1746). Written only when there is something.
    members: tuple[dict, ...] = ()

    @property
    def object_id(self) -> str:
        """The id of the object this command adds."""
        return self.body.id

    @property
    def label(self) -> str:
        labels = {
            "text": "Add text box",
            "shape": "Add shape",
            "image": "Add image",
            "chart": "Add chart",
            "container": "Add container",
            "table": "Add table",
            GROUP: "Add group",
        }
        return labels[self.body.kind]

    @property
    def summary(self) -> str:
        if self.body.kind == "text":
            words = self.body.paragraph.text if self.body.paragraph else ""
            return f"Added a text box: {quoted(words)}" if words.strip() else "Added a text box"
        if self.body.kind == "image":
            if self.body.decorative:
                return "Added a decorative image"
            alt = self.body.description
            return f"Added an image: {quoted(alt)}" if alt.strip() else "Added an image"
        if self.body.kind == "chart":
            return "Added a chart"
        if self.body.kind == "container":
            return "Added a container"
        if self.body.kind == GROUP:
            return f"Added a group of {sum(1 for m in self.members if m['anchor']['holder'] == self.object_id)} objects"
        if self.body.kind == "table":
            return "Added a table"
        return f"Added a {self.body.shape}"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        obj = VisualObject(self.body, _anchor_of(ctx, self.anchor))
        members = tuple(VisualObject.from_data(m, model.read_anchor) for m in self.members)
        model.insert_tree(obj, self.at, members)
        ctx.emit(model.objects_changed(obj.holder, changed=(obj,)))
        for group in (obj, *members):
            if group.body.kind == GROUP:
                ctx.emit(model.objects_changed(group.id, changed=tuple(m for m in members if m.holder == group.id)))
        return RemoveObject(obj.id)

    def to_data(self) -> dict:
        data: dict = {"body": self.body.to_data(), "anchor": dict(self.anchor), "at": self.at}
        if self.members:
            data["members"] = [dict(m) for m in self.members]
        return data

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> AddObject:
        members = tuple(dict(m) for m in data.get("members", ()))
        return cls(ObjectBody.from_data(data["body"]), dict(data["anchor"]), data.get("at"), members)

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        holder = self.anchor.get("holder")
        return (ObjectSet(holder, frozenset({self.object_id})),) if isinstance(holder, str) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """Bringing an object back is refused when somebody made another one with its id, or took its shape,
        image or chart away."""
        if isinstance(other, AddObject) and other.object_id == self.object_id:
            return None
        # (asset_commands builds on this module, so the command that forgets an asset is known by its kind)
        kind = KIND_BY_OBJECT.get(self.body.kind)
        forgotten = other.kind == "core.ForgetAsset" and kind is not None and other.asset_kind == kind.name  # type: ignore[attr-defined]
        return None if forgotten and other.id == self.body.ref else self  # type: ignore[attr-defined]

    def redacted(self) -> Command:
        members = tuple({**m, **blank_body(ObjectBody.from_data(_body_of(m))).to_data()} for m in self.members)
        return AddObject(blank_body(self.body), self.anchor, self.at, members)

    def stub(self) -> dict:
        return {"id": self.object_id}


@core_commands.register
@dataclass(frozen=True)
class RemoveObject(Command):
    """Take an object off its slide, sheet or paragraph."""

    kind: ClassVar[str] = "core.RemoveObject"
    id: str

    @property
    def label(self) -> str:
        return "Remove object"

    @property
    def summary(self) -> str:
        return "Removed an object"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        if model.is_group(self.id):
            obj, place, members = model.delete_tree(self.id)
        else:
            (obj, place), members = model.delete_object(self.id), ()
        ctx.emit(model.objects_changed(obj.holder, removed=(obj.id, *(m.id for m in members))))
        return AddObject(obj.body, obj.anchor.to_data(), place, tuple(m.to_data() for m in members))

    def to_data(self) -> dict:
        return {"id": self.id}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> RemoveObject:
        return cls(data["id"])

    def ends_paragraph(self, paragraph_id: str) -> bool:
        return paragraph_id == self.id  # an object's words are the paragraph with its id

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """Never destroy what a colleague has done to the object since (this is the undo of adding it)."""
        return None if _touches(other, self.id) or _changes_words(other, self.id) else self

    def redacted(self) -> Command:
        return self

    def stub(self) -> dict:
        return {"id": self.id}


@core_commands.register
@dataclass(frozen=True)
class MoveObject(Command):
    """Put an object at a new place; its size stays. ``anchor`` is the app's own, as plain data."""

    kind: ClassVar[str] = "core.MoveObject"
    #: Schema 2 counts ``at`` from the front (D1740); a step of schema 1 is refused, not read (D1753).
    schema: ClassVar[int] = 2
    id: str
    anchor: dict
    #: Where in the stack of the new holder it goes, when the move changes layer (D1351), counted from the front;
    #: ``None``: in front.
    #: Set by the inverse of such a move, so that undo puts the object back at its place; written only when set.
    at: int | None = None
    #: The frames the move changes besides the object's own, each a ``Refit``. A member's move refits the groups
    #: around it, and its fellow members move with their group's corner (D1746). Written only when set.
    refit: tuple[Refit, ...] = ()

    @property
    def label(self) -> str:
        return "Move object"

    @property
    def summary(self) -> str:
        return "Moved an object"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        if self.refit:
            before = model.reframe((Refit(self.id, self.anchor, old.body.w, old.body.h), *self.refit))
            _emit_frames(ctx, model, before)
            return MoveObject(self.id, before[0].anchor, refit=before[1:])
        new = replace(old, anchor=model.placed_at(old.anchor, _anchor_of(ctx, self.anchor)))
        if new.holder == old.holder:
            model.replace_object(new)
            ctx.emit(model.objects_changed(new.holder, changed=(new,)))
            return MoveObject(self.id, old.anchor.to_data())
        place = model.rehang_object(new, self.at)
        ctx.emit(model.objects_changed(old.holder))  # its stack without the object; it is not removed (D1351)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return MoveObject(self.id, old.anchor.to_data(), at=place)

    def to_data(self) -> dict:
        data: dict = {"id": self.id, "anchor": dict(self.anchor)}
        if self.at is not None:
            data["at"] = self.at
        if self.refit:
            data["refit"] = _refit_data(self.refit)
        return data

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> MoveObject:
        return cls(data["id"], dict(data["anchor"]), data.get("at"), _refit_from(data.get("refit", ())))

    def regions(self, model: object) -> tuple[Region, ...]:
        if not isinstance(model, HoldsObjects):
            return ()
        objects = cast("ObjectModel", model)
        own = tuple(objects.selection_of(self.id))
        if self.id not in objects.objects:
            return own
        anchor = objects.read_anchor(dict(self.anchor))
        if anchor.holder == objects.get_object(self.id).holder:
            return own
        return own + tuple(objects.place_regions(anchor))  # into a paragraph a colleague holds: refused (D1351)

    def shifted_by(self, other: Command) -> Command | None:
        return None if _changes_frame(other, self.id) else self

    def redacted(self) -> Command:
        return self


@core_commands.register
@dataclass(frozen=True)
class ResizeObject(Command):
    """Give an object a new frame: place and size together, since dragging a corner moves the corner."""

    kind: ClassVar[str] = "core.ResizeObject"
    id: str
    anchor: dict
    w: int
    h: int
    #: The frames the resize changes besides the object's own, each a ``Refit``. The members of a group that is
    #: scaled, or the groups around a member, are refitted (D1746). Written only when set.
    refit: tuple[Refit, ...] = ()

    @property
    def label(self) -> str:
        return "Resize object"

    @property
    def summary(self) -> str:
        return f"Resized an object to {self.w} × {self.h}"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        if self.refit:
            before = model.reframe((Refit(self.id, self.anchor, self.w, self.h), *self.refit))
            _emit_frames(ctx, model, before)
            _id, anchor, w, h = before[0]
            return ResizeObject(self.id, anchor, w, h, before[1:])
        new = replace(old, anchor=model.placed_at(old.anchor, _anchor_of(ctx, self.anchor))).with_body(
            w=self.w, h=self.h
        )
        model.replace_object(new)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return ResizeObject(self.id, old.anchor.to_data(), old.body.w, old.body.h)

    def to_data(self) -> dict:
        data: dict = {"id": self.id, "anchor": dict(self.anchor), "w": self.w, "h": self.h}
        if self.refit:
            data["refit"] = _refit_data(self.refit)
        return data

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> ResizeObject:
        return cls(data["id"], dict(data["anchor"]), data["w"], data["h"], _refit_from(data.get("refit", ())))

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        return None if _changes_frame(other, self.id) else self

    def redacted(self) -> Command:
        return self


@core_commands.register
@dataclass(frozen=True)
class RestackObject(Command):
    """Put an object at another place of its stack, ``place`` counted from the front (D1740): Bring to front is place 0,
    Send to back the last place (E10.33, D1741). ``was`` and ``of`` are where it lay and how many objects the stack
    held when the command was made, for the history's words; the command itself moves the object to ``place``. An
    undo is said by ``under``, the object it lay right behind: it goes back behind that one, wherever colleagues have
    put things since (CODE-156)."""

    kind: ClassVar[str] = "core.RestackObject"
    id: str
    place: int
    was: int
    of: int
    under: str = ""

    @property
    def label(self) -> str:
        if self.place == 0:
            return "Bring to front"
        return "Send to back" if self.place == self.of - 1 else "Move in the stack"

    @property
    def summary(self) -> str:
        places = f"{self.was + 1} → {self.place + 1} of {self.of}"
        if self.place == 0:
            return f"Brought an object to the front: {places}"
        if self.place == self.of - 1:
            return f"Sent an object to the back: {places}"
        return f"Moved an object in the stack: {places}"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        was, under = model.restack_object(self.id, self.place, self.under)
        ctx.emit(model.objects_changed(model.get_object(self.id).holder))
        return RestackObject(self.id, was, self.place, self.of, under)

    def to_data(self) -> dict:
        data = {"id": self.id, "place": self.place, "was": self.was, "of": self.of}
        return {**data, "under": self.under} if self.under else data

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> RestackObject:
        return cls(data["id"], data["place"], data["was"], data["of"], data.get("under", ""))

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """Undoing a move in the stack is refused once somebody took the object away or made it again; anything else
        colleagues added or removed does not shift it, as it goes back behind its neighbour (``under``)."""
        return None if isinstance(other, RemoveObject | AddObject) and _target(other) == self.id else self

    def redacted(self) -> Command:
        return self


@core_commands.register
@dataclass(frozen=True)
class GroupObjects(Command):
    """Make a group (D1746, D1747): ``body`` is the new group's, ``anchor`` where it lies, ``at`` its place in its
    holder's stack, and ``members`` (id, anchor in the group, angle) go into it in this order, front first. Built by
    :meth:`ObjectModel.group_command`, which every way of grouping goes through."""

    kind: ClassVar[str] = "core.GroupObjects"
    body: ObjectBody
    anchor: dict
    at: int
    members: tuple[tuple[str, dict, int], ...]

    @property
    def label(self) -> str:
        return "Group"

    @property
    def summary(self) -> str:
        return f"Grouped {len(self.members)} objects"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        group = VisualObject(self.body, _anchor_of(ctx, self.anchor))
        before = model.form_group(group, self.at, self.members)
        ctx.emit(model.objects_changed(group.holder, changed=(group,)))
        ctx.emit(model.objects_changed(group.id, changed=tuple(model.objects_on(group.id))))
        return UngroupObject(group.id, before)

    def to_data(self) -> dict:
        return {
            "body": self.body.to_data(),
            "anchor": dict(self.anchor),
            "at": self.at,
            "members": [[member_id, dict(anchor), rotation] for member_id, anchor, rotation in self.members],
        }

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> GroupObjects:
        members = tuple((m[0], dict(m[1]), m[2]) for m in data["members"])
        return cls(ObjectBody.from_data(data["body"]), dict(data["anchor"]), data["at"], members)

    def regions(self, model: object) -> tuple[Region, ...]:
        if not isinstance(model, HoldsObjects):
            return ()
        return tuple(r for member_id, *_ in self.members for r in model.selection_of(member_id))

    def shifted_by(self, other: Command) -> Command | None:
        """Grouping again (redo, or the undo of an ungroup) is refused once somebody changed one of the members."""
        return None if any(_touches(other, member_id) for member_id, *_ in self.members) else self

    def redacted(self) -> Command:
        return GroupObjects(blank_body(self.body), self.anchor, self.at, self.members)


@core_commands.register
@dataclass(frozen=True)
class UngroupObject(Command):
    """Let a group go (Format ▸ Ungroup, D1747): ``members`` (id, anchor in the group's holder, angle, place in its
    stack) come out where :meth:`ObjectModel.ungroup_command` worked out they lie."""

    kind: ClassVar[str] = "core.UngroupObject"
    id: str
    members: tuple[MemberPlace, ...]

    @property
    def label(self) -> str:
        return "Ungroup"

    @property
    def summary(self) -> str:
        return f"Ungrouped {len(self.members)} objects"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        group, place, inside = model.dissolve_group(self.id, self.members)
        ctx.emit(
            model.objects_changed(
                group.holder,
                removed=(group.id,),
                changed=tuple(model.get_object(member_id) for member_id, *_ in self.members),
            )
        )
        return GroupObjects(group.body, group.anchor.to_data(), place, inside)

    def to_data(self) -> dict:
        return {
            "id": self.id,
            "members": [[m, dict(anchor), rotation, place] for m, anchor, rotation, place in self.members],
        }

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> UngroupObject:
        return cls(data["id"], tuple(MemberPlace(m[0], dict(m[1]), m[2], m[3]) for m in data["members"]))

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """Ungrouping again is refused once somebody changed the group or one of its members."""
        changed = _touches(other, self.id) or any(_touches(other, m) for m, *_ in self.members)
        return None if changed else self

    def redacted(self) -> Command:
        return self


@core_commands.register
@dataclass(frozen=True)
class ChangeGroup(Command):
    """An object, with whatever it holds, goes into a group or out of it (D1750): ``anchor`` in its new holder, turned
    ``rotation``, at place ``at`` of that holder's stack, and ``refit`` (id, anchor, width, height) the frames of the
    groups around it and of their members, so that every group fits its members. Built by
    :meth:`ObjectModel.join_command` and :meth:`ObjectModel.take_out_command`; its inverse is another
    ``ChangeGroup``."""

    kind: ClassVar[str] = "core.ChangeGroup"
    id: str
    anchor: dict
    rotation: int
    at: int
    refit: tuple[Refit, ...] = ()

    @property
    def label(self) -> str:
        return "Change group"

    @property
    def summary(self) -> str:
        return "Put an object into a group" if self.anchor.get("kind") == "group" else "Took an object out of a group"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        before = model.get_object(self.id)
        anchor, rotation, place, old = model.change_group(self.id, self.anchor, self.rotation, self.at, self.refit)
        after = model.get_object(self.id)
        ctx.emit(model.objects_changed(before.holder, removed=(self.id,)))
        ctx.emit(model.objects_changed(after.holder, changed=(after,)))
        if model.is_group(self.id):
            ctx.emit(model.objects_changed(self.id, changed=tuple(model.objects_on(self.id))))
        _emit_frames(ctx, model, self.refit)
        return ChangeGroup(self.id, anchor, rotation, place, old)

    def to_data(self) -> dict:
        return {
            "id": self.id,
            "anchor": dict(self.anchor),
            "rotation": self.rotation,
            "at": self.at,
            "refit": _refit_data(self.refit),
        }

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> ChangeGroup:
        return cls(data["id"], dict(data["anchor"]), data["rotation"], data["at"], _refit_from(data.get("refit", ())))

    def regions(self, model: object) -> tuple[Region, ...]:
        """The object and the groups around it, old and new: what the move changes."""
        if not isinstance(model, HoldsObjects):
            return ()
        changed = (self.id, *(other for other, *_ in self.refit))
        return tuple(dict.fromkeys(r for object_id in changed for r in model.selection_of(object_id)))

    def shifted_by(self, other: Command) -> Command | None:
        """Refused once somebody changed the object or one of the groups it refits."""
        return None if any(_touches(other, i) for i in (self.id, *(o for o, *_ in self.refit))) else self

    def redacted(self) -> Command:
        return self


@core_commands.register
@dataclass(frozen=True)
class RotateObject(Command):
    """Turn an object to ``rotation`` whole degrees clockwise about the centre of its frame.

    ``anchor`` is where the object sits afterwards, as plain data, when the turn has to move it: a slide keeps the
    turned outline of what is on it on the slide, so a turn that would push a corner off carries the place that keeps
    it on (:meth:`ObjectModel.turned_anchor`), and one undo takes back both. ``None``: the object stays where it is."""

    kind: ClassVar[str] = "core.RotateObject"
    id: str
    rotation: int
    anchor: dict | None = None
    #: The frames a member's turn changes besides its own, each a ``Refit``. The groups around it are refitted
    #: (D1746). Written only when set.
    refit: tuple[Refit, ...] = ()

    @property
    def label(self) -> str:
        return "Rotate object"

    @property
    def summary(self) -> str:
        return f"Turned an object to {self.rotation}°"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        if self.refit:
            own = Refit(self.id, self.anchor or old.anchor.to_data(), old.body.w, old.body.h)
            before = model.reframe((own, *self.refit), (self.id, self.rotation))
            _emit_frames(ctx, model, before)
            return RotateObject(self.id, old.body.rotation, before[0][1], before[1:])
        new = old.with_body(rotation=self.rotation)
        if self.anchor is not None:
            new = replace(new, anchor=model.placed_at(old.anchor, _anchor_of(ctx, self.anchor)))
        model.replace_object(new)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return RotateObject(self.id, old.body.rotation, None if self.anchor is None else old.anchor.to_data())

    def to_data(self) -> dict:
        data: dict[str, Any] = {"id": self.id, "rotation": self.rotation}
        if self.anchor is not None:
            data["anchor"] = dict(self.anchor)
        if self.refit:
            data["refit"] = _refit_data(self.refit)
        return data

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> RotateObject:
        anchor = data.get("anchor")
        refit = _refit_from(data.get("refit", ()))
        return cls(data["id"], data["rotation"], None if anchor is None else dict(anchor), refit)

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        return None if _changes_frame(other, self.id) else self

    def redacted(self) -> Command:
        return self


@core_commands.register
@dataclass(frozen=True)
class SetText(Command):
    """Give an object's text box or shape other words; an image carries no text.

    This replaces the whole paragraph's text at once, so all of it is attributed to whoever ran the command —
    that is what setting a label means, as against typing into a document paragraph character by character
    (which is composes' ``InsertText``, and keeps everybody's runs apart)."""

    kind: ClassVar[str] = "core.SetText"
    id: str
    text: str

    @property
    def label(self) -> str:
        return "Edit text"

    @property
    def summary(self) -> str:
        return f"Wrote {quoted(self.text)}" if self.text.strip() else "Cleared an object's text"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        if old.body.paragraph is None:
            raise ValueError("an image carries no text")
        if old.body.paragraph.generated is not None and self.text:
            raise ValueError("an agenda takes no typing: its entries come from the slide titles")
        # whole new words: they make no field, and the fields of the old ones go (the inverse puts them back)
        written = replace(old.body.paragraph, text=plain(self.text), fields=()).written_by(ctx.author)
        new = old.with_body(paragraph=written)
        model.replace_object(new)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        # The inverse restores the whole paragraph, not just its words: see SetParagraph.
        return SetParagraph(self.id, old.body.paragraph)

    def to_data(self) -> dict:
        return {"id": self.id, "text": self.text}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> SetText:
        return cls(data["id"], data["text"])

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """Moving or resizing the box does not matter to its words; another text, a colleague's typing in it or a
        removal does: the inverse puts back the whole paragraph."""
        return None if _replaces_words(other, self.id) else self

    def redacted(self) -> Command:
        return SetText(self.id, "")

    def stub(self) -> dict:
        return {"id": self.id}


@core_commands.register
@dataclass(frozen=True)
class SetParagraph(Command):
    """Put a whole paragraph — its words, its style and who wrote which part — into an object at once.

    This is what the inverse of :class:`~claudia_core.SetText` has to be. Setting the text alone would restore
    the words but not their authorship, and undoing somebody's edit would quietly re-attribute the text it
    brought back to whoever pressed undo."""

    kind: ClassVar[str] = "core.SetParagraph"
    id: str
    paragraph: Paragraph

    @property
    def label(self) -> str:
        return "Edit text"

    @property
    def summary(self) -> str:
        words = self.paragraph.text
        return f"Wrote {quoted(words)}" if words.strip() else "Cleared an object's text"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        if old.body.paragraph is None:
            raise ValueError("an image carries no text")
        model.replace_object(old.with_body(paragraph=self.paragraph))
        new = model.get_object(self.id)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return SetParagraph(self.id, old.body.paragraph)

    def to_data(self) -> dict:
        return {"id": self.id, "paragraph": self.paragraph.to_data()}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> SetParagraph:
        return cls(data["id"], Paragraph.from_data(data["paragraph"]))

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        return None if _replaces_words(other, self.id) else self

    def redacted(self) -> Command:
        return SetParagraph(self.id, self.paragraph.with_text("", ()))

    def stub(self) -> dict:
        return {"id": self.id}


@core_commands.register
@dataclass(frozen=True)
class SetObjectStyle(Command):
    """Put an object under another style of its own: what the *box* looks like — ``fill``, ``stroke`` and
    ``stroke-width`` (D178).

    Not what its words look like; those follow the paragraph's own style (:class:`SetParagraphStyle`), and keeping
    the two apart is the whole point of an object having two styles (D181). Until this command existed an object's
    style was settled by :class:`AddObject` and could never be changed again, which left the style menu with
    nothing to do: picking a style for the shape you have selected is the most ordinary thing it offers.
    """

    kind: ClassVar[str] = "core.SetObjectStyle"
    id: str
    style: str

    @property
    def label(self) -> str:
        return "Object style"

    @property
    def summary(self) -> str:
        return f"put an object under {self.style}"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        new = old.with_body(style=self.style)
        model.replace_object(new)  # checks that the style exists, as it checks everything else about an object
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return SetObjectStyle(self.id, old.body.style)

    def to_data(self) -> dict:
        return {"id": self.id, "style": self.style}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> SetObjectStyle:
        return cls(data["id"], data["style"])

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        kinds = SetObjectStyle | RemoveObject | AddObject
        return None if isinstance(other, kinds) and _target(other) == self.id else self

    def redacted(self) -> Command:
        return self


@core_commands.register
@dataclass(frozen=True)
class SetParagraphStyle(Command):
    """Put an object's words under another paragraph style.

    This is the object's *text* style, not the object's own: a shape's style says what its background and border
    look like, its paragraph's style says what its words look like (D181). The same core style commands change
    either, because both are entries in the one :class:`~claudia_core.StyleBook`."""

    kind: ClassVar[str] = "core.SetParagraphStyle"
    id: str
    style: str

    @property
    def label(self) -> str:
        return "Paragraph style"

    @property
    def summary(self) -> str:
        return f"put an object's words under {self.style}"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        if old.body.paragraph is None:
            raise ValueError("an image carries no text")
        new = old.with_body(paragraph=old.body.paragraph.with_style(self.style))
        model.replace_object(new)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return SetParagraphStyle(self.id, old.body.paragraph.style)

    def to_data(self) -> dict:
        return {"id": self.id, "style": self.style}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> SetParagraphStyle:
        return cls(data["id"], data["style"])

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        kinds = SetParagraphStyle | RemoveObject | AddObject
        return None if isinstance(other, kinds) and _target(other) == self.id else self

    def redacted(self) -> Command:
        return self


@core_commands.register
@dataclass(frozen=True)
class SetSnap(Command):
    """Hold or release an object's snap to the grid (E10.15, D214). The grid itself is only a helper the view
    draws, never part of the document, but whether an object follows it is a real, persisted choice with its own
    history entry — so it keeps holding (or not) even if the grid is hidden, and survives for everyone who opens
    the document."""

    kind: ClassVar[str] = "core.SetSnap"
    id: str
    snap: bool

    @property
    def label(self) -> str:
        return "Snap to grid" if self.snap else "Release from grid"

    @property
    def summary(self) -> str:
        return "Snapped an object to the grid" if self.snap else "Released an object from the grid"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        new = old.with_body(snap=self.snap)
        model.replace_object(new)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return SetSnap(self.id, old.body.snap)

    def to_data(self) -> dict:
        return {"id": self.id, "snap": self.snap}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> SetSnap:
        return cls(data["id"], data["snap"])

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """Moving, resizing or editing the box does not matter to its snap; another snap change or a
        removal/re-creation does."""
        return None if isinstance(other, SetSnap | RemoveObject | AddObject) and _target(other) == self.id else self

    def redacted(self) -> Command:
        return self


#: Why a step that put or moved an object at a place in its stack, written before the stack was front first, is not read
#: any more (D1740, D1753): its place was counted from the back, and read now it would put the object elsewhere.
_PLACES_FROM_THE_BACK = "it counts the places of objects in a stack from the back, which claudia no longer does"
core_commands.retire("core.AddObject", 7, _PLACES_FROM_THE_BACK)
core_commands.retire("core.MoveObject", 2, _PLACES_FROM_THE_BACK)


@core_commands.register
@dataclass(frozen=True)
class RenameThing(Command):
    """Give an object, a slide or a sheet another name (D550). The id stays, so everything that points at
    the thing (a reference in the chat, a formula) keeps pointing at it. Refused with a sentence when somebody else
    has that name already, whatever kind of thing they are."""

    kind: ClassVar[str] = "core.RenameThing"
    schema: ClassVar[int] = 2  # 2: names are shared with named ranges (D552); see ``legacy_names``
    id: str
    name: str
    legacy_names: bool = False  # written before ranges shared the names: the others are not looked at again
    was: str = ""  # the name it had, for the history's words ("Rename Picture 1 → Logo", D1752); not checked

    @property
    def label(self) -> str:
        return "Rename"

    @property
    def summary(self) -> str:
        return f"Rename {self.was} → {self.name}" if self.was else f"Renamed something to “{self.name}”"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        name = clean_name(self.name)
        model.check_thing_name(self.id, name, shared=not self.legacy_names)
        old, restores = model.rename_thing(ctx, self.id, name)
        ctx.emit(ThingRenamed(self.id, name))
        if self.id in model.objects:
            changed = model.objects[self.id]
            ctx.emit(model.objects_changed(changed.holder, changed=(changed,)))
        undo = RenameThing(self.id, old, was=name)
        return Batch((undo, *restores)) if restores else undo

    def to_data(self) -> dict:
        data: dict = {"id": self.id, "name": self.name}
        if self.legacy_names:
            data["legacy_names"] = True
        if self.was:
            data["was"] = self.was
        return data

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> RenameThing:
        return cls(data["id"], data["name"], data.get("legacy_names", False), data.get("was", ""))

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """A rename undoes cleanly unless the thing was renamed, removed or made again by somebody since."""
        return None if isinstance(other, RenameThing | RemoveObject | AddObject) and _target(other) == self.id else self

    def stub(self) -> dict:
        return {"id": self.id}


@core_commands.upcaster("core.RenameThing", 1)
def _names_not_yet_shared_with_ranges(data: dict) -> dict:
    """Schema 1 was written before named ranges shared the names (D552): replay it under the old rule."""
    return {**data, "legacy_names": True}


@core_commands.register
@dataclass(frozen=True)
class DescribeObject(Command):
    """Say what an object is to someone who cannot see it, or that it is only decoration (BITV 1.1.1).

    A decorative object has no description, so the two are set together: marking one decorative drops its
    description, and giving a description un-marks it. An object left with neither is simply not described yet —
    the model allows it, a picture's entry points do not. The inverse restores both."""

    kind: ClassVar[str] = "core.DescribeObject"
    id: str
    description: str
    decorative: bool = False

    @property
    def label(self) -> str:
        return "Mark as decorative" if self.decorative else "Describe object"

    @property
    def summary(self) -> str:
        if self.decorative:
            return "Marked an object as decorative"
        if self.description.strip():
            return f"Described an object: {quoted(self.description)}"
        return "Removed an object's description"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        old = model.get_object(self.id)
        new = old.with_body(description=self.description, decorative=self.decorative)
        model.replace_object(new)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return DescribeObject(self.id, old.body.description, old.body.decorative)

    def to_data(self) -> dict:
        return {"id": self.id, "description": self.description, "decorative": self.decorative}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> DescribeObject:
        return cls(data["id"], data["description"], data["decorative"])

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """Moving, sizing or retexting the object does not matter to how it is described; another description or
        a removal/re-creation does."""
        return (
            None if isinstance(other, DescribeObject | RemoveObject | AddObject) and _target(other) == self.id else self
        )

    def redacted(self) -> Command:
        return DescribeObject(self.id, "", self.decorative)

    def stub(self) -> dict:
        return {"id": self.id}


@core_commands.register
@dataclass(frozen=True)
class DescribeThing(Command):
    """Describe a thing that is not drawn: a paragraph, a slide, a sheet, a range (D1317, D1318). The description is a
    plain string beside the thing's name, changed by this command and undone with it, as an object's is by
    :class:`DescribeObject` (which stays for drawn things, because only they can be decoration)."""

    kind: ClassVar[str] = "core.DescribeThing"
    id: str
    description: str

    @property
    def label(self) -> str:
        return "Describe"

    @property
    def summary(self) -> str:
        if self.description.strip():
            return f"Described something: {quoted(self.description)}"
        return "Removed a description"

    def apply(self, ctx: Context) -> Command:
        model = object_model_of(ctx)
        if not isinstance(self.description, str) or len(self.description) > MAX_ALT_CHARS:
            raise Refusal("the description is text of at most {limit} characters", limit=MAX_ALT_CHARS)
        if not model.has_thing(self.id):
            raise ValueError(f"there is nothing with the id {self.id!r}")
        old = model.set_thing_description(self.id, self.description)
        ctx.emit(ThingDescribed(self.id, self.description))
        return DescribeThing(self.id, old)

    def to_data(self) -> dict:
        return {"id": self.id, "description": self.description}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> DescribeThing:
        return cls(data["id"], data["description"])

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, HoldsObjects) else ()

    def shifted_by(self, other: Command) -> Command | None:
        """A description undoes cleanly unless the thing was described again, removed or made again since."""
        if isinstance(other, DescribeThing):
            return None if other.id == self.id else self
        return (
            None if isinstance(other, DescribeObject | RemoveObject | AddObject) and _target(other) == self.id else self
        )

    def redacted(self) -> Command:
        return DescribeThing(self.id, "")

    def stub(self) -> dict:
        return {"id": self.id}
