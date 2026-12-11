"""DocumentModel: the small interface each app implements (E1.1).

The kernel never looks inside a document. It asks the model to

* ``apply`` a command and hand back the inverse,
* ``describe_regions`` a command will touch,
* ``serialize`` / ``restore`` its state (a snapshot is only a cache, D15) and say which ``state_schema`` that is,
* ``settle`` once after each command (recalculation lives here, not in the kernel),
* list what it ``requirements`` the server must provide (fonts, UserFunctions; E1.9).

Nothing in this module or its siblings does I/O.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Self

from .font_pins import FontPins
from .revision import Revision

if TYPE_CHECKING:
    from .commands import Command, CommandRegistry
    from .context import Context
    from .footprint import Extent, Spot
    from .manifest import Requirements
    from .region import Region


class DocumentModel(ABC):
    """What an app (computes, composes, creates) implements so that the kernel can run its documents.

    A model holds the state, applies commands to it (through ``Command.apply``), serializes it for snapshots, and
    describes the regions a command touches. It never does I/O and never decides who may do what."""

    app: ClassVar[str]  # "computes", "composes", "creates", or a test app
    state_schema: ClassVar[int] = 1
    registry: ClassVar[CommandRegistry]  # the commands this app (and its extensions) understand

    # -- lifecycle ---------------------------------------------------------------
    @classmethod
    @abstractmethod
    def empty(cls) -> Self:
        """A new, empty document: the state before the first command."""

    @classmethod
    def setup_commands(
        cls, language: str | None, *, translate: Callable[[str], str] | None = None
    ) -> tuple[Command, ...]:
        """What a new document starts with beyond :meth:`empty`, as commands: a workbook its first sheet, a text its
        language. ``language`` is the language of its maker's interface (D915), or ``None`` when that is not a language
        tag; ``translate`` says a word of the interface in that language (a workbook's first sheet is "Blatt1" for a
        German person, UX-87), and without it the word is said in English. The packages carry no catalog: the server,
        which has one, passes it in. The server runs
        the commands once, when it creates the document, as one :class:`~claudia_core.Setup` entry: in the history,
        but nobody's undo step (UX-33). None by default."""
        return ()

    @abstractmethod
    def serialize(self) -> dict:
        """Plain JSON-able state. Equal states must serialize equally (tests compare them)."""

    @classmethod
    @abstractmethod
    def restore(cls, state: dict) -> Self:
        """Build a model from ``serialize()``'s output (a snapshot)."""

    def load_state(self, state: dict) -> None:
        """Become, in place, what :meth:`restore` builds from ``state`` (``core.Import``, D438). The default takes over
        the attributes of a restored model; a model whose parts point back at the model itself (a calculator, say)
        overrides this and points them at ``self`` again."""
        fresh = type(self).restore(state)
        vars(self).clear()
        vars(self).update(vars(fresh))

    def blank(self, parts: frozenset[str] | None) -> None:
        """Turn content into neutral filler in place, keeping every id, place and length (redacting an import, D723).

        ``parts`` names what to blank, by ids the app knows (a paragraph, a sheet or a cell range, a slide, an
        object); ``None`` blanks everything a person wrote, typed, picked or imported. Structure stays: what later
        steps refer to must still be there. The default refuses, so that an app that has not thought about its
        content never pretends to have removed it."""
        from .errors import RedactionError

        raise RedactionError(f"{self.app} documents cannot have imported content redacted yet")

    # -- the three verbs ---------------------------------------------------------
    def apply(self, command: Command, ctx: Context) -> Command:
        """Apply ``command`` and return its inverse. Models may wrap this; the default delegates."""
        return command.apply(ctx)

    def describe_regions(self, command: Command) -> tuple[Region, ...]:
        """The regions ``command`` would touch, for locks and undo refusal."""
        return command.regions(self)

    def within(self, spot: Spot) -> tuple[Spot, ...]:
        """What the whole thing ``spot`` names lies in, as the document is now (:mod:`claudia_core.footprint`): nothing,
        one thing or several. A paragraph lies in the thing of the same id (an object's words, D181); apps add their
        own (an object on its slide, cells in their sheet)."""
        from .footprint import Spot

        return (Spot("thing", spot.id),) if spot.space == "paragraph" else ()

    def extents_meet(self, space: str, mine: Extent, theirs: Extent) -> bool:
        """Does a colleague's extent meet mine, in ``space`` (:mod:`claudia_core.footprint`)? The kernel's spaces
        (spans of characters, a style's properties); apps add their own (cells)."""
        from .footprint import extents_meet

        return extents_meet(space, mine, theirs)

    def settle(self, ctx: Context) -> None:
        """Called once after every command (also after a rolled-back one, ``ctx.failed``): recalculate here."""

    # -- regions on the wire -----------------------------------------------------
    def region_from_data(self, data: dict) -> Region:
        """Read a region sent by a client (its ``to_data`` form)."""
        raise NotImplementedError(f"{self.app} cannot read regions from data")

    # -- requirements ------------------------------------------------------------
    def requirements(self) -> Requirements:
        """The functions and fonts this document needs from the server it is opened on."""
        from .manifest import Requirements

        return Requirements()

    def mark_stale(self, functions: Iterable[str]) -> None:
        """The digest of these functions changed: results computed by them are out of date."""

    # -- the font files it was written with (D1042) -------------------------------
    @property
    def font_pins(self) -> FontPins:
        """The files each font the styles ask for was written with, none until a step pins one (D1043). Every model
        has them; an app that has styles writes them in its state with :meth:`FontPins.state` and reads them back in
        ``restore`` with :meth:`FontPins.from_state` (each model's state is its own, so the base cannot)."""
        return vars(self).setdefault("_font_pins", FontPins())

    @font_pins.setter
    def font_pins(self, pins: FontPins) -> None:
        vars(self)["_font_pins"] = pins


@dataclass(frozen=True)
class Snapshot:
    """A cache of the state at one revision. Deleting it never loses anything (E1.2)."""

    rev: Revision
    app: str
    state_schema: int
    state: dict

    def to_data(self) -> dict:
        """The plain-data form of the snapshot."""
        return {"rev": str(self.rev), "app": self.app, "state_schema": self.state_schema, "state": self.state}

    @classmethod
    def from_data(cls, data: dict) -> Snapshot:
        """Inverse of ``to_data``."""
        return cls(Revision.parse(data["rev"]), data["app"], data["state_schema"], data["state"])
