"""The parts of the shared object layer (E10.16, D177, D1753): what an object is (its body and its anchor), the
selection of some objects, and the events that say they changed. Plain data, which the commands
(:mod:`claudia_core.object_commands`) and the model (:mod:`claudia_core.objects`) are both built on; this module knows
neither of them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, ClassVar, NamedTuple, Protocol, Self, runtime_checkable

from .assets import ImageImport
from .errors import Refusal
from .fields import FIELD_CHAR
from .object_groups import GROUP
from .paragraphs import Paragraph
from .tables import FILLER

if TYPE_CHECKING:
    from .commands import Command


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
#: Where Arrange puts objects: in front of the others or behind them (D1741).
ARRANGE_TO = ("front", "back")
ASPECT_TOLERANCE = 1  # units a width may differ from height * aspect (whole units cannot match exactly)
MAX_LISTED_TEXT = 40  # characters of an object's text that a history sentence quotes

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


def paragraph_for(object_id: str, style: str, text: str = "", author: str | None = None) -> Paragraph:
    """The paragraph a new text box or shape starts with: the object's own id (it is the only paragraph in there,
    so nothing else can collide with it) and ``style``, the style of the object's words — a paragraph style, not
    the object's own box or outline style (D304, D310)."""
    return Paragraph(object_id, style, text).written_by(author)


def object_styles(body: ObjectBody) -> tuple[str, ...]:
    """The styles an object uses, one per slot: its own, then its words' if it has any (D304)."""
    return (body.style,) if body.paragraph is None else (body.style, body.paragraph.style)


def quoted(text: str) -> str:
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
        removed = getattr(command, "id", None) if command.kind == "core.RemoveObject" else None
        if removed in self.ids:
            rest = self.ids - {removed}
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


class FrameChange(NamedTuple):
    """A frame a command gives an object besides the one it is about (a group refitted around its members, D1746):
    the object's id, its anchor's plain data, its width and its height."""

    id: str
    anchor: dict
    w: int
    h: int


class MemberPlace(NamedTuple):
    """Where a member of a group lies in the group's holder: when it comes out (Ungroup) or as it was before it went
    in (D1747). Its id, its anchor's plain data, its angle and its place in the holder's stack, front first."""

    id: str
    anchor: dict
    rotation: int
    place: int


@runtime_checkable
class HoldsObjects(Protocol):
    """A model that holds objects, as a command asks at run time (:class:`~claudia_core.ObjectModel`, which every
    app's model is): the selection a command about an object touches (D1749)."""

    def selection_of(self, object_id: str) -> tuple[ObjectSet, ...]: ...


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
