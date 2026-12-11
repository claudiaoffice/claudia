"""Footprints: what a command writes and what must still be there for it (D2261, which refines D46; AR-37).

An undo is refused when it would overwrite a colleague's work. Instead of each command listing the kinds of command that
can disturb it, every command declares its :class:`~claudia_core.Footprint` and one rule here decides:

* a **spot** names a part of a document: a *space* (``thing``, ``paragraph``, ``style``, ``cells``, …), an *id* in it,
  optionally a *trait* (an object's ``frame``, a paragraph's ``words``, a style's property) and an *extent* inside it
  (the characters 3 to 7, a block of cells). A spot without a trait is the whole of the thing.
* spots **nest**. Within one thing, an extent lies in its trait and a trait in the whole. Between things the document
  answers, as it is at the undo (:meth:`~claudia_core.DocumentModel.within`): an object lies on its slide, a
  paragraph of an object's words is in the object, cells are in their sheet, the words of a table's entry in its row
  and in its column. Everything lies in the whole :data:`~claudia_core.DOCUMENT`, which only a step that replaces the
  document writes (an import).
* an undo is refused when a colleague's later step **wrote** a spot the undo writes, or the same at an outer or inner
  level (:attr:`~claudia_core.Overlap.WROTE`); when the undo **removes** something the colleague's step needs
  (:attr:`~claudia_core.Overlap.REMOVES_NEEDED`); or when the undo needs something the colleague's step removed
  (:attr:`~claudia_core.Overlap.NEEDS_REMOVED`). A step that only *read* what the undo changes does not refuse it.

To remove is to write the whole of a thing (a spot without trait and extent) or its :data:`~claudia_core.IDENTITY`. A
command that changes only a part of a thing writes that part, so that changing a style's colour does not count as
removing the style.

Extents are compared per space, as the document says (:meth:`~claudia_core.DocumentModel.extents_meet`); without a
rule two extents of one trait always meet.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Iterator
from dataclasses import dataclass, field, replace
from enum import Enum

__all__ = [
    "DOCUMENT",
    "Extent",
    "IDENTITY",
    "NOBODYS_WORK",
    "Footprint",
    "Spot",
    "Overlap",
    "Prepared",
    "Within",
    "overlap",
    "prepare",
    "Meets",
    "extents_meet",
    "same_extent",
    "span_meets",
    "words_of",
]

#: The extent of a spot: a tuple whose meaning its space gives (a span of characters, a block of cells, a property).
Extent = tuple[Hashable, ...]


@dataclass(frozen=True)
class Spot:
    """A part of a document: a thing (``space`` and ``id``), optionally one ``trait`` of it, optionally an ``extent``
    inside that trait. Without a trait the spot is the whole of the thing."""

    space: str
    id: str
    trait: str = ""
    extent: Extent | None = None

    @property
    def whole(self) -> bool:
        """Is this all of the thing? Writing it removes, replaces or makes the thing."""
        return not self.trait and self.extent is None

    def outward(self) -> Iterator[Spot]:
        """This spot, then what it lies in within its own thing: the trait without the extent, then the whole thing."""
        yield self
        if self.extent is not None:
            yield replace(self, extent=None)
        if self.trait:
            yield Spot(self.space, self.id)


@dataclass(frozen=True)
class Footprint:
    """What a command writes, and what it needs to still be there. Both are sets of :class:`~claudia_core.Spot`."""

    writes: frozenset[Spot] = field(default_factory=frozenset)
    needs: frozenset[Spot] = field(default_factory=frozenset)

    @classmethod
    def of(cls, writes: Iterable[Spot] = (), needs: Iterable[Spot] = ()) -> Footprint:
        """A footprint from any iterables of spots."""
        return cls(frozenset(writes), frozenset(needs))

    def __or__(self, other: Footprint) -> Footprint:
        return Footprint(self.writes | other.writes, self.needs | other.needs)


#: The whole document: everything lies in it. A step that replaces the document (an import) writes it.
DOCUMENT = Spot("document", "")

#: The trait a step writes when it takes a thing away although what it held lives on: a paragraph joined into the one
#: before. A colleague's step that needs the thing then refuses the undo, as for a thing taken away whole.
IDENTITY = "identity"


def words_of(paragraph: str, start: int | None = None, end: int | None = None) -> Spot:
    """The spot of a paragraph's words: all of them, the stretch ``start <= i < end``, or the place ``start`` where
    words go in (``end`` left out)."""
    if start is None:
        return Spot("paragraph", paragraph, "words")
    return Spot("paragraph", paragraph, "words", (start, start if end is None else end))


#: The footprint of a step that is nobody's work: a value worked out again, a pin, a checkpoint. It never refuses.
NOBODYS_WORK = Footprint()


class Overlap(Enum):
    """How an undo and a colleague's later step meet (also how a merge sorts a change, E1.21)."""

    NONE = "none"
    WROTE = "wrote"  # both wrote the same part, or one wrote the whole of what holds the other's part
    REMOVES_NEEDED = "removes-needed"  # the undo removes what the colleague's step needs
    NEEDS_REMOVED = "needs-removed"  # the undo needs what the colleague's step removed


#: What the whole thing a spot names lies in, as the document answers it now: none, one or several things.
Within = Callable[[Spot], tuple[Spot, ...]]

#: Whether a colleague's extent meets mine, for spots of a space (``space``, mine, theirs). The document says it for
#: its spaces (:meth:`~claudia_core.DocumentModel.extents_meet`); :func:`extents_meet` knows the kernel's.
Meets = Callable[[str, Extent, Extent], bool]


def span_meets(mine: Extent, theirs: Extent) -> bool:
    """Does a colleague's span of characters ``(start, end)`` meet mine? Two stretches meet when they share a
    character, and their place (``start == end``, where words were typed) meets a stretch of mine it lies strictly
    inside. My place never meets: whatever a colleague did around it, it moves along
    (:meth:`~claudia_core.Command.through`).

    This is the rule typing and deleting always had: typing at the very start or end of a
    passage leaves it whole, and words put back where a colleague cut a stretch around them go to where it was."""
    m0, m1, t0, t1 = (int(n) for n in (*mine, *theirs))  # type: ignore[call-overload]  # an extent is any tuple; a span holds whole numbers
    if m0 == m1:
        return False
    if t0 == t1:
        return m0 < t0 < m1
    return max(m0, t0) < min(m1, t1)


def same_extent(a: Extent, b: Extent) -> bool:
    """Extents that name things rather than places (a style's property) meet when they are the same."""
    return a == b


def extents_meet(space: str, mine: Extent, theirs: Extent) -> bool:
    """The kernel's spaces: spans of characters in a paragraph, properties of a style. In any other space two extents
    of one trait always meet, which errs on the side of refusing."""
    if space == "paragraph":
        return span_meets(mine, theirs)
    if space == "style":
        return same_extent(mine, theirs)
    return True


def _reaches(outer: Spot, inner: Spot, mine_outer: bool, meets: Meets) -> bool:
    """Does ``outer`` take in ``inner``? The same thing, ``outer`` all of it or the same trait, and ``outer`` all of
    that trait or an extent that meets ``inner``'s; ``mine_outer`` says which of the two is the undo's."""
    if (outer.space, outer.id) != (inner.space, inner.id) or (outer.trait and outer.trait != inner.trait):
        return False
    if outer.extent is None:
        return True
    if inner.extent is None:
        return False
    if mine_outer:
        return meets(outer.space, outer.extent, inner.extent)
    return meets(outer.space, inner.extent, outer.extent)


def _chain(spot: Spot, within: Within) -> Iterator[Spot]:
    """``spot`` and everything it lies in, inside its own thing and then outward, as the document has it now."""
    seen: set[Spot] = set()
    waiting = [spot]
    while waiting:
        current = waiting.pop()
        if current in seen:
            continue
        seen.add(current)
        yield from current.outward()
        waiting.extend(within(Spot(current.space, current.id)))
    yield DOCUMENT


def _by_thing(spots: Iterable[Spot], within: Within) -> dict[tuple[str, str], list[Spot]]:
    """Everything the ``spots`` lie in, sorted by thing: the rule only ever compares spots of one thing."""
    found: dict[tuple[str, str], dict[Spot, None]] = {}
    for spot in spots:
        for k in _chain(spot, within):
            found.setdefault((k.space, k.id), {})[k] = None
    return {thing: list(ks) for thing, ks in found.items()}


def _takes_away(write: Spot, spot: Spot, mine_write: bool, meets: Meets) -> bool:
    """Does ``write`` take the thing of ``spot`` away: all of it, or the thing itself (:data:`IDENTITY`)?"""
    if write.trait == IDENTITY and write.extent is None:
        return (write.space, write.id) == (spot.space, spot.id)
    return write.whole and _reaches(write, spot, mine_write, meets)


def _meet(outer: Iterable[Spot], inner: dict[tuple[str, str], list[Spot]], mine_outer: bool, meets: Meets) -> bool:
    """Does one of ``outer`` take in one of the spots (and what holds them) ``inner`` lists?"""
    return any(_reaches(o, k, mine_outer, meets) for o in outer for k in inner.get((o.space, o.id), ()))


def _removes(writes: Iterable[Spot], needed: dict[tuple[str, str], list[Spot]], mine_write: bool, meets: Meets) -> bool:
    """Does one of ``writes`` take away a needed spot or what holds it?"""
    return any(
        _takes_away(w, k, mine_write, meets)
        for w in writes
        if w.whole or w.trait == IDENTITY
        for k in needed.get((w.space, w.id), ())
    )


@dataclass(frozen=True)
class Prepared:
    """A footprint with everything its spots lie in looked up once, sorted by thing (:func:`prepare`): an undo is
    compared with many later steps, and its own side does not change between them."""

    footprint: Footprint
    written: dict[tuple[str, str], list[Spot]]
    needed: dict[tuple[str, str], list[Spot]]


def prepare(footprint: Footprint, within: Within) -> Prepared:
    """``footprint`` ready to be compared, with what holds what as the document has it now."""
    return Prepared(footprint, _by_thing(footprint.writes, within), _by_thing(footprint.needs, within))


def overlap(
    mine: Footprint | Prepared, theirs: Footprint | Prepared, within: Within, meets: Meets = extents_meet
) -> Overlap:
    """How the undo with footprint ``mine`` meets a colleague's later step with footprint ``theirs``: what holds what
    as ``within`` says, extents compared as ``meets`` says (the kernel's spaces by default)."""
    m = mine if isinstance(mine, Prepared) else prepare(mine, within)
    t = theirs if isinstance(theirs, Prepared) else prepare(theirs, within)
    if _meet(t.footprint.writes, m.written, False, meets) or _meet(m.footprint.writes, t.written, True, meets):
        return Overlap.WROTE
    if _removes(m.footprint.writes, t.needed, True, meets):
        return Overlap.REMOVES_NEEDED
    if _removes(t.footprint.writes, m.needed, False, meets):
        return Overlap.NEEDS_REMOVED
    return Overlap.NONE
