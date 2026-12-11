"""Which font files a document was written with (E3.13 slice g, D1042, D1043).

A document asks for fonts by name, through its styles (:meth:`~claudia_core.StyleBook.font_families`). A **pin**
records, for one family, the very files it was written with: their SHA-256, style, weight and slant. With the pin the
server can say whether a document is shown *as written* (the same files are here), in *another version* of the family
(the family is here, other files), in a *stand-in* or with the font *missing*. A pin is ``kept`` when the document
itself holds the files (a *kept font*); the bytes are not in the history but in the document file, beside it
(``content/fonts/<sha256>``), so a download can leave out the fonts nobody asks for any more.

Nobody pins by hand. The step that first asks for a family pins it, inside that same step (one history line): the
document asks its ``font_pinner`` (set by the server, which knows the files) after every step a person makes, and
:class:`WithFontPins` carries the step and the pins together. Replaying the history gives the same pins, whatever the
server has by then.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, ClassVar, Protocol

from .commands import Batch, Command, CommandRegistry, core_commands
from .footprint import NOBODYS_WORK, Footprint, Spot

if TYPE_CHECKING:
    from .context import Context
    from .model import DocumentModel

#: The largest font file a document keeps (the owner's limit of 2026-11-30): a family with many styles stays well below
#: the document's limit, and a CJK font of 20 MB is the server's to hold, not every copy of a document's.
MAX_KEPT_FONT_BYTES = 8 * 1024 * 1024
#: The most a document keeps of fonts, all files together.
MAX_KEPT_FONTS_BYTES = 24 * 1024 * 1024


class FontPinner(Protocol):
    """What the server gives a document for the families it asks for, a pin for each family it has files for."""

    def pins_for(self, families: tuple[str, ...]) -> tuple[FontPin, ...]:
        """The pins of ``families``: the document's own files where it keeps them, else the server's."""

    def kept_pins_for(self, families: tuple[str, ...]) -> tuple[FontPin, ...]:
        """The same, the document keeping the server's files too (``FontPins.keep_server``, D1053)."""


@dataclass(frozen=True)
class PinnedFile:
    """One file of a pinned family: its hash and the style it is (``Bold Italic``, weight 700, slanted)."""

    sha256: str
    style: str
    weight: int
    italic: bool

    def to_data(self) -> dict:
        """The plain-data form."""
        return {"sha256": self.sha256, "style": self.style, "weight": self.weight, "italic": self.italic}

    @classmethod
    def from_data(cls, data: dict) -> PinnedFile:
        """Inverse of :meth:`to_data`."""
        return cls(str(data["sha256"]), str(data["style"]), int(data["weight"]), bool(data["italic"]))


@dataclass(frozen=True)
class FontPin:
    """The files a document was written with for one family; ``kept`` when the document holds them itself.
    ``problem`` says why the document does not hold them although the file it was imported from carried them (D1049),
    or a person asked it to keep the server's (D1053): ``unreadable``, ``forbids-embedding``, ``preview-and-print``,
    ``too-large`` or ``document-full``; empty otherwise."""

    family: str
    files: tuple[PinnedFile, ...]
    kept: bool = False
    problem: str = ""

    @property
    def hashes(self) -> frozenset[str]:
        """The hashes of the pinned files."""
        return frozenset(f.sha256 for f in self.files)

    def to_data(self) -> dict:
        """The plain-data form."""
        data = {"family": self.family, "files": [f.to_data() for f in self.files], "kept": self.kept}
        return data | ({"problem": self.problem} if self.problem else {})

    @classmethod
    def from_data(cls, data: dict) -> FontPin:
        """Inverse of :meth:`to_data`."""
        return cls(
            str(data["family"]),
            tuple(PinnedFile.from_data(f) for f in data["files"]),
            bool(data.get("kept", False)),
            str(data.get("problem", "")),
        )


class FontPins:
    """The pins of a document, one per family; a family is found whatever its letters' case. ``keep_server`` says
    that the document keeps the server's files of the families it asks for too ("Also keep the fonts this server has",
    D1053): set and cleared by :class:`KeepServerFonts` only."""

    def __init__(self, pins: Iterable[FontPin] = (), *, keep_server: bool = False):
        self._pins: dict[str, FontPin] = {}
        self.keep_server = keep_server
        for pin in pins:
            self.set(pin)

    def __iter__(self) -> Iterator[FontPin]:
        return iter(sorted(self._pins.values(), key=lambda pin: pin.family.casefold()))

    def __len__(self) -> int:
        return len(self._pins)

    def __contains__(self, family: object) -> bool:
        return isinstance(family, str) and family.casefold() in self._pins

    def get(self, family: str) -> FontPin | None:
        """The pin of a family, if it has one."""
        return self._pins.get(family.casefold())

    def set(self, pin: FontPin) -> None:
        """Pin a family, replacing its pin if it had one."""
        self._pins[pin.family.casefold()] = pin

    def remove(self, family: str) -> None:
        """Take a family's pin away (nothing happens if it had none)."""
        self._pins.pop(family.casefold(), None)

    def to_data(self) -> list[dict]:
        """The plain-data form, by family."""
        return [pin.to_data() for pin in self]

    def state(self) -> dict:
        """What a model's ``serialize`` adds for its pins: nothing for a document without any, so a document that has
        none writes what it wrote before pins existed; ``keep_server_fonts`` only while it is on."""
        pins = {"font_pins": self.to_data()} if self._pins else {}
        return pins | ({"keep_server_fonts": True} if self.keep_server else {})

    @classmethod
    def from_data(cls, items: Iterable[dict]) -> FontPins:
        """Inverse of :meth:`to_data`."""
        return cls(FontPin.from_data(item) for item in items)

    @classmethod
    def from_state(cls, state: Mapping[str, Any]) -> FontPins:
        """Inverse of :meth:`state`: the pins in a model's state (none before D1042)."""
        pins = cls.from_data(state.get("font_pins", ()))
        pins.keep_server = bool(state.get("keep_server_fonts", False))
        return pins


@dataclass(frozen=True)
class FontPinsChanged:
    """The document's pins changed: all of them (there are few)."""

    pins: tuple[dict, ...]

    def to_data(self) -> dict:
        """The plain-data form of the event, as sent to clients."""
        return {"type": "font_pins", "pins": list(self.pins)}


@core_commands.register
@dataclass(frozen=True)
class PinFonts(Command):
    """Pin families to files (``pins``) and take the pins of others away (``unpin``). The server makes it, inside the
    step that asks for a family (:class:`WithFontPins`) and in the font commands of the Fonts… dialog."""

    kind: ClassVar[str] = "core.PinFonts"
    sender: ClassVar = "server"
    pins: tuple[FontPin, ...]
    unpin: tuple[str, ...] = ()

    @property
    def label(self) -> str:
        return "Pin fonts"

    @property
    def summary(self) -> str:
        return "pinned " + ", ".join(pin.family for pin in self.pins) if self.pins else "took back font pins"

    def apply(self, ctx: Context) -> Command:
        book = ctx.model.font_pins
        touched = [pin.family for pin in self.pins] + list(self.unpin)
        before = {family.casefold(): book.get(family) for family in touched}
        for family in self.unpin:
            book.remove(family)
        for pin in self.pins:
            book.set(pin)
        ctx.emit(FontPinsChanged(tuple(book.to_data())))
        restore = tuple(pin for pin in before.values() if pin is not None)
        drop = tuple(family for family in touched if before[family.casefold()] is None)
        return PinFonts(restore, drop)

    def to_data(self) -> dict:
        return {"pins": [pin.to_data() for pin in self.pins], "unpin": list(self.unpin)}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> PinFonts:
        return cls(tuple(FontPin.from_data(item) for item in data["pins"]), tuple(data.get("unpin", ())))

    def footprint(self) -> Footprint:
        """Nobody's work: what the server pins for the step that first asked for a font (D1043)."""
        return NOBODYS_WORK


@core_commands.register
@dataclass(frozen=True)
class KeepFont(Command):
    """Add font… ▸ Only to this document (D1056): pin a family to the files the document now keeps, as a step of its
    own. Undone, the family stays pinned to those files, not kept (or gets back the pin it had): the document was
    written with them and no longer keeps them, so the font is missing again, and no later step keeps it by itself."""

    kind: ClassVar[str] = "core.KeepFont"
    sender: ClassVar = "server"
    pin: FontPin

    @property
    def label(self) -> str:
        return "Keep a font"

    @property
    def summary(self) -> str:
        return f"{self.pin.family}: kept in this document"

    def apply(self, ctx: Context) -> Command:
        book = ctx.model.font_pins
        before = book.get(self.pin.family)
        book.set(self.pin)
        ctx.emit(FontPinsChanged(tuple(book.to_data())))
        return PinFonts((before if before is not None else replace(self.pin, kept=False),))

    def to_data(self) -> dict:
        return {"pin": self.pin.to_data()}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> KeepFont:
        return cls(FontPin.from_data(data["pin"]))

    def footprint(self) -> Footprint:
        """Whether the document keeps one family's files."""
        return Footprint.of([Spot("font", self.pin.family.casefold(), "kept")])


@core_commands.register
@dataclass(frozen=True)
class KeepServerFonts(Command):
    """Turn "Also keep the fonts this server has" on or off (D1053): a step of its own, so the history says who did.
    While it is on, the step that first asks for a family keeps the server's files of it in the document (the server's
    pinner sees the flag); turning it on keeps those of the families asked for already, in the same step
    (:class:`WithFontPins`). Turning it off keeps nothing new and leaves what is kept as it is."""

    kind: ClassVar[str] = "core.KeepServerFonts"
    sender: ClassVar = "server"
    on: bool

    @property
    def label(self) -> str:
        return "Keep the fonts this server has"

    @property
    def summary(self) -> str:
        return f"turned {'on' if self.on else 'off'}: also keep the fonts this server has"

    def apply(self, ctx: Context) -> Command:
        book = ctx.model.font_pins
        was = book.keep_server
        book.keep_server = self.on
        ctx.emit(FontPinsChanged(tuple(book.to_data())))
        return KeepServerFonts(was)

    def to_data(self) -> dict:
        return {"on": self.on}

    @classmethod
    def from_data(cls, data: dict, registry: CommandRegistry) -> KeepServerFonts:
        return cls(bool(data["on"]))

    def footprint(self) -> Footprint:
        """Whether the document keeps the server's fonts."""
        return Footprint.of([Spot("setting", "server-fonts")])


@core_commands.register
@dataclass(frozen=True)
class WithFontPins(Batch):
    """A person's step and the pins of the families it first asked for: one history line, which reads as the step
    (``Quote now uses Source Serif 4``), and one undo, which takes the pins away with it."""

    kind: ClassVar[str] = "core.WithFontPins"
    sender: ClassVar = "server"

    @property
    def label(self) -> str:
        return self.commands[0].label

    @property
    def summary(self) -> str:
        return self.commands[0].summary

    @property
    def undoable(self) -> bool:  # type: ignore[override]  # a property for Command's class attribute, as in Batch
        return self.commands[0].undoable

    def redacted(self) -> Command:
        return WithFontPins(tuple(c.redacted() for c in self.commands), self.name)

    def redacted_in(self, model: type[DocumentModel]) -> Command:
        return WithFontPins(tuple(c.redacted_in(model) for c in self.commands), self.name)


def pins_wanted(model: DocumentModel, pinner: FontPinner) -> PinFonts | None:
    """The pins a step must add to ``model`` as it is now: one for each family its styles ask for that has none yet and
    that the pinner has files for. ``None`` when there is nothing to pin."""
    pins = model.font_pins
    unpinned = tuple(need.family for need in model.requirements().fonts if need.family not in pins)
    if not unpinned:
        return None
    found = pinner.kept_pins_for(unpinned) if pins.keep_server else pinner.pins_for(unpinned)
    return PinFonts(found) if found else None
