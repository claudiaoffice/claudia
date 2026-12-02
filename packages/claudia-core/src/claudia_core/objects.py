"""The shared object layer: shapes, text boxes and images, in every app (E10.16, D177).

An object is two things, and keeping them apart is the whole point of this module:

* a **body** (:class:`~claudia_core.ObjectBody`) — what it is and how it looks: its kind, its size, its
  style, the words in it, the shape outline or image asset it draws, how far it is turned. Identical in all
  three apps, so a shape made in creates is the same body as a shape made in composes, and moving one
  between apps is a matter of its anchor alone.
* an **anchor** — *where* it sits, which only its own app understands: a point on a slide (creates), a cell
  of a sheet (computes), a place in a paragraph (composes). The :class:`~claudia_core.Anchor` protocol is
  all the kernel and the shared commands ever need of it.

:class:`~claudia_core.VisualObject` is the pair. :class:`~claudia_core.ObjectModel` is the mixin an app's
model inherits to hold objects, their stacking order, their shape outlines and their image assets. The
commands — add, remove, move, resize, retext, rotate, snap and describe an object — are written once, against the
anchor protocol, and are the same command in every app; they are in :mod:`claudia_core.object_commands`.

An anchor crosses the wire and the log as plain data, exactly as a :class:`~claudia_core.Region` does, and is
read back by the one app-specific door, :meth:`~claudia_core.ObjectModel.anchor_from_data`. A command
therefore stays what the kernel requires it to be: immutable plain data, buildable without a model.

What an app brings: its anchor type, ``holders()``, ``check_anchor``, ``anchor_from_data``, and whatever its
own geometry needs. What it does *not* bring is its own copy of place-an-object, take-it-away, stack-it, size-it
or style-it.
"""

from __future__ import annotations

import math
import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, ClassVar, Protocol, Self, TypeIs, runtime_checkable

from .asset_store import ASSET_KINDS, IMAGE, AssetKind, AssetStore
from .assets import MAX_ALT_CHARS, ImageAsset, ImageImport
from .commands import Batch, Command
from .containers import ContainerDefinition
from .errors import N_, Refusal
from .facets import SLOTS, fits
from .fields import FIELD_CHAR, Field
from .generated import Generated
from .names import clean_name, name_key, name_problem
from .object_groups import (
    GROUP,
    MAX_GROUP_DEPTH,
    Frame,
    GroupAnchor,
    box_around,
    into_group,
    into_turned_group,
    out_of_group,
    outline_box,
    refitted,
    scaled,
)
from .object_stacks import ObjectStacks
from .paragraphs import ListItem, Paragraph, Run
from .shapes import ShapeDefinition
from .tables import FILLER, TableDef, parse_entry_id

if TYPE_CHECKING:
    from .context import Context
    from .object_commands import ChangeGroup, GroupObjects, RestackObject, RotateObject, UngroupObject
    from .region import Region
    from .writing import TextCommand

#: Kinds of object every app understands. A text box carries only words; a shape carries an outline and may carry
#: words; an image carries an asset; a chart carries a :class:`ChartDefinition` (E6.6) — what it draws is
#: opaque to the kernel, the same way an anchor's own geometry is (see :class:`ChartDefinition`); a
#: container carries a :class:`~claudia_core.ContainerDefinition` — text that something outside the document turns
#: into a picture (D390); a table carries a :class:`~claudia_core.TableDef` (D1201); a group holds other objects, its
#: members, and is their holder (D1746).
OBJECT_KINDS: tuple[str, ...] = ("text", "shape", "image", "chart", "container", "table", GROUP)

MIN_OBJECT_SIZE = 20  # an object is at least this wide and this tall, in its app's own units
MAX_OBJECTS_PER_HOLDER = 500
MAX_SELECTION = 64  # objects in one selection that arrives from a client
ASPECT_TOLERANCE = 1  # units a width may differ from height * aspect (whole units cannot match exactly)
MAX_LISTED_TEXT = 40  # characters of an object's text that a history sentence quotes

_ID = re.compile(r"[a-z][a-z0-9_-]{0,39}")
_BODY_FIELDS = (
    "id",
    "kind",
    "w",
    "h",
    "style",
    "paragraph",
    "ref",
    "imported",
    "rotation",
    "snap",
    "description",
    "decorative",
    "name",
)
# The kinds that do not turn, and what the sentence calls them (D1021: a chart; D1224: a table).
_NOT_TURNED = {"chart": N_("A chart does not turn"), "table": N_("A table does not turn")}
#: Why a group does not turn, by the kind inside it that does not (D1748).
_GROUP_NOT_TURNED = {
    "chart": N_("A group with a chart does not turn."),
    "table": N_("A group with a table does not turn."),
}
#: Why a turned group cannot take an object of a kind that does not turn (D1748).
_TURNED_GROUP_REFUSES = {
    "chart": N_("A turned group cannot hold a chart."),
    "table": N_("A turned group cannot hold a table."),
}


def _is_whole(value: object) -> TypeIs[int]:
    """``True`` for a plain ``int`` (not a ``bool``), narrowing the type for the caller."""
    return type(value) is int


def paragraph_for(object_id: str, style: str, text: str = "", author: str | None = None) -> Paragraph:
    """The paragraph a new text box or shape starts with: the object's own id (it is the only paragraph in there,
    so nothing else can collide with it) and ``style``, the style of the object's words — a paragraph style, not
    the object's own box or outline style (D304, D310)."""
    return Paragraph(object_id, style, text).written_by(author)


def object_styles(body: ObjectBody) -> tuple[str, ...]:
    """The styles an object uses, one per slot: its own, then its words' if it has any (D304)."""
    return (body.style,) if body.paragraph is None else (body.style, body.paragraph.style)


def _quote(text: str) -> str:
    """A short, one-line piece of an object's text for a sentence in the history."""
    flat = re.sub(r"\s+", " ", text).strip()
    return flat if len(flat) <= MAX_LISTED_TEXT else flat[: MAX_LISTED_TEXT - 1] + "…"


# --------------------------------------------------------------------------- the anchor seam
@runtime_checkable
class Anchor(Protocol):
    """Where an object sits, in the terms of one app only (see the module description).

    ``holder`` is the thing the object belongs to — a slide, a sheet, a paragraph — by id. The kernel uses it
    to group objects for events and locks; it never interprets it. ``to_data`` must round-trip through the app's
    :meth:`~claudia_core.ObjectModel.anchor_from_data`."""

    kind: ClassVar[str]

    @property
    def holder(self) -> str:
        """The id of the slide, sheet or paragraph this object belongs to."""

    def to_data(self) -> dict:
        """The plain-data form: what the log stores and clients are sent."""


# --------------------------------------------------------------------------- the chart seam
@runtime_checkable
class ChartDefinition(Protocol):
    """What a chart draws, in the terms of one app only (E6.6) — a chart's cell range, series direction and
    titles (computes); another app may one day give it a different shape entirely.

    This is the same split the module description draws between a body and an anchor, applied to a *kind's*
    own data instead of its placement: the kernel stores a definition by ``id`` and asks only whether one an
    object still points at exists — never what is inside it. ``to_data`` must round-trip through the app's own
    :meth:`~claudia_core.ObjectModel.chart_from_data`, the one door this data enters through, exactly as an
    anchor does. A definition is referenced by ``id`` from :attr:`ObjectBody.chart`, the chart object that shows
    it."""

    @property
    def id(self) -> str:
        """The id this definition is stored and referenced under."""

    def to_data(self) -> dict:
        """The plain-data form: what the log stores and clients are sent."""


# --------------------------------------------------------------------------- the body
@dataclass(frozen=True)
class ObjectBody:
    """What an object is and how it looks, the same in all three apps.

    ``kind`` is one of ``OBJECT_KINDS``. ``w`` and ``h`` are the size in the app's own units. ``style`` is the
    id of a style in the document's :class:`~claudia_core.StyleBook`, which is where *the object's* colours and
    border come from — its ``fill``, ``stroke`` and ``stroke-width`` (D178).

    ``paragraph`` is the words in it: a :class:`~claudia_core.Paragraph`, the same entity composes uses for a
    paragraph of a document (E10.17, D181), so a shape's label has a paragraph style, an alignment and per-author
    runs like any other text in the suite. A text box always has one, a shape may, an image never (``None``).
    The paragraph's own ``style`` says what the *words* look like, separately from the object's.
    ``ref`` is the id of the definition the kind points at, in the document's own tables of definitions: a
    ``shape`` object's outline (:class:`~claudia_core.ShapeDefinition`), an ``image``'s asset
    (:class:`~claudia_core.ImageAsset`), a ``chart``'s :class:`ChartDefinition` (E6.6, opaque to the kernel, the
    way an anchor is), a container's :class:`~claudia_core.ContainerDefinition` (the text it is made from
    and the picture last made of it, D390) and a ``table``'s :class:`~claudia_core.TableDef` (D1201). A text box
    points at nothing (``None``). The kind says which table ``ref`` is looked up in, so one field serves every kind
    and a new kind of object needs no new field. :attr:`shape`, :attr:`image`, :attr:`chart`, :attr:`container` and
    :attr:`table` read it by kind. ``imported`` is the record of how an image got there.
    ``rotation`` is whole degrees clockwise. ``snap`` is whether the object holds to its app's grid (E10.15,
    D214): the grid is a helper the view draws, but each object's own choice to follow it is real, persisted
    document state.

    ``name`` is what people call the object (D550): unique among everything in the document that has a name, and
    ``""`` only for a body that has none yet (the server gives every new object one).

    ``description`` is what the object says to someone who cannot see it, and ``decorative`` says it has nothing to
    say (a flourish, a divider): a decorative object has no description. Both are the same in every kind of
    object, and a screen reader, a tagged PDF and an office file each get them from here. A picture that has no
    description of its own is described by the words it was imported with."""

    id: str
    kind: str
    w: int
    h: int
    style: str
    paragraph: Paragraph | None = None
    ref: str | None = None
    imported: ImageImport | None = None
    rotation: int = 0
    snap: bool = True
    description: str = ""
    decorative: bool = False
    name: str = ""

    def __post_init__(self) -> None:
        if self.imported is not None and not self.description and not self.decorative:
            object.__setattr__(self, "description", self.imported.alt)

    def _pointing(self, kind: str) -> str | None:
        return self.ref if self.kind == kind else None

    @property
    def shape(self) -> str | None:
        """The id of the outline, if this is a shape."""
        return self._pointing("shape")

    @property
    def image(self) -> str | None:
        """The id of the image asset, if this is an image."""
        return self._pointing("image")

    @property
    def chart(self) -> str | None:
        """The id of the chart definition, if this is a chart."""
        return self._pointing("chart")

    @property
    def container(self) -> str | None:
        """The id of the container's definition, if this is one."""
        return self._pointing("container")

    @property
    def table(self) -> str | None:
        """The id of the table definition, if this is a table."""
        return self._pointing("table")

    def to_data(self) -> dict:
        """The plain-data form: what the log stores and every reader is sent."""
        skip = ("imported", "paragraph")
        data: dict[str, Any] = {name: getattr(self, name) for name in _BODY_FIELDS if name not in skip}
        data["imported"] = None if self.imported is None else self.imported.to_data()
        data["paragraph"] = None if self.paragraph is None else self.paragraph.to_data()
        return data

    @classmethod
    def from_data(cls, data: dict) -> ObjectBody:
        """Inverse of :meth:`to_data`; whether the values make sense is the model's business
        (:meth:`~claudia_core.ObjectModel.check_object`). A body of an older form is refused (D1753)."""
        if frozenset(data) != frozenset(_BODY_FIELDS):
            raise ValueError("an object body has exactly these fields: " + ", ".join(_BODY_FIELDS))
        imported, paragraph = data["imported"], data["paragraph"]
        return cls(
            **{
                **data,
                "imported": None if imported is None else ImageImport.from_data(imported),
                "paragraph": None if paragraph is None else Paragraph.from_data(paragraph),
            }
        )


@dataclass(frozen=True)
class VisualObject[A: Anchor]:
    """One object: an :class:`~claudia_core.ObjectBody` and the :class:`~claudia_core.Anchor` that says where it sits.

    The body is the same type in every app; ``A`` is the app's own anchor. Everything the three apps share is
    reached through ``obj.body``, everything only one app knows through ``obj.anchor``."""

    body: ObjectBody
    anchor: A

    @property
    def id(self) -> str:
        """The object's id (its body's)."""
        return self.body.id

    @property
    def holder(self) -> str:
        """The slide, sheet or paragraph this object belongs to (its anchor's)."""
        return self.anchor.holder

    def with_body(self, **changes: Any) -> Self:
        """The same object with these body fields changed."""
        return replace(self, body=replace(self.body, **changes))

    def to_data(self) -> dict:
        """The plain-data form: the body's fields plus ``anchor``, the one app-specific part."""
        return {**self.body.to_data(), "anchor": self.anchor.to_data()}

    @classmethod
    def from_data(cls, data: dict, read_anchor: ReadAnchor[A]) -> VisualObject[A]:
        """Inverse of :meth:`to_data`. ``read_anchor`` is the app's own anchor reader
        (:meth:`~claudia_core.ObjectModel.anchor_from_data`), the single place an app's geometry enters."""
        if "anchor" not in data:
            raise ValueError("an object has an anchor")
        body = {name: value for name, value in data.items() if name != "anchor"}
        return VisualObject(ObjectBody.from_data(body), read_anchor(data["anchor"]))


class ReadAnchor[A: Anchor](Protocol):
    """Reads one app's anchor from its plain-data form."""

    def __call__(self, data: dict) -> A: ...


# --------------------------------------------------------------------------- the region
@dataclass(frozen=True)
class ObjectSet:
    """Some objects of one holder (a selection, an area the ai is working on). It is also what a lock holds
    (D67). The same :class:`~claudia_core.Region` in all three apps: objects are named by id, and which holder
    they live in is the anchor's business, not this one's."""

    kind: ClassVar[str] = "objects"
    holder: str
    ids: frozenset[str] = frozenset()

    def overlaps(self, other: object) -> bool:
        """Do the two selections share an object of the same holder?"""
        return isinstance(other, ObjectSet) and self.holder == other.holder and bool(self.ids & other.ids)

    def transformed(self, command: Command) -> ObjectSet | None:
        """The selection after a command: it loses an object that was removed, and is gone when none is left."""
        from .object_commands import RemoveObject  # (the commands are built on this module)

        if isinstance(command, RemoveObject) and command.id in self.ids:
            rest = self.ids - {command.id}
            return ObjectSet(self.holder, rest) if rest else None
        return self

    def to_data(self) -> dict:
        """The plain-data form for the wire (regions are never stored in the log)."""
        return {"kind": self.kind, "holder": self.holder, "ids": sorted(self.ids)}

    @classmethod
    def from_data(cls, data: dict) -> ObjectSet:
        """Read a selection sent by a client; ``ValueError`` if it is not one."""
        holder, ids = data.get("holder"), data.get("ids")
        if not isinstance(holder, str) or not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            raise ValueError("not a selection: it names a holder and a list of object ids")
        if len(ids) > MAX_SELECTION:
            raise Refusal("a selection holds at most {limit} objects", limit=MAX_SELECTION)
        return cls(holder, frozenset(ids))


# --------------------------------------------------------------------------- the events
@dataclass(frozen=True)
class ThingRenamed:
    """A thing (an object, a slide, a sheet) was given another name (D550): its id and its new name."""

    id: str
    name: str

    def to_data(self) -> dict:
        """The plain-data form of the event, as sent to clients."""
        return {"type": "thing_renamed", "id": self.id, "name": self.name}


@dataclass(frozen=True)
class ThingDescribed:
    """A thing was given another description (D1317, D1318): its id and the new words (``""``: none)."""

    id: str
    description: str

    def to_data(self) -> dict:
        """The plain-data form of the event, as sent to clients."""
        return {"type": "thing_described", "id": self.id, "description": self.description}


@dataclass(frozen=True)
class ObjectsChanged:
    """Objects of one holder changed. ``changed`` are their new state (added or altered), ``removed`` their
    ids, ``layer`` the key of the object stack the holder's objects lie in (the holder itself on a slide or a sheet,
    the whole text in composes, D1754), and ``order`` that stack afterwards, front first (D1740), so a view needs no
    query."""

    holder: str
    changed: tuple[VisualObject, ...]
    removed: tuple[str, ...]
    order: tuple[str, ...]
    layer: str

    def to_data(self) -> dict:
        """The plain-data form of the event, the same for everyone it is sent to."""
        return {
            "type": "objects",
            "holder": self.holder,
            "changed": [obj.to_data() for obj in self.changed],
            "removed": list(self.removed),
            "order": list(self.order),
            "layer": self.layer,
        }


# --------------------------------------------------------------------------- the model mixin
class ObjectModel[A: Anchor]:
    """Objects, their stacking order, their shapes and their image assets: the state and the operations all three
    apps share.

    An app's model inherits this next to :class:`~claudia_core.DocumentModel` and brings only what is its own:

    * ``holders()`` — the ids of the slides, sheets or paragraphs objects may sit on, in order.
    * ``check_anchor(anchor, body)`` — whether an object with this body fits where the anchor says it does (a
      slide's bounds, a cell of the sheet, an offset inside a paragraph). Raise ``ValueError`` with a sentence.
    * ``anchor_from_data(data)`` — read its own anchor.
    * ``chart_from_data(data)`` — read its own :class:`ChartDefinition`, if this app offers ``"chart"``
      among its ``object_kinds`` (an app that does not need raise the default ``NotImplementedError``).
    * ``styles`` — a :class:`~claudia_core.StyleBook`, which ``check_object`` looks a style up in.

    Objects lie over one another in an object stack, front first (D1740), kept by :class:`ObjectStacks` (D1753). Which
    stack a holder's objects lie in is ``layer_of(holder)``: the holder itself, unless the app says otherwise (a text
    keeps one stack for all its paragraphs, D1754)."""

    #: How many objects one slide, sheet or paragraph may hold.
    max_objects_per_holder: ClassVar[int] = MAX_OBJECTS_PER_HOLDER
    #: The smallest an object may be, in the app's own units.
    min_object_size: ClassVar[int] = MIN_OBJECT_SIZE
    #: How far a paste that would cover an object at the same corner is shifted right and down, again and again until
    #: nothing lies there (D1757); 0 for an app whose holders are not planes, where a paste stays where it was copied.
    paste_step: ClassVar[int] = 0
    #: The style whose letters are "the body text" a new picture is at least as tall as (D1332).
    body_text_style: ClassVar[str] = "body-text"
    #: The kinds of object this app offers (a subset of ``OBJECT_KINDS``).
    object_kinds: ClassVar[tuple[str, ...]] = OBJECT_KINDS
    #: The sentence a person is told when the name she gives is another thing's, by the kind of that thing. One sentence
    #: per kind, since another language says "ein Bild" but "eine Form" (CODE-78, D1510). An app adds the kinds of
    #: thing it names besides its objects.
    name_taken: ClassVar[Mapping[str, str]] = {
        "text": N_("There is already a text box called “{name}”"),
        "shape": N_("There is already a shape called “{name}”"),
        "image": N_("There is already a picture called “{name}”"),
        "chart": N_("There is already a chart called “{name}”"),
        "container": N_("There is already a container called “{name}”"),
        "table": N_("There is already a table called “{name}”"),
        GROUP: N_("There is already a group called “{name}”"),
    }

    def __init__(self) -> None:
        self.objects: dict[str, VisualObject[A]] = {}
        #: What the objects show and the document keeps once, kind by kind (D1431).
        self.assets: dict[str, AssetStore] = {kind.name: AssetStore(kind, self) for kind in ASSET_KINDS}
        #: Every object stack of the document, front first (D1740, D1753).
        self.stacks = ObjectStacks()
        self._on: dict[
            str, list[str]
        ] = {}  # holder id -> the ids of the objects at it; a key for every holder there is
        #: Changes whenever the objects' paragraphs may be read in another order or be another list item. An object
        #: came, went or moved to another holder, or its paragraph's item or style changed; typing in an object
        #: does not count. Part of what a ``ParagraphHost`` reports as its ``structure_version``.
        self.paragraph_order = 0

    # -- the assets, kind by kind (D1431) ---------------------------------------------
    @property
    def images(self) -> AssetStore[ImageAsset]:
        """The decoded pictures, by id."""
        return self.assets["image"]

    @property
    def shapes(self) -> AssetStore[ShapeDefinition]:
        """The shapes' outlines, by id."""
        return self.assets["shape"]

    @property
    def charts(self) -> AssetStore[ChartDefinition]:
        """The charts' definitions, by id; only the app reads them (E6.6)."""
        return self.assets["chart"]

    @property
    def containers(self) -> AssetStore[ContainerDefinition]:
        """The containers' definitions, by id (D390)."""
        return self.assets["container"]

    @property
    def tables(self) -> AssetStore[TableDef]:
        """The tables, by id (D1201)."""
        return self.assets["table"]

    def users_of(self, kind: AssetKind, asset_id: str) -> list[str]:
        """The ids of what uses this asset: the objects that show it, and for an image the containers whose picture it
        is. An app may add what else of its own shows one."""
        users = [o.id for o in self.objects.values() if o.body.kind == kind.object_kind and o.body.ref == asset_id]
        if kind is IMAGE:
            users += [definition.id for definition in self.containers.values() if definition.image == asset_id]
        return users

    # -- the size of a new object (D1332) ------------------------------------------
    def least_new_size(self) -> int:
        """How tall a new picture or container is at least, in the app's own units: the font size of the body text
        style as it is now, and never less than :attr:`min_object_size` (the size is read as CSS pixels, which are the
        units objects are measured in, in every app)."""
        from .sizing import font_size_px  # sizing reads MIN_OBJECT_SIZE from here

        styles = getattr(self, "styles", None)
        if styles is None or self.body_text_style not in styles:
            return self.min_object_size
        size = font_size_px(styles.resolved(self.body_text_style).get("font-size"))
        return max(self.min_object_size, math.ceil(size - 1e-9)) if size else self.min_object_size

    def room_for_new_object(self, anchor: A | None) -> int | None:  # noqa: ARG002 - an app that has room uses it
        """How wide a new object that hangs at ``anchor`` may be at most, in the app's own units; ``None`` when the
        app sets no limit (a sheet). A text says its column, a slide what is left of it to the right (D1332)."""
        return None

    # -- what the app brings -----------------------------------------------------
    def holders(self) -> Iterable[str]:
        """The ids of the holders objects may sit on (slides, sheets, paragraphs), in order."""
        raise NotImplementedError

    def check_anchor(self, anchor: A, body: ObjectBody) -> None:
        """``ValueError`` with a sentence unless an object with this body may sit at this anchor."""
        raise NotImplementedError

    def anchor_from_data(self, data: dict) -> A:
        """Read this app's anchor from its plain-data form; ``ValueError`` if it is not one."""
        raise NotImplementedError

    def chart_from_data(self, data: dict) -> ChartDefinition:
        """Read this app's chart definition from its plain-data form; ``ValueError`` if it is not one.

        Only apps that put ``"chart"`` in ``object_kinds`` need override this: the default is never reached by a
        :class:`~claudia_core.DefineAsset` or :class:`~claudia_core.UpdateAsset` of a chart unless an app issues
        one."""
        raise NotImplementedError

    def turn_command(self, object_id: str, rotation: int) -> RotateObject:
        """The command that turns an object to ``rotation`` degrees clockwise: any whole number, read modulo a whole
        turn (−20 is 340), carrying the place the object must be moved to for its turned outline to be allowed (see
        :meth:`turned_anchor`) when that is not where it is.
        A chart and a table do not turn (``ValueError``; D1021, D1224)."""
        if not _is_whole(rotation):
            raise ValueError("the rotation must be whole degrees")
        obj = self.get_object(object_id)
        stiff = self.stiff_kind(object_id)
        if stiff is not None:
            why = _GROUP_NOT_TURNED[stiff] if obj.body.kind == GROUP else _NOT_TURNED[stiff]
            raise Refusal(why)
        turned = rotation % 360
        if isinstance(obj.anchor, GroupAnchor):
            return self.turn_member_command(object_id, turned)
        anchor = self.turned_anchor(obj, turned)
        from .object_commands import RotateObject  # (the commands are built on this module)

        return RotateObject(object_id, turned, None if anchor == obj.anchor else anchor.to_data())

    def stiff_kind(self, object_id: str) -> str | None:
        """Why an object does not turn: the kind of what does not turn in it (``"chart"``, ``"table"``), the object
        itself or, in a group, a member at any depth (D1748); ``None`` when it turns."""
        for inner in (object_id, *self.walk(object_id)):
            kind = self.objects[inner].body.kind
            if kind in _NOT_TURNED:
                return kind
        return None

    def can_turn_object(self, object_id: str) -> bool:
        """Does this object turn? A group only when every member, nested ones too, does (D1748)."""
        return self.stiff_kind(object_id) is None

    # -- where an object is, in its holder's own units (the seam groups need) -------------
    def point_of(self, anchor: A) -> tuple[int, int]:
        """The top-left corner of an object's (unturned) frame where ``anchor`` puts it, in the units of its holder.
        An app whose holders are planes says so; a group's members are always in their group's plane."""
        raise Refusal("Objects cannot be grouped here yet.")

    def anchor_at(self, like: A, x: int, y: int) -> A:
        """An anchor on the same holder as ``like``, with the corner at ``(x, y)`` of its plane."""
        raise Refusal("Objects cannot be grouped here yet.")

    def kept_in(self, anchor: A, body: ObjectBody) -> A:
        """The anchor nearest ``anchor`` at which ``body`` lies wholly on its holder. An app whose holders are planes
        says so; this one has nothing to keep in."""
        del body
        return anchor

    def paste_anchors(self, placed: Sequence[tuple[A, ObjectBody]]) -> list[A]:
        """Where pasted objects land on their holder (D1757): where they were copied from, shifted together by
        ``paste_step`` right and down as often as one of them would lie with its corner on an object's corner there,
        each kept on the holder."""
        anchors = [anchor for anchor, _body in placed]
        if not self.paste_step or not anchors:
            return anchors
        taken = {self.corner_of(obj) for obj in self.objects_on(anchors[0].holder)}
        corners = [self.point_of(anchor) for anchor in anchors]
        shift = 0
        while any((x + shift, y + shift) in taken for x, y in corners):
            shift += self.paste_step
        return [
            self.kept_in(self.anchor_at(anchor, x + shift, y + shift), body)
            for (anchor, body), (x, y) in zip(placed, corners, strict=True)
        ]

    def corner_of(self, obj: VisualObject[A]) -> tuple[int, int]:
        """Where an object's corner is in its holder's plane: its group's, or the app's."""
        anchor: Any = obj.anchor
        return (anchor.x, anchor.y) if isinstance(anchor, GroupAnchor) else self.point_of(anchor)

    def anchor_like(self, obj: VisualObject[A], x: int, y: int) -> Any:
        """An anchor on the holder of ``obj`` with the corner at ``(x, y)`` of its plane."""
        anchor: Any = obj.anchor
        return GroupAnchor(anchor.group, x, y) if isinstance(anchor, GroupAnchor) else self.anchor_at(anchor, x, y)

    def read_anchor(self, data: dict) -> Any:
        """Read an anchor: a member's, which the core knows (D1746), or the app's."""
        return GroupAnchor.from_data(data) if data.get("kind") == GROUP else self.anchor_from_data(data)

    def turned_anchor(self, obj: VisualObject[A], rotation: int) -> A:
        """Where ``obj`` has to sit for a turn to ``rotation`` to be allowed: its own anchor unless this app keeps what
        is in a holder inside it (a slide does), in which case the nearest place that keeps the turned outline in.
        ``ValueError`` with a sentence when there is no such place."""
        return obj.anchor

    # -- the stack ---------------------------------------------------------------
    def layer_of(self, holder: str) -> str:
        """The key of the object stack the objects of ``holder`` lie in: the holder itself (a slide, a sheet). An app
        whose holders share one object layer says so (a text, D1754)."""
        return holder

    def key_of(self, holder: str) -> str:
        """The key of the stack the objects of ``holder`` lie in: a group's own (D1746), else ``layer_of``'s."""
        return holder if self.is_group(holder) else self.layer_of(holder)

    def is_group(self, object_id: str) -> bool:
        """Is this the id of an object group?"""
        obj = self.objects.get(object_id)
        return obj is not None and obj.body.kind == GROUP

    def open_holder(self, holder: str) -> None:
        """Make room for a holder's objects (called when a slide, sheet or paragraph appears)."""
        self._on.setdefault(holder, [])
        self.stacks.open(self.key_of(holder))

    def close_holder(self, holder: str) -> None:
        """Forget a holder; refused while it still holds objects."""
        if self._on.get(holder):
            raise ValueError(f"{holder!r} still has objects; remove them first")
        self._on.pop(holder, None)
        if self.key_of(holder) == holder:
            self.stacks.close(holder)

    def objects_on(self, holder: str) -> list[VisualObject[A]]:
        """The objects of a holder, front first (D1740)."""
        return [self.objects[object_id] for object_id in self.stack_of(holder)]

    def painting_order(self, holder: str) -> list[VisualObject[A]]:
        """The objects of a holder back to front: the order a painter draws them in, so that what lies in front is
        drawn last, and the order office files list them in (pptx, odp, xlsx, ods)."""
        return self.objects_on(holder)[::-1]

    def layer_painting_order(self, layer: str) -> list[VisualObject[A]]:
        """Every object of an object layer back to front, whatever holder it is at: how a painter draws a text, whose
        paragraphs share one layer (D1754)."""
        return [self.objects[object_id] for object_id in reversed(self.stacks.stack_of(layer))]

    def all_on(self, holder: str) -> list[VisualObject[A]]:
        """The objects of a holder with what their groups hold, front first, each group before its members: what is
        read (search, the ai, a screen reader, D1740) and what a view is sent."""
        return [self.objects[inner] for obj in self.objects_on(holder) for inner in (obj.id, *self.walk(obj.id))]

    def drawn_on(self, holder: str) -> list[VisualObject[A]]:
        """What is drawn on a holder, back to front, with every group opened: each member where it lies on the holder,
        at the angle it has there, as an object of the holder (its anchor the app's): what a file that keeps no frame
        for a group (odp, D1755) writes its members as."""
        drawn: list[VisualObject[A]] = []
        for obj in self.painting_order(holder):
            x, y = self.corner_of(obj)
            self._draw(obj, Frame(x, y, obj.body.w, obj.body.h), obj.body.rotation, obj, drawn)
        return drawn

    def _draw(self, obj: VisualObject[A], frame: Frame, rotation: int, top: VisualObject[A], out: list) -> None:
        """Add ``obj``, which lies at ``frame`` turned ``rotation`` on the holder of ``top``, or what it holds."""
        if obj.body.kind != GROUP:
            out.append(replace(obj, anchor=self.anchor_like(top, frame.x, frame.y)).with_body(rotation=rotation))
            return
        for member_id in reversed(self.stacks.stack_of(obj.id)):
            member = self.objects[member_id]
            anchor: Any = member.anchor
            within = Frame(anchor.x, anchor.y, member.body.w, member.body.h)
            x, y, turned = out_of_group(within, member.body.rotation, frame, rotation)
            self._draw(member, Frame(x, y, member.body.w, member.body.h), turned, top, out)

    def stack_of(self, holder: str) -> tuple[str, ...]:
        """The objects of a holder in the order they lie, front first (D1740): its stack, or its part of the stack of
        the layer it shares with other holders."""
        layer = self.key_of(holder)
        if layer == holder:
            return self.stacks.stack_of(holder)
        here = self._on.get(holder)
        if not here:
            return ()
        return tuple(object_id for object_id in self.stacks.stack_of(layer) if object_id in here)

    # -- reading -----------------------------------------------------------------
    def get_object(self, object_id: str) -> VisualObject[A]:
        """The object with this id; ``ValueError`` if there is none."""
        try:
            return self.objects[object_id]
        except KeyError:
            raise ValueError(f"no object {object_id!r}") from None

    def selection_of(self, object_id: str) -> tuple[ObjectSet, ...]:
        """The selection a command about this object touches, or ``()`` if it is gone: the object, or for a member of a
        group its outermost group, which is held whole (D1749)."""
        if object_id not in self.objects:
            return ()
        outer = self.objects[self.outermost(object_id)]
        return (ObjectSet(outer.holder, frozenset({outer.id})),)

    def outermost(self, object_id: str) -> str:
        """The outermost group an object is a member of, or the object itself."""
        while self.is_group(self.objects[object_id].holder):
            object_id = self.objects[object_id].holder
        return object_id

    def depth_of(self, object_id: str) -> int:
        """How many groups an object lies in: 0 for one on a slide, a sheet or a paragraph."""
        depth = 0
        while self.is_group(self.objects[object_id].holder):
            object_id, depth = self.objects[object_id].holder, depth + 1
        return depth

    def nesting_of(self, object_id: str) -> int:
        """How many groups deep an object is in itself: 0 for one that is no group, 1 for a group of plain objects."""
        if not self.is_group(object_id):
            return 0
        return 1 + max((self.nesting_of(member) for member in self.stacks.stack_of(object_id)), default=0)

    def walk(self, object_id: str) -> Iterator[str]:
        """The members of a group and theirs, each group before its own members, front first; nothing for an object
        that is no group."""
        if not self.is_group(object_id):
            return
        for member in self.stacks.stack_of(object_id):
            yield member
            yield from self.walk(member)

    # -- names (D550, D551) --------------------------------------------------------
    def named_things(self) -> Iterator[tuple[str, str, str]]:
        """``(kind, id, name)`` of everything in this document that has a name: the objects here, and whatever else the
        app names (its slides, sheets) by adding to this. One namespace for all of it (D550)."""
        for obj in self.objects.values():
            if obj.body.name:
                yield obj.body.kind, obj.id, obj.body.name

    def unnamed_things(self) -> Iterator[tuple[str, str]]:
        """``(kind, id)`` of everything that could have a name and has none: what a document from before names holds. An
        app that names more than its objects adds to this, as it does to :meth:`named_things`."""
        for obj in self.objects.values():
            if not obj.body.name:
                yield obj.body.kind, obj.id

    def has_thing(self, thing_id: str) -> bool:
        """Is there an object, slide or sheet with this id, named or not?"""
        return any(i == thing_id for _kind, i, _name in self.named_things()) or any(
            i == thing_id for _kind, i in self.unnamed_things()
        )

    def thing_name(self, thing_id: str) -> str:
        """The name of the thing with this id, ``""`` if it has none; ``ValueError`` if there is no such thing."""
        return self.get_object(thing_id).body.name

    def set_thing_name(self, thing_id: str, name: str) -> str:
        """Give the thing this (checked) name; returns the one it had. An app that names more than its objects
        overrides this for its own things and hands the rest on."""
        old = self.get_object(thing_id)
        self.replace_object(old.with_body(name=name))
        return old.body.name

    def rename_command(self, thing_id: str, name: str) -> Command:
        """The command that gives the thing this (checked) name. An app whose things are renamed another way (a named
        range, whose formulas are rewritten with it) overrides this for them."""
        from .object_commands import RenameThing  # (the commands are built on this module)

        return RenameThing(thing_id, name)

    def name_is_fixed(self, thing_id: str) -> bool:
        """Is the name of this thing worked out, so that nobody can change it? (A heading is called by its title.)"""
        return False

    def thing_description(self, thing_id: str) -> str:
        """What the thing with this id says to someone who cannot see it, or the note a person made on it (D1317),
        ``""`` if it has none; ``ValueError`` if there is no such thing. The apps answer for what they name beyond
        the objects (a paragraph, a slide, a sheet) by overriding this and :meth:`set_thing_description`."""
        return self.get_object(thing_id).body.description

    def set_thing_description(self, thing_id: str, description: str) -> str:
        """Give the thing these words (``""``: none); returns the ones it had. An object is described by
        :class:`DescribeObject`, which also says whether it is decoration, so it is refused here; an app that
        describes more than its objects overrides this for its own things and hands the rest on."""
        self.get_object(thing_id)
        raise ValueError("an object is described with DescribeObject, which also says whether it is decoration")

    def rename_thing(self, ctx: Context, thing_id: str, name: str) -> tuple[str, tuple[Command, ...]]:
        """Give the thing this (checked) name; returns the one it had and the commands that, done after the old name
        is back, put back everything else the rename changed. An app whose rename changes more than the name (a
        sheet's name is in the formulas that read it) overrides this and emits what its clients must hear."""
        return self.set_thing_name(thing_id, name), ()

    def check_thing_name(self, thing_id: str, name: str, *, shared: bool = True) -> None:
        """``ValueError`` with a sentence unless ``name`` may be the name of the thing ``thing_id`` (``""`` is no name
        and always allowed): written tidily, a good name, and nobody else's, however capitals and spaces are written.
        A thing that keeps the name it has is not judged against the others again, so a clash that an older document
        holds does not stop its thing from being changed for another reason. With ``shared`` false (what an old log
        replays with, D550, D552) the others are not looked at at all."""
        if not name:
            return
        problem = name_problem(name)
        if problem is not None:
            raise problem
        if clean_name(name) != name:
            raise Refusal("a name is written without spaces around it or twice in a row")
        if shared and not self._keeps_name(thing_id, name):
            self.check_name_free(thing_id, name)

    def _keeps_name(self, thing_id: str, name: str) -> bool:
        """Is ``name`` (as far as capitals go) the name the thing ``thing_id`` has now? ``False`` for a new thing."""
        try:
            return name_key(self.thing_name(thing_id)) == name_key(name)
        except ValueError:
            return False

    def name_holder(self, thing_id: str, name: str, ignoring: tuple[str, ...] = ()) -> tuple[str, str] | None:
        """``(kind, name)`` of another thing that already has this name, however capitals and spaces are written.
        Things of the kinds in ``ignoring`` do not count (a name of a range is checked against things only)."""
        key = name_key(name)
        for kind, other, other_name in self.named_things():
            if other != thing_id and kind not in ignoring and name_key(other_name) == key:
                return kind, other_name
        return None

    def check_name_free(self, thing_id: str, name: str, ignoring: tuple[str, ...] = ()) -> None:
        """``ValueError`` with a sentence unless nobody but ``thing_id`` has this name. Only this half of the check is
        for commands that may be in an old log (D550): what was written before names were shared is not tidied or
        judged again, it only never gets a new clash."""
        holder = self.name_holder(thing_id, name, ignoring)
        if holder is not None:
            kind, other_name = holder
            taken = self.name_taken.get(kind, N_("Something else is already called “{name}”"))
            raise Refusal(taken, name=other_name)

    def names_in_use(self) -> list[str]:
        """Every name in this document, for choosing a free one (:func:`~claudia_core.free_name`)."""
        return [name for _kind, _id, name in self.named_things()]

    def picture_of(self, body: ObjectBody) -> str | None:
        """The id of the image asset that draws ``body``: its own picture, or for a container the picture last
        made from its text (``None`` for a container nothing has been made for yet, and for kinds drawn otherwise).
        Everything that draws or exports a picture asks this, so a container is a picture to it (D394)."""
        if body.image is not None:
            return body.image
        if body.container is not None and body.container in self.containers:
            return self.containers[body.container].image
        return None

    def style_in_use(self, style_id: str) -> bool:
        """Does any object have this style, for itself or for its words, or does any box of a table? (Asked by the core
        style commands before they take a style back.)"""
        return any(style_id in object_styles(obj.body) for obj in self.objects.values()) or any(
            p.style == style_id for table in self.tables.values() for p in table.all_paragraphs()
        )

    def restyle_users(self, old: str, new: str) -> list[Command]:
        """The commands that put every object that has the style ``old`` (for itself or for its words) under ``new``
        instead, in object order (asked by the deletion of a style, D226)."""
        from .object_commands import SetObjectStyle, SetParagraphStyle  # (the commands are built on this module)

        commands: list[Command] = []
        for obj in self.objects.values():
            if obj.body.style == old:
                commands.append(SetObjectStyle(obj.id, new))
            if obj.body.paragraph is not None and obj.body.paragraph.style == old:
                commands.append(SetParagraphStyle(obj.id, new))
        return commands

    # -- list items (E9.21, step D): the words of an object may be an item of a list ------------------
    def _words(self, object_id: str) -> Paragraph:
        paragraph = self.get_object(object_id).body.paragraph
        if paragraph is None:
            raise ValueError("an image carries no text")
        return paragraph

    def object_item(self, object_id: str) -> ListItem | None:
        """The list item the words of this object are (an object has one paragraph, D181)."""
        return self._words(object_id).item

    def put_object_item(self, object_id: str, item: ListItem | None) -> ObjectsChanged:
        """Make the words of this object an item as ``item`` says (``None``: none); the event tells the clients."""
        new = self.get_object(object_id).with_body(paragraph=self._words(object_id).with_item(item))
        self.replace_object(new)
        return self.objects_changed(new.holder, changed=(new,))

    def object_generated(self, object_id: str) -> Generated | None:
        """The options of the table of contents (agenda) the words of this object are, or ``None``."""
        return self._words(object_id).generated

    def put_object_generated(self, object_id: str, generated: Generated | None) -> ObjectsChanged:
        """Make the words of this object a table of contents (an agenda) as ``generated`` says, or plain again; only
        an object without words can become one. The event tells the clients."""
        new = self.get_object(object_id).with_body(paragraph=self._words(object_id).with_generated(generated))
        self.replace_object(new)
        return self.objects_changed(new.holder, changed=(new,))

    def insert_object_text(
        self, object_id: str, offset: int, text: str, runs: list[Run], fields: tuple[Field, ...] = ()
    ) -> ObjectsChanged:
        """Type ``text``, written as ``runs`` say and with the ``fields`` of its U+FFFC, into the words of this object
        at ``offset`` (step G); the event tells the clients. An agenda takes no typing."""
        words = self._words(object_id)
        if words.generated is not None and text:
            raise ValueError("an agenda takes no typing: its entries come from the slide titles")
        return self._put_words(object_id, words.typed(offset, text, runs, fields))

    def remove_object_text(
        self, object_id: str, start: int, end: int
    ) -> tuple[str, list[Run], tuple[Field, ...], ObjectsChanged]:
        """Cut ``start <= i < end`` out of the words of this object: what was cut, with its runs and fields, and the
        event."""
        kept, text, runs, fields = self._words(object_id).cut(start, end)
        return text, runs, fields, self._put_words(object_id, kept)

    def object_fields(self, object_id: str) -> tuple[Field, ...]:
        """The fields in the words of this object (step H)."""
        return self._words(object_id).fields

    def put_object_fields(self, object_id: str, fields: tuple[Field, ...]) -> ObjectsChanged:
        """Give the words of this object other fields at their U+FFFC; the event tells the clients."""
        return self._put_words(object_id, self._words(object_id).with_fields(fields))

    def _put_words(self, object_id: str, words: Paragraph) -> ObjectsChanged:
        new = self.get_object(object_id).with_body(paragraph=words)
        self.replace_object(new)
        return self.objects_changed(new.holder, changed=(new,))

    # -- typing (claudia_core.TypingHost): the words of an object, character by character (step G, D1470) ----------
    # Where an app's paragraphs are only the words of its objects (creates, a workbook's slides), these are its typing;
    # composes, whose text has paragraphs of its own, answers them itself.
    def insert_text(
        self, paragraph_id: str, offset: int, text: str, runs: list[Run], fields: tuple[Field, ...] = ()
    ) -> tuple[object, ...]:
        """Type into the words of an object; the event that tells the clients."""
        return (self.insert_object_text(paragraph_id, offset, text, runs, fields),)

    def remove_text(
        self, paragraph_id: str, start: int, end: int
    ) -> tuple[str, list[Run], tuple[Field, ...], tuple[object, ...]]:
        """Cut characters out of the words of an object."""
        text, runs, fields, event = self.remove_object_text(paragraph_id, start, end)
        return text, runs, fields, (event,)

    def text_regions(self, paragraph_id: str, start: int, end: int) -> tuple[Region, ...]:
        """The object whose words change."""
        return self.selection_of(paragraph_id)

    def text_moved(self, command: TextCommand) -> tuple[object, ...]:
        """Nothing hangs from the words of an object: nothing follows."""
        return ()

    def object_list_in_use(self, list_id: str) -> bool:
        """Are the words of any object an item of this list?"""
        return any(
            obj.body.paragraph is not None
            and obj.body.paragraph.item is not None
            and obj.body.paragraph.item.list == list_id
            for obj in self.objects.values()
        )

    # -- redaction (D720, D723) ---------------------------------------------------
    @classmethod
    def blank_chart(cls, definition: dict) -> dict:
        """A chart's definition with what people wrote in it gone and its shape kept (its id, what it reads), for
        redaction. Only an app that has charts knows their content; the default refuses."""
        from .errors import RedactionError

        raise RedactionError(f"{getattr(cls, 'app', cls.__name__)} documents cannot blank a chart")

    def blank_objects(self, parts: frozenset[str] | None) -> None:
        """Blank the objects whose id is in ``parts`` (all of them for ``None``), in place, for redacting an import
        (D723): their words become filler of the same length, their description and import record lose what a
        person wrote, and the pictures, containers' texts and charts they show are blanked with them. Ids, places,
        sizes and styles stay."""
        chosen = [obj for obj in self.objects.values() if parts is None or obj.id in parts]
        for obj in chosen:
            body = obj.body
            if body.image is not None and body.image in self.images:
                self.images.put(self.images[body.image].blanked())
            if body.container is not None and body.container in self.containers:
                definition = self.containers[body.container]
                if definition.image is not None and definition.image in self.images:
                    self.images.put(self.images[definition.image].blanked())
                self.containers.put(definition.redacted())
            if body.table is not None and body.table in self.tables:
                self.tables.put(self.tables[body.table].blanked(keep_length=True))
            if body.chart is not None and body.chart in self.charts:
                blank = self.blank_chart(self.charts[body.chart].to_data())
                self.charts.put(self.chart_from_data(blank))
            self.objects[obj.id] = replace(obj, body=blank_body(body, keep_length=True))

    # -- tables (D1201) ------------------------------------------------------------------------------------------
    def check_table(self, definition: TableDef) -> None:
        """``ValueError`` with a sentence unless this table may be in this document. An app adds what only it knows
        (composes: that the look exists and the styles it names fit); the table's own checks are always made."""
        definition.check()

    # -- the words of a table's boxes (D1210) ----------------------------------------------------------------------
    def is_entry(self, paragraph_id: str) -> bool:
        """Is this the id of a box of a table the document has (and is it a box that holds words of its own)?"""
        found = parse_entry_id(paragraph_id)
        if found is None or found[0] not in self.tables:
            return False
        table = self.tables[found[0]]
        return found[1] in table.rows and found[2] in table.column_ids()

    def entry_words(self, paragraph_id: str) -> Paragraph:
        """The paragraph of a box: what is typed into, cut from and styled. ``ValueError`` if it names no box."""
        if not self.is_entry(paragraph_id):
            raise ValueError(f"no table box {paragraph_id!r}")
        table, row, col = parse_entry_id(paragraph_id)  # type: ignore[misc]
        return self.tables[table].paragraph(row, col)

    def put_entry_words(self, paragraph_id: str, words: Paragraph) -> None:
        """Put these words in a box; a box with no words and no style of its own is not kept (it follows the look)."""
        table, row, col = parse_entry_id(paragraph_id)  # type: ignore[misc]
        definition = self.tables[table]
        empty = not words.text and not words.style and not words.fields
        self.tables.replace(definition.with_entries([(row, col, None if empty else words)]))

    def check_entry_edit(self, paragraph_id: str) -> None:
        """``ValueError`` unless words may be typed into this box: a box a merge covers takes none."""
        table, row, col = parse_entry_id(paragraph_id)  # type: ignore[misc]
        if self.tables[table].covered(row, col):
            raise ValueError("a merged box holds its words in its top-left box")

    def check_object(self, obj: VisualObject[A]) -> None:
        """``ValueError`` with a sentence if this object cannot exist in this document as it is now.

        The shared checks are here; ``check_anchor`` adds the app's own."""
        body = obj.body
        if not isinstance(body.id, str) or not _ID.fullmatch(body.id):
            raise ValueError(f"object id {body.id!r}: lower-case letters, digits, '-' and '_', starting with a letter")
        if obj.holder not in self._on:
            # ``_on`` has a key for every holder that exists (``open_holder``/``close_holder``), so
            # this is O(1). Asking ``holders()`` instead would walk every paragraph of a text on every check.
            raise ValueError(f"unknown holder {obj.holder!r}")
        if body.kind not in self.object_kinds:
            raise ValueError(f"unknown kind {body.kind!r}: an object is one of {', '.join(self.object_kinds)}")
        styles = getattr(self, "styles", None)
        if body.kind == GROUP:
            self._check_group(obj)
        elif styles is not None:
            self._check_slot(styles, body.kind, 0, body.style)
        aspect = self._check_visual(body)
        self._check_size(body, aspect)
        self._check_words(body, styles)
        if not _is_whole(body.rotation) or not 0 <= body.rotation < 360:
            raise ValueError("the rotation must be whole degrees from 0 to 359")
        if type(body.snap) is not bool:
            raise ValueError("snap must be true or false")
        self._check_description(body)
        self.check_thing_name(body.id, body.name)
        anchor: Any = obj.anchor
        if isinstance(anchor, GroupAnchor):
            self._check_member(obj, anchor)
        else:
            self.check_anchor(obj.anchor, body)

    def _check_words(self, body: ObjectBody, styles: Any) -> None:
        """A text box and a shape carry a paragraph, even an empty one, in a style that fits; nothing else does."""
        if body.kind in ("image", "chart", "container", "table", GROUP):
            if body.paragraph is not None:
                raise ValueError(f"a {body.kind} carries no text")
            return
        if body.paragraph is None:
            raise ValueError(f"a {body.kind} object carries a paragraph, even an empty one")
        body.paragraph.check()
        if styles is not None:
            self._check_slot(styles, body.kind, 1, body.paragraph.style)

    def _check_group(self, obj: VisualObject[A]) -> None:
        """A group has no style, words or definition of its own; turned, it holds nothing that does not turn (D1748)."""
        if obj.body.style:
            raise ValueError("a group has no style of its own")
        if obj.body.rotation and obj.id in self.objects:
            stiff = self.stiff_kind(obj.id)
            if stiff is not None:
                raise Refusal(_GROUP_NOT_TURNED[stiff])

    def _check_member(self, obj: VisualObject[A], anchor: GroupAnchor) -> None:
        """A member lies in its group's frame, eight groups deep at most, and nothing that does not turn lies in a
        turned group (D1746, D1748)."""
        group = self.objects.get(anchor.group)
        if group is None or group.body.kind != GROUP:
            raise ValueError(f"no group {anchor.group!r}")
        body = obj.body
        out = outline_box(anchor.x, anchor.y, body.w, body.h, body.rotation)
        if out.x < 0 or out.y < 0 or out.x + out.w > group.body.w or out.y + out.h > group.body.h:
            raise ValueError("a member lies inside its group's frame")
        if 1 + self.depth_of(group.id) + self.nesting_of(obj.id) > MAX_GROUP_DEPTH:
            raise Refusal("Groups go eight deep at most.")
        stiff = body.kind if body.kind in _NOT_TURNED else (self.stiff_kind(obj.id) if obj.id in self.objects else None)
        if stiff is not None and any(self.objects[g].body.rotation for g in self._groups_around(group.id)):
            raise Refusal(_TURNED_GROUP_REFUSES[stiff])

    def _groups_around(self, group_id: str) -> Iterator[str]:
        """A group and every group it lies in, inner first."""
        while True:
            yield group_id
            holder = self.objects[group_id].holder
            if not self.is_group(holder):
                return
            group_id = holder

    @staticmethod
    def _check_description(body: ObjectBody) -> None:
        """``ValueError`` unless the description is short text and a decorative object has none."""
        if not isinstance(body.description, str) or len(body.description) > MAX_ALT_CHARS:
            raise Refusal("the description is text of at most {limit} characters", limit=MAX_ALT_CHARS)
        if type(body.decorative) is not bool:
            raise ValueError("decorative must be true or false")
        if body.decorative and body.description:
            raise ValueError("a decorative object has no description")

    @staticmethod
    def _check_slot(styles: Any, kind: str, index: int, style_id: str) -> None:
        """``ValueError`` unless ``style_id`` exists and fits slot ``index`` of an object of ``kind``: the
        container's slot (0) or the words' (1) — see :data:`claudia_core.facets.SLOTS` (D304, D316)."""
        if style_id not in styles:
            raise ValueError(f"unknown {'paragraph ' if index else ''}style {style_id!r}")
        slot = SLOTS.slots_of(kind)[index]
        style = styles.get(style_id)
        if not fits(style.kind, slot):
            raise ValueError(
                f"“{style.name}” is a {style.kind} style and cannot be put into the {slot.name} of a {kind} object"
            )

    def _check_visual(self, body: ObjectBody) -> float | None:
        """What ``body.kind`` requires of ``shape``/``image``/``imported``/``chart``, and the aspect ratio (if
        any) it keeps. Each kind's own requirements are a small method of its own below, rather than one long
        dispatch, now that there are four kinds to tell apart."""
        checks = {
            GROUP: self._check_text_visual,  # nothing to point at, like a text box
            "text": self._check_text_visual,
            "shape": self._check_shape_visual,
            "chart": self._check_chart_visual,
            "image": self._check_image_visual,
            "container": self._check_container_visual,
            "table": self._check_table_visual,
        }
        return checks[body.kind](body)

    @staticmethod
    def _check_text_visual(body: ObjectBody) -> None:
        if body.ref is not None or body.imported is not None:
            raise ValueError(f"a {'group' if body.kind == GROUP else 'text box'} points at no definition")

    def _check_shape_visual(self, body: ObjectBody) -> float | None:
        self._check_ref(body, "shape", self.shapes)
        return self.shapes[str(body.ref)].aspect

    def _check_chart_visual(self, body: ObjectBody) -> None:
        self._check_ref(body, "chart", self.charts)
        # a chart keeps no fixed aspect ratio (falls through to the implicit ``None``)

    def _check_container_visual(self, body: ObjectBody) -> None:
        self._check_ref(body, "container", self.containers, label="container")
        # the picture scales with the frame the person gives it, and keeps no fixed ratio of its own

    def _check_table_visual(self, body: ObjectBody) -> None:
        self._check_ref(body, "table", self.tables)
        # the layout works out the height from the words: ``h`` is only what it was last found to be

    def _check_image_visual(self, body: ObjectBody) -> float | None:
        if body.ref is None or body.imported is None:
            raise ValueError("an image object needs an image and its import record")
        self._check_ref(body, "image", self.images)
        if body.imported.asset != body.ref:
            raise ValueError("the import record's asset does not match the object's image")
        return self.images[body.ref].aspect

    @staticmethod
    def _check_ref(body: ObjectBody, noun: str, known: Mapping[str, Any], *, label: str | None = None) -> None:
        """``ValueError`` unless ``body`` points at a definition of its kind that the document knows, and (unless it
        is an image) has no import record."""
        label = label or noun
        if body.imported is not None and noun != "image":
            raise ValueError(f"a {body.kind} object has no import record")
        if body.ref is None:
            raise ValueError(f"a {body.kind} object needs a {label}")
        if body.ref not in known:
            raise ValueError(f"this document does not know the {label} {body.ref!r}")

    def _check_size(self, body: ObjectBody, aspect: float | None) -> None:
        if not all(_is_whole(value) for value in (body.w, body.h)):
            raise ValueError("w and h must be whole numbers")
        if body.w < self.min_object_size or body.h < self.min_object_size:
            raise Refusal(
                "the size must be at least {least} by {least} units",
                least=self.min_object_size,
            )
        if aspect is not None and abs(body.w - aspect * body.h) > ASPECT_TOLERANCE:
            raise Refusal("this object keeps its proportions (width divided by height is {aspect:g})", aspect=aspect)

    # -- changing (used by the commands) -----------------------------------------
    def insert_object(self, obj: VisualObject[A], at: int | None = None) -> None:
        """Add a checked object in front of the others of its layer, or at place ``at`` of its stack (0 is the
        front)."""
        if obj.id in self.objects:
            raise ValueError(f"object {obj.id!r} exists already")
        self.check_object(obj)
        here = self._on[obj.holder]
        if len(here) >= self.max_objects_per_holder:
            raise Refusal(
                "a holder has at most {limit} objects",
                limit=self.max_objects_per_holder,
            )
        self.stacks.put(obj.id, self.key_of(obj.holder), 0 if at is None else at)
        here.append(obj.id)
        self.objects[obj.id] = obj
        if obj.body.kind == GROUP:
            self._on[obj.id] = []
            self.stacks.open(obj.id)
        self.paragraph_order += 1

    def delete_object(self, object_id: str) -> tuple[VisualObject[A], int]:
        """Take an object away; returns it and the place it had in its stack. A group goes only when it holds nothing
        (``delete_tree`` takes its members with it); a member only while its group keeps two."""
        obj = self.get_object(object_id)
        if self._on.get(object_id):
            raise ValueError("a group is taken away with its members")
        if self.is_group(obj.holder) and len(self._on[obj.holder]) <= 2:
            raise Refusal("A group keeps at least two objects; ungroup it first.")
        _layer, place = self.stacks.take(object_id)
        self._on[obj.holder].remove(object_id)
        del self.objects[object_id]
        if obj.body.kind == GROUP:
            del self._on[object_id]
            self.stacks.close(object_id)
        self.paragraph_order += 1
        return obj, place

    def delete_tree(self, object_id: str) -> tuple[VisualObject[A], int, tuple[VisualObject[A], ...]]:
        """Take an object away with everything in it: returns it, its place, and its members as ``walk`` gives them,
        which ``insert_tree`` puts back."""
        holder = self.get_object(object_id).holder
        if self.is_group(holder) and len(self._on[holder]) <= 2:
            raise Refusal("A group keeps at least two objects; ungroup it first.")
        members = tuple(self.objects[member] for member in self.walk(object_id))
        for member in reversed(members):
            _key, _place = self.stacks.take(member.id)
            self._on[member.holder].remove(member.id)
            del self.objects[member.id]
            if member.body.kind == GROUP:
                del self._on[member.id]
                self.stacks.close(member.id)
        obj = self.get_object(object_id)
        _layer, place = self.stacks.take(object_id)
        self._on[obj.holder].remove(object_id)
        del self.objects[object_id]
        if obj.body.kind == GROUP:
            del self._on[object_id]
            self.stacks.close(object_id)
        self.paragraph_order += 1
        return obj, place, members

    def insert_tree(self, obj: VisualObject[A], at: int | None, members: Sequence[VisualObject[A]]) -> None:
        """Put back an object with its members, as ``delete_tree`` gave them: each member behind those before it in
        its group."""
        self.insert_object(obj, at)
        for member in members:
            self.insert_object(member, len(self.stacks.stack_of(member.holder)))

    def replace_object(self, obj: VisualObject[A]) -> VisualObject[A]:
        """Swap in a changed (checked) version of an object that exists; returns the one it replaces.

        An object may move inside its holder but never to another one: that would be a different object as far
        as locks and stacking are concerned."""
        old = self.get_object(obj.id)
        if obj.holder != old.holder:
            raise ValueError("an object cannot change its holder")
        self.check_object(obj)
        self.objects[obj.id] = obj
        before, after = old.body.paragraph, obj.body.paragraph
        if (before is None) != (after is None) or (
            before is not None
            and after is not None
            and (before.item, before.style, before.generated) != (after.item, after.style, after.generated)
        ):
            self.paragraph_order += 1
        return old

    def carry_object(self, obj: VisualObject[A]) -> None:
        """Put the version of an object that the app's own rules carried elsewhere (its paragraph was joined away, an
        edit moved its anchor into another paragraph): it keeps its place in the stack, which must be the same layer.
        Nothing is checked: the app moved it by its own rules, not a person (D1754)."""
        old = self.get_object(obj.id)
        if obj.holder != old.holder:
            if self.key_of(obj.holder) != self.key_of(old.holder):
                raise ValueError("an object is carried only within its object layer")
            self._on[old.holder].remove(obj.id)
            self._on.setdefault(obj.holder, []).append(obj.id)
            self.paragraph_order += 1
        self.objects[obj.id] = obj

    def may_change_holder(self, obj: VisualObject[A], new: A) -> bool:  # noqa: ARG002 - an app that allows it looks
        """May a move take the object ``obj``, where it is now, to the other holder ``new`` puts it on (D1351, A4 of
        E6.31)? Not by default: on a slide or a sheet a move to another holder would make it another object for
        locks and the stacking order. A text lets any object go to another paragraph; a workbook a chart from a sheet
        to a slide."""
        return False

    def restack_command(self, object_id: str, place: int) -> RestackObject | None:
        """The command that puts an object at ``place`` of its stack, counted from the front (0 is the front, D1740);
        ``None`` when it lies there already. ``ValueError`` for a place the stack does not have."""
        obj = self.get_object(object_id)
        stack = self.stacks.stack_of(self.key_of(obj.holder))
        if not _is_whole(place) or not 0 <= place < len(stack):
            raise ValueError(f"there is no place {place} among {len(stack)} objects")
        was = stack.index(object_id)
        if place == was:
            return None
        from .object_commands import RestackObject  # (the commands are built on this module)

        return RestackObject(object_id, place, was, len(stack))

    def arrange_command(self, object_ids: Sequence[str], to: str) -> Command | None:
        """The command that brings these objects to the ``"front"`` of their stacks or sends them to the ``"back"``,
        in the order they lie in among themselves (D1745): one :class:`RestackObject` for one object, one ``Batch`` of
        them for several. ``None`` when they lie there already."""
        if to not in ("front", "back"):
            raise ValueError(f"an object goes to the front or back, not {to!r}")
        by_layer: dict[str, list[str]] = {}
        for object_id in dict.fromkeys(object_ids):
            by_layer.setdefault(self.key_of(self.get_object(object_id).holder), []).append(object_id)
        from .object_commands import RestackObject  # (the commands are built on this module)

        steps: list[RestackObject] = []
        for layer, chosen in by_layer.items():
            stack = list(self.stacks.stack_of(layer))
            ordered = sorted(chosen, key=stack.index)
            rest = [object_id for object_id in stack if object_id not in chosen]
            if (ordered + rest if to == "front" else rest + ordered) == stack:
                continue
            end = len(stack) - 1
            # the back-most first to the front (or the front-most first to the back), so they end up as they lay
            for object_id in reversed(ordered) if to == "front" else ordered:
                was, place = stack.index(object_id), 0 if to == "front" else end
                stack.insert(place, stack.pop(was))
                steps.append(RestackObject(object_id, place, was, len(stack)))
        if not steps:
            return None
        if len(steps) == 1:
            return steps[0]
        count = len(dict.fromkeys(object_ids))
        name = f"Brought {count} objects to the front" if to == "front" else f"Sent {count} objects to the back"
        return Batch(tuple(steps), name)

    def reorder_command(self, rows: Sequence[str], fixed: Collection[str] = ()) -> Command | None:
        """The command that puts the objects ``rows`` of one stack in this order, front first, using only the places
        they have among themselves, so that an object not in ``rows`` keeps its place (the Objects here list, D1742).
        An object in ``fixed`` (one a colleague holds) keeps its place, and the others fill the places left in the
        order given. One ``Batch`` named for the history, whose every step moves an object not fixed; ``None`` when
        nothing changes. ``ValueError`` when the rows are not of one stack."""
        rows = list(dict.fromkeys(rows))
        layers = {self.key_of(self.get_object(object_id).holder) for object_id in rows}
        if len(layers) != 1:
            raise ValueError("the rows to put in order are of one stack")
        stack = list(self.stacks.stack_of(layers.pop()))
        places = sorted(stack.index(object_id) for object_id in rows)
        target = list(stack)
        free = [object_id for object_id in rows if object_id not in fixed]
        for place in places:
            if stack[place] not in fixed:
                target[place] = free.pop(0)
        if target == stack:
            return None
        from .object_commands import RestackObject  # (the commands are built on this module)

        movers = [object_id for place, object_id in enumerate(target) if stack[place] != object_id]
        steps: list[RestackObject] = []

        def move(object_id: str, place: int) -> None:
            was = stack.index(object_id)
            if was != place:
                stack.insert(place, stack.pop(was))
                steps.append(RestackObject(object_id, place, was, len(stack)))

        # every object that changes place goes to the back first, so what stays lies in front in its own order; then
        # each goes, front to back, to its place: nothing that stays is ever moved (a held one would be refused)
        for object_id in movers:
            move(object_id, len(stack) - 1)
        for place, object_id in enumerate(target):
            if object_id in movers:
                move(object_id, place)
        return Batch(tuple(steps), f"Changed the order of {len(movers)} objects")

    # -- groups (D1746, D1747) -----------------------------------------------------
    def group_command(self, object_ids: Sequence[str], group_id: str, name: str = "") -> GroupObjects:
        """The command that makes a group of these objects (Format ▸ Group and a drop alike, D1747): two or more of one
        holder. The group's frame is the box around their outlines; it lies where the front-most of them lay, and they
        keep their order inside it."""
        chosen = list(dict.fromkeys(object_ids))
        if len(chosen) < 2:
            raise Refusal("A group is made of two or more objects.")
        if len(chosen) > MAX_SELECTION:
            raise Refusal("a selection holds at most {limit} objects", limit=MAX_SELECTION)
        objects = [self.get_object(object_id) for object_id in chosen]
        holder = objects[0].holder
        if any(o.holder != holder for o in objects):
            raise Refusal("Only objects that lie in the same place can be grouped.")
        if 1 + self.depth_of(objects[0].id) + max(self.nesting_of(o.id) for o in objects) > MAX_GROUP_DEPTH:
            raise Refusal("Groups go eight deep at most.")
        stack = list(self.stack_of(holder))
        objects.sort(key=lambda o: stack.index(o.id))
        corners = [self.corner_of(o) for o in objects]
        box = box_around(
            [outline_box(x, y, o.body.w, o.body.h, o.body.rotation) for o, (x, y) in zip(objects, corners, strict=True)]
        )
        body = ObjectBody(group_id, GROUP, box.w, box.h, "", snap=False, name=name)
        members = tuple(
            (o.id, GroupAnchor(group_id, *into_group(x, y, box)).to_data(), o.body.rotation)
            for o, (x, y) in zip(objects, corners, strict=True)
        )
        from .object_commands import GroupObjects  # (the commands are built on this module)

        return GroupObjects(
            body, self.anchor_like(objects[0], box.x, box.y).to_data(), stack.index(objects[0].id), members
        )

    # -- a member's frame, and a group's (D1746): the group always fits its members --------------------------------
    def frame_in_holder(self, object_id: str) -> Frame:
        """An object's (unturned) frame in its holder's plane."""
        obj = self.objects[object_id]
        return Frame(*self.corner_of(obj), obj.body.w, obj.body.h)

    def _refit(self, changed: dict[str, Frame], turns: Mapping[str, int] | None = None) -> dict[str, Frame]:
        """``changed`` with the groups around the changed objects refitted, outward from the innermost, so that each
        fits its members again; the members of a refitted group move with its corner. Frames are in each object's
        holder's plane."""
        frames = dict(changed)
        turned = dict(turns or {})
        holders = {self.objects[object_id].holder for object_id in changed}
        while holders:
            group_id = holders.pop()
            if not self.is_group(group_id):
                continue
            members = self.stacks.stack_of(group_id)
            mine = {m: frames.get(m) or self.frame_in_holder(m) for m in members}
            box = box_around(
                [outline_box(f.x, f.y, f.w, f.h, turned.get(m, self.objects[m].body.rotation)) for m, f in mine.items()]
            )
            group = self.objects[group_id]
            at = frames.get(group_id) or self.frame_in_holder(group_id)
            if box == Frame(0, 0, at.w, at.h):
                continue
            for m, f in mine.items():
                frames[m] = Frame(f.x - box.x, f.y - box.y, f.w, f.h)
            frames[group_id] = refitted(at, group.body.rotation, box)
            holders.add(group.holder)
        return frames

    def _frames_command(self, object_id: str, frames: dict[str, Frame], *, resize: bool) -> Command:
        """A move or a resize of ``object_id`` that carries the frames it changes besides its own (the ``refit``)."""
        from .object_commands import MoveObject, ResizeObject  # (the commands are built on this module)

        def anchor_of(other: str, frame: Frame) -> dict:
            return self.anchor_like(self.objects[other], frame.x, frame.y).to_data()

        refit = tuple((other, anchor_of(other, f), f.w, f.h) for other, f in frames.items() if other != object_id)
        own = frames[object_id]
        if resize:
            return ResizeObject(object_id, anchor_of(object_id, own), own.w, own.h, refit)
        return MoveObject(object_id, anchor_of(object_id, own), refit=refit)

    def turn_member_command(self, object_id: str, rotation: int) -> RotateObject:
        """The turn of a member of a group to ``rotation`` degrees relative to its group: the groups around it are
        refitted in the same step, so that its turned outline lies in them (D1746)."""
        from .object_commands import RotateObject  # (the commands are built on this module)

        turned = rotation % 360
        frames = self._refit({object_id: self.frame_in_holder(object_id)}, {object_id: turned})
        own = frames.pop(object_id)
        anchor = self.anchor_like(self.objects[object_id], own.x, own.y).to_data()
        refit = tuple(
            (other, self.anchor_like(self.objects[other], f.x, f.y).to_data(), f.w, f.h) for other, f in frames.items()
        )
        return RotateObject(object_id, turned, anchor, refit)

    def member_command(self, object_id: str, x: int, y: int, w: int | None = None, h: int | None = None) -> Command:
        """The move (or with ``w`` and ``h`` the resize) of a member of a group to ``(x, y)`` of its group's plane; the
        groups around it are refitted in the same step (D1746)."""
        obj = self.get_object(object_id)
        if not self.is_group(obj.holder):
            raise ValueError("only a member of a group is placed in its group's plane")
        size = (obj.body.w, obj.body.h) if w is None or h is None else (w, h)
        frames = self._refit({object_id: Frame(x, y, *size)})
        return self._frames_command(object_id, frames, resize=w is not None)

    def members_command(self, places: Mapping[str, tuple[int, int]]) -> Command:
        """The move of several members of groups, each to ``(x, y)`` of its group's plane, as one step: the groups
        around them are refitted once, around all of them (D1746, CODE-153)."""
        if not places or any(not self.is_group(self.get_object(i).holder) for i in places):
            raise ValueError("only members of groups are placed in their groups' planes")
        moved = {i: Frame(x, y, self.objects[i].body.w, self.objects[i].body.h) for i, (x, y) in places.items()}
        return self._frames_command(next(iter(places)), self._refit(moved), resize=False)

    def scale_command(self, group_id: str, x: int, y: int, w: int, h: int) -> Command:
        """The resize of a group to ``w`` by ``h`` at ``(x, y)`` of its holder's plane: the frames and places of its
        members scale with it, not the size of their words or the width of their lines (D1746). A group that holds an
        object keeping its proportions keeps its own (``ValueError`` otherwise, as such an object would)."""
        group = self.get_object(group_id)
        if group.body.kind != GROUP:
            raise ValueError("only a group is scaled with its members")
        sx, sy = w / group.body.w, h / group.body.h
        frames: dict[str, Frame] = {group_id: Frame(x, y, w, h)}
        for member in self.walk(group_id):
            frames[member] = scaled(self.frame_in_holder(member), sx, sy)
        return self._frames_command(group_id, self._refit(frames), resize=True)

    def remove_command(self, object_id: str) -> Command:
        """The command that takes an object away: a group with its members; a member with the refit of its group, and
        when that would leave the group one object, the group goes too (D1746)."""
        from .object_commands import RemoveObject, ResizeObject  # (the commands are built on this module)

        obj = self.get_object(object_id)
        holder = obj.holder
        if not self.is_group(holder):
            return RemoveObject(object_id)
        others = [m for m in self.stacks.stack_of(holder) if m != object_id]
        if len(others) == 1:
            return Batch((self.ungroup_command(holder), RemoveObject(object_id)), "Remove object")
        frames = self._fitted(holder, {m: self.frame_in_holder(m) for m in others})
        refit = self._frames_command(holder, frames, resize=True)
        assert isinstance(refit, ResizeObject)
        return Batch((RemoveObject(object_id), refit), "Remove object")

    def _fitted(
        self, group_id: str, members: Mapping[str, Frame], turns: Mapping[str, int] | None = None
    ) -> dict[str, Frame]:
        """The frames that make ``group_id`` fit exactly ``members`` (frames in its plane, angles from ``turns`` or
        their own), the members moved with its corner, and the groups around it refitted too (D1746)."""
        angle = {m: (turns or {}).get(m, self.objects[m].body.rotation) for m in members}
        box = box_around([outline_box(f.x, f.y, f.w, f.h, angle[m]) for m, f in members.items()])
        frames = {m: Frame(f.x - box.x, f.y - box.y, f.w, f.h) for m, f in members.items()}
        group = self.objects[group_id]
        frames[group_id] = refitted(self.frame_in_holder(group_id), group.body.rotation, box)
        frames.update(self._refit({group_id: frames[group_id]}))  # and the groups around it
        return frames

    # -- membership changed in the objects list (D1750) --------------------------------------------------------
    def _into(self, object_id: str, group_id: str) -> tuple[Frame, int]:
        """Where an object of the group's holder lies in the group's plane, and its angle there: where it lies now."""
        obj, group = self.objects[object_id], self.objects[group_id]
        x, y, rotation = into_turned_group(
            self.frame_in_holder(object_id), obj.body.rotation, self.frame_in_holder(group_id), group.body.rotation
        )
        return Frame(x, y, obj.body.w, obj.body.h), rotation

    def _change_group(
        self, object_id: str, holder_anchor: Any, rotation: int, at: int, frames: Mapping[str, Frame]
    ) -> ChangeGroup:
        """The command that puts an object at ``holder_anchor`` (an anchor of its new holder), turned ``rotation``, at
        place ``at`` of that holder's stack, with ``frames`` for the groups around (and their members)."""
        from .object_commands import ChangeGroup  # (the commands are built on this module)

        refit = tuple(
            (other, self.anchor_like(self.objects[other], f.x, f.y).to_data(), f.w, f.h)
            for other, f in frames.items()
            if other != object_id
        )
        return ChangeGroup(object_id, holder_anchor.to_data(), rotation, at, refit)

    def join_command(self, object_id: str, group_id: str) -> ChangeGroup:
        """An object of a group's holder goes into the group as its last member, where it lies on the page; the group
        grows to fit it (D1750, "Add to Group 1")."""
        obj, group = self.get_object(object_id), self.get_object(group_id)
        if group.body.kind != GROUP or obj.holder != group.holder or object_id == group_id:
            raise Refusal("These objects cannot be dropped on each other.")
        stiff = obj.body.kind if obj.body.kind in _NOT_TURNED else self.stiff_kind(object_id)
        if stiff is not None and any(self.objects[g].body.rotation for g in self._groups_around(group_id)):
            raise Refusal(_TURNED_GROUP_REFUSES[stiff])
        own, rotation = self._into(object_id, group_id)
        members = {m: self.frame_in_holder(m) for m in self.stacks.stack_of(group_id)}
        frames = self._fitted(group_id, {**members, object_id: own}, {object_id: rotation})
        mine = frames.pop(object_id)
        return self._change_group(object_id, GroupAnchor(group_id, mine.x, mine.y), rotation, len(members), frames)

    def take_out_command(self, object_id: str) -> Command:
        """A member leaves its group and lies right behind it in the group's holder, where it lies on the page; the
        group fits the rest, and a group left with one object goes (D1750, "Take out of Group 1")."""
        from .object_commands import RestackObject  # (the commands are built on this module)

        obj = self.get_object(object_id)
        group_id = obj.holder
        if not self.is_group(group_id):
            raise Refusal("Only a member of a group can be taken out of it.")
        group = self.objects[group_id]
        others = [m for m in self.stacks.stack_of(group_id) if m != object_id]
        if len(others) == 1:
            ungroup = self.ungroup_command(group_id)
            stays = next(p for m, _a, _r, p in ungroup.members if m == others[0])
            was = next(p for m, _a, _r, p in ungroup.members if m == object_id)
            size = len(self.stacks.stack_of(self.key_of(group.holder))) + 1
            # right behind the one that stays: its place once this one is taken out of the stack, and put in again
            behind = RestackObject(object_id, stays, was, size) if was < stays else None
            steps = (ungroup,) if behind is None else (ungroup, behind)
            return Batch(steps, "Took an object out of a group, which had one object left and is gone")
        within = self.frame_in_holder(object_id)
        x, y, rotation = out_of_group(within, obj.body.rotation, self.frame_in_holder(group_id), group.body.rotation)
        frames = self._fitted(group_id, {m: self.frame_in_holder(m) for m in others})
        place = list(self.stack_of(group.holder)).index(group_id) + 1
        return self._change_group(object_id, self.anchor_like(group, x, y), rotation, place, frames)

    def drop_command(self, dragged: str, target: str, group_id: str, name: str = "") -> tuple[Command, str | None]:
        """What a row dropped on the middle of another row does (D1750): where exactly one of the two is a group, the
        other joins it as its last member (returned as the group joined); two objects or two groups make a new group
        ``group_id`` (D1747); an object dropped on a member's row makes a group inside that member's group."""
        moving, onto = self.get_object(dragged), self.get_object(target)
        if dragged == target or target in self.walk(dragged) or dragged in self.walk(target):
            raise Refusal("These objects cannot be dropped on each other.")
        if moving.holder == onto.holder:
            groups = [o for o in (moving, onto) if o.body.kind == GROUP]
            if len(groups) == 1:
                joining = onto if groups[0] is moving else moving
                return self.join_command(joining.id, groups[0].id), groups[0].id
            return self.group_command([target, dragged], group_id, name), None
        if not self.is_group(onto.holder) or self.objects[onto.holder].holder != moving.holder:
            raise Refusal("These objects cannot be dropped on each other.")
        return self._group_inside(dragged, target, group_id, name), None

    def _group_inside(self, dragged: str, target: str, group_id: str, name: str) -> Command:
        """``dragged`` joins the group of the member ``target``, and the two make a group ``group_id`` inside it, where
        ``target`` lay: one step."""
        from .object_commands import GroupObjects  # (the commands are built on this module)

        holder = self.objects[target].holder
        join = self.join_command(dragged, holder)
        after = {other: Frame(a["x"], a["y"], w, h) for other, a, w, h in join.refit if other in self.walk(holder)}
        pair = [(target, after.get(target) or self.frame_in_holder(target), self.objects[target].body.rotation)]
        pair.append((dragged, Frame(join.anchor["x"], join.anchor["y"], *self._size(dragged)), join.rotation))
        box = box_around([outline_box(f.x, f.y, f.w, f.h, r) for _m, f, r in pair])
        body = ObjectBody(group_id, GROUP, box.w, box.h, "", snap=False, name=name)
        members = tuple((m, GroupAnchor(group_id, *into_group(f.x, f.y, box)).to_data(), r) for m, f, r in pair)
        at = list(self.stacks.stack_of(holder)).index(target)
        made = GroupObjects(body, GroupAnchor(holder, box.x, box.y).to_data(), at, members)
        return Batch((join, made), "Grouped 2 objects")

    def _size(self, object_id: str) -> tuple[int, int]:
        body = self.objects[object_id].body
        return body.w, body.h

    def change_group(
        self, object_id: str, anchor: dict, rotation: int, at: int, refit: Sequence[tuple[str, dict, int, int]]
    ) -> tuple[dict, int, int, tuple[tuple[str, dict, int, int], ...]]:
        """Put an object, with whatever it holds, into another holder: ``anchor`` there, turned ``rotation``, at place
        ``at`` of that holder's stack, and give the groups around the frames ``refit``. Returns its anchor, angle and
        place as they were and the frames ``refit`` replaced, for the inverse. All or nothing."""
        obj = self.get_object(object_id)
        moved = replace(obj, anchor=self.read_anchor(anchor)).with_body(rotation=rotation)
        was = (obj.anchor.to_data(), obj.body.rotation, self.stacks.take(object_id)[1])
        self._on[obj.holder].remove(object_id)

        def back() -> None:
            self.stacks.take(object_id)
            self._on[moved.holder].remove(object_id)
            self.stacks.put(object_id, self.key_of(obj.holder), was[2])
            self._on[obj.holder].append(object_id)
            self.objects[object_id] = obj

        try:
            self.stacks.put(object_id, self.key_of(moved.holder), at)
        except BaseException:
            self.stacks.put(object_id, self.key_of(obj.holder), was[2])
            self._on[obj.holder].append(object_id)
            raise
        self._on[moved.holder].append(object_id)
        self.objects[object_id] = moved
        try:
            old = self.reframe(refit)
        except BaseException:
            back()
            raise
        try:
            self.check_object(moved)
        except BaseException:
            self.reframe(old)
            back()
            raise
        self.paragraph_order += 1
        return (*was, old)

    def reframe(
        self, frames: Sequence[tuple[str, dict, int, int]], turn: tuple[str, int] | None = None
    ) -> tuple[tuple[str, dict, int, int], ...]:
        """Give these objects new frames all at once (id, anchor, width, height), each in its own holder, and ``turn``
        one of them to an angle, and check them together; returns the frames they had, for the inverse. All or
        nothing."""
        old = tuple(
            (
                object_id,
                self.objects[object_id].anchor.to_data(),
                self.objects[object_id].body.w,
                self.objects[object_id].body.h,
            )
            for object_id, *_ in frames
        )
        new = []
        for object_id, anchor, w, h in frames:
            obj = self.get_object(object_id)
            moved = replace(obj, anchor=self.read_anchor(anchor)).with_body(w=w, h=h)
            if turn is not None and turn[0] == object_id:
                moved = moved.with_body(rotation=turn[1])
            if moved.holder != obj.holder:
                raise ValueError("an object cannot change its holder")
            new.append(moved)
        before = {o.id: self.objects[o.id] for o in new}
        for moved in new:
            self.objects[moved.id] = moved
        try:
            for moved in new:
                self.check_object(moved)
        except BaseException:
            self.objects.update(before)
            raise
        return old

    def ungroup_command(self, group_id: str) -> UngroupObject:
        """The command that lets one group go (Format ▸ Ungroup): its members take its place in its holder, in their
        order, where they lie now on the page, a turned group's turn added to their own."""
        group = self.get_object(group_id)
        if group.body.kind != GROUP:
            raise Refusal("Only a group can be ungrouped.")
        corner = self.corner_of(group)
        frame = Frame(*corner, group.body.w, group.body.h)
        place = list(self.stack_of(group.holder)).index(group_id)
        members = []
        for i, member_id in enumerate(self.stacks.stack_of(group_id)):
            member = self.objects[member_id]
            anchor: Any = member.anchor
            within = Frame(anchor.x, anchor.y, member.body.w, member.body.h)
            x, y, rotation = out_of_group(within, member.body.rotation, frame, group.body.rotation)
            members.append((member_id, self.anchor_like(group, x, y).to_data(), rotation, place + i))
        from .object_commands import UngroupObject  # (the commands are built on this module)

        return UngroupObject(group_id, tuple(members))

    def form_group(
        self, group: VisualObject[A], at: int, members: Sequence[tuple[str, dict, int]]
    ) -> tuple[tuple[str, dict, int, int], ...]:
        """Make ``group`` at place ``at`` of its holder's stack and put ``members`` (id, anchor in the group, angle)
        into it in this order; returns where each member was (id, anchor, angle, place), front first, for the
        inverse."""
        key = self.key_of(group.holder)
        before = []
        for member_id, _anchor, _rotation in members:
            member = self.get_object(member_id)
            if member.holder != group.holder:
                raise ValueError("a group is made of objects of its own holder")
            before.append(
                (member_id, member.anchor.to_data(), member.body.rotation, self.stacks.place_of(member_id)[1])
            )
        for member_id, *_ in members:
            self.stacks.take(member_id)
            self._on[group.holder].remove(member_id)
        try:
            self.insert_object(group, at)
            for member_id, anchor, rotation in members:
                old = self.objects[member_id]
                inside: Any = GroupAnchor.from_data(anchor)  # a member's anchor, which the core reads (D1746)
                moved = replace(old, anchor=inside).with_body(rotation=rotation)
                self.check_object(moved)
                self.stacks.put(member_id, group.id, len(self.stacks.stack_of(group.id)))
                self._on[group.id].append(member_id)
                self.objects[member_id] = moved
        except BaseException:
            self._put_back(group.id, key, group.holder, before)
            raise
        return tuple(sorted(before, key=lambda b: b[3]))

    def dissolve_group(
        self, group_id: str, members: Sequence[tuple[str, dict, int, int]]
    ) -> tuple[VisualObject[A], int, tuple[tuple[str, dict, int], ...]]:
        """Let a group go and put its members (id, anchor in the holder, angle, place) back in the group's holder;
        returns the group, its place and its members as they were in it (id, anchor, angle), front first."""
        group = self.get_object(group_id)
        inside = tuple(
            (m, self.objects[m].anchor.to_data(), self.objects[m].body.rotation) for m in self.stacks.stack_of(group_id)
        )
        if {m[0] for m in members} != {m[0] for m in inside}:
            raise ValueError("an ungroup gives back exactly the group's members")
        for member_id, anchor, rotation, _place in members:  # checked before anything changes: all or nothing
            self.check_object(
                replace(self.objects[member_id], anchor=self.read_anchor(anchor)).with_body(rotation=rotation)
            )
        key = self.key_of(group.holder)
        place = self.stacks.place_of(group_id)[1]
        for member_id, *_ in inside:
            self.stacks.take(member_id)
            self._on[group_id].remove(member_id)
        self.stacks.take(group_id)
        self._on[group.holder].remove(group_id)
        del self.objects[group_id], self._on[group_id]
        self.stacks.close(group_id)
        self._put_back(None, key, group.holder, members)
        self.paragraph_order += 1
        return group, place, inside

    def _put_back(
        self, group_id: str | None, key: str, holder: str, members: Sequence[tuple[str, dict, int, int]]
    ) -> None:
        """Put members into ``holder``'s stack ``key`` at their places, with their anchors and angles (checked by the
        caller); first undo a half-made group ``group_id``."""
        if group_id is not None:
            for member_id in list(self._on.get(group_id, ())):
                self.stacks.take(member_id)
                self._on[group_id].remove(member_id)
            if group_id in self.objects:
                self.stacks.take(group_id)
                self._on[holder].remove(group_id)
                del self.objects[group_id], self._on[group_id]
                self.stacks.close(group_id)
        moved = [
            (replace(self.objects[member_id], anchor=self.read_anchor(anchor)).with_body(rotation=rotation), place)
            for member_id, anchor, rotation, place in sorted(members, key=lambda m: m[3])
        ]
        for obj, place in moved:
            self.stacks.put(obj.id, key, place)
            self._on[holder].append(obj.id)
            self.objects[obj.id] = obj

    def restack_object(self, object_id: str, place: int, under: str = "") -> tuple[int, str]:
        """Put an object at ``place`` of its stack (0 is the front), or right behind ``under`` while that lies in the
        same stack: an undo puts an object back behind the one it lay behind, whatever colleagues added or removed
        meanwhile (CODE-152); with ``under`` gone, at ``place`` as far as the stack reaches. Returns the place it had and
        what lay right in front of it there (``""`` for the front), which the inverse gives back. What is read follows
        the stack (D1740), so the reading order changes with it."""
        key = self.key_of(self.get_object(object_id).holder)
        stack = self.stacks.stack_of(key)
        was = stack.index(object_id)
        others = [other for other in stack if other != object_id]
        if under in others:
            place = others.index(under) + 1
        elif under:
            place = min(place, len(others))
        self.stacks.move(object_id, key, place)
        self.paragraph_order += 1
        return was, stack[was - 1] if was else ""

    def rehang_object(self, obj: VisualObject[A], at: int | None = None) -> int:
        """Put a changed (checked) version of an object that exists into another holder (D1351). In the same layer it
        keeps its place in the stack (a text, D1754); into another layer it goes to place ``at`` of that stack (the
        front when ``None``). Returns the place it had, which the inverse of the move gives back. ``ValueError`` where
        the app keeps its objects in their holder."""
        old = self.get_object(obj.id)
        if obj.holder == old.holder:
            self.replace_object(obj)
            return self.stacks.place_of(obj.id)[1]
        if not self.may_change_holder(old, obj.anchor):
            raise ValueError("an object cannot change its holder")
        self.check_object(obj)
        here = self._on[obj.holder]
        if len(here) >= self.max_objects_per_holder:
            raise Refusal(
                "a holder has at most {limit} objects",
                limit=self.max_objects_per_holder,
            )
        layer = self.key_of(obj.holder)
        if layer == self.key_of(old.holder):
            place = self.stacks.place_of(obj.id)[1]
        else:
            room = len(self.stacks.stack_of(layer))
            _was, place = self.stacks.move(obj.id, layer, 0 if at is None else max(0, min(at, room)))
        self._on[old.holder].remove(obj.id)
        here.append(obj.id)
        self.objects[obj.id] = obj
        self.paragraph_order += 1
        return place

    def place_regions(self, anchor: A) -> tuple[Any, ...]:  # noqa: ARG002 - an app with places others hold uses it
        """The regions a move to ``anchor`` in another holder also takes: what a colleague may hold there (in a text,
        the words where it is dropped, D1351). None by default."""
        return ()

    def objects_changed(
        self,
        holder: str,
        *,
        changed: tuple[VisualObject[A], ...] = (),
        removed: tuple[str, ...] = (),
    ) -> ObjectsChanged:
        """The event that tells views what happened on ``holder``, with the order of its object stack as it is now."""
        layer = self.key_of(holder)
        return ObjectsChanged(holder, changed, removed, self.stacks.stack_of(layer), layer)

    # -- serialization helpers ---------------------------------------------------
    def objects_to_data(self) -> list[dict]:
        """Every object, layer by layer, each layer's front first: what ``serialize`` stores, and the order
        ``restore_objects`` rebuilds the stacks from."""
        layers = dict.fromkeys(self.layer_of(holder) for holder in self.holders())
        return [
            self.objects[inner].to_data()
            for layer in layers
            for object_id in self.stacks.stack_of(layer)
            for inner in (object_id, *self.walk(object_id))
        ]

    def assets_to_data(self) -> dict[str, list[dict]]:
        """Every asset, kind by kind (``images``, ``shapes``, ...): what ``serialize`` stores beside the objects."""
        return {f"{store.kind.name}s": store.to_data() for store in self.assets.values()}

    def restore_objects(self, objects: Iterable[dict], assets: Mapping[str, Iterable[dict]] | None = None) -> None:
        """Put back what ``objects_to_data`` and ``assets_to_data`` stored (the holders must already exist); a kind
        of asset the stored form does not have is empty."""
        assets = assets or {}
        for kind in ASSET_KINDS:  # in reading order: a container's picture is an image
            self.assets[kind.name].restore(assets.get(f"{kind.name}s", ()))
        for data in objects:
            obj = VisualObject.from_data(data, self.read_anchor)
            self.objects[obj.id] = obj
            layer = self.key_of(obj.holder)
            self.stacks.open(layer)
            self.stacks.put(obj.id, layer, len(self.stacks.stack_of(layer)))
            self._on.setdefault(obj.holder, []).append(obj.id)
            if obj.body.kind == GROUP:
                self._on.setdefault(obj.id, [])
                self.stacks.open(obj.id)
        self.paragraph_order += 1


# --------------------------------------------------------------------------- redaction
# FILLER, what a redacted character becomes (D720: one block per character, so that every later place in the text
# holds), is defined with the tables, which are blanked the same way, and read from here as it always was.


def blank_body(body: ObjectBody, *, keep_length: bool = False) -> ObjectBody:
    """An object's body with everything a person wrote gone (D720): its words, its description and the words of its
    import record. A paragraph that exists keeps existing, or the body would no longer be a valid object of its kind;
    with ``keep_length`` its words become as many :data:`FILLER` characters (what blanking an import needs, since
    later steps may edit them by place), otherwise it is emptied (what a redacted step that made the object needs)."""
    paragraph = body.paragraph
    if paragraph is not None:
        # a reference stays a reference (an id, not words) when the length is kept; emptied words take theirs along
        filler = "".join(c if c == FIELD_CHAR else FILLER for c in paragraph.text)
        paragraph = (
            paragraph.with_text(filler, paragraph.runs)
            if keep_length
            else replace(paragraph.with_text("", ()), fields=())
        )
    imported = None if body.imported is None else body.imported.blanked()
    return replace(body, paragraph=paragraph, description="", imported=imported)
