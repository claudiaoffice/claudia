"""Commands of the creates model: the slides.

Everything about objects — shapes, images, text boxes: define, forget, add, remove, move, resize, rotate, retext,
snap — is shared with composes and computes and lives in :mod:`claudia_core.objects` (E10.16). What is left here
is what only a presentation has: slides, their speaker notes (D342) and planned times (D343), and how it is
printed (D917). Its language is the kernel's
(:class:`~claudia_core.SetLanguage`), the same command composes uses.

Every command carries final values and returns its exact inverse, so undo, replay and checkpoints work on the
kernel without any creates-specific code in it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from claudia_core import Command, Context, Footprint, Spot
from claudia_core.object_commands import taken_name, thing

from .events import PrintSetupChanged, SlideNotesChanged, SlidesChanged, SlideTimeChanged
from .model import SlideModel
from .printing import PrintSetup

register = SlideModel.registry.register


@register
@dataclass(frozen=True)
class AddSlide(Command):
    """Add an empty slide, at the end or at a place. It carries notes, a planned time and a name only when it is the
    inverse of removing a slide that had them (a name and a description too), or when the server names a new one
    (D550). ``layout`` is the layout it follows; ``""`` lets it follow the one of the slide before it (E10.4)."""

    kind: ClassVar[str] = "creates.AddSlide"
    id: str
    at: int | None = None
    notes: str = ""
    seconds: int | None = None
    name: str = ""
    description: str = ""
    layout: str = ""

    @property
    def label(self) -> str:
        return "Add slide"

    @property
    def summary(self) -> str:
        return "Added a slide"

    def apply(self, ctx: Context[SlideModel]) -> Command:
        ctx.model.insert_slide(self.id, self.at, self.notes, self.seconds, self.name, self.description, self.layout)
        ctx.emit(SlidesChanged())
        return RemoveSlide(self.id)

    def to_data(self) -> dict:
        data: dict = {"id": self.id, "at": self.at}
        if self.notes:
            data["notes"] = self.notes
        if self.seconds is not None:
            data["seconds"] = self.seconds
        if self.name:
            data["name"] = self.name
        if self.description:
            data["description"] = self.description
        if self.layout:
            data["layout"] = self.layout
        return data

    @classmethod
    def from_data(cls, data, registry) -> AddSlide:
        return cls(
            data["id"],
            data.get("at"),
            data.get("notes", ""),
            data.get("seconds"),
            data.get("name", ""),
            data.get("description", ""),
            data.get("layout", ""),
        )

    def footprint(self) -> Footprint:
        """The slide, made whole, and the name it takes (D552); it needs the layout it follows."""
        named = [taken_name(self.name)] if self.name else []
        return Footprint.of([thing(self.id), *named], [thing(self.layout)] if self.layout else [])

    def redacted(self) -> Command:
        """Notes and the description are content (E1.8); the slide itself is what later commands refer to."""
        return AddSlide(self.id, self.at, name=self.name, layout=self.layout)


@register
@dataclass(frozen=True)
class RemoveSlide(Command):
    """Remove an empty slide (its objects must be removed first)."""

    kind: ClassVar[str] = "creates.RemoveSlide"
    id: str

    @property
    def label(self) -> str:
        return "Remove slide"

    @property
    def summary(self) -> str:
        return "Removed a slide"

    def apply(self, ctx: Context[SlideModel]) -> Command:
        notes = ctx.model.notes.get(self.id, "")
        seconds = ctx.model.times.get(self.id)
        record = ctx.model.slides[self.id]
        layout = ctx.model.slide_layouts[self.id]
        place = ctx.model.delete_slide(self.id)
        ctx.emit(SlidesChanged())
        return AddSlide(self.id, place, notes, seconds, record.name, record.description, layout)

    def to_data(self) -> dict:
        return {"id": self.id}

    @classmethod
    def from_data(cls, data, registry) -> RemoveSlide:
        return cls(data["id"])

    def footprint(self) -> Footprint:
        """The whole slide: its notes, time, layout, name, description and every object on it (E1.4)."""
        return Footprint.of([thing(self.id)])

    def redacted(self) -> Command:
        return self


@register
@dataclass(frozen=True)
class MoveSlide(Command):
    """Put a slide at place ``at`` (from 0) in the order of the presentation (D2221): the final place, so that undo,
    replay and a colleague's view end the same way. Its inverse puts it back where it was."""

    kind: ClassVar[str] = "creates.MoveSlide"
    id: str
    at: int

    @property
    def label(self) -> str:
        return "Move slide"

    @property
    def summary(self) -> str:
        return "Moved a slide"

    def apply(self, ctx: Context[SlideModel]) -> Command:
        place = ctx.model.move_slide(self.id, self.at)
        ctx.emit(SlidesChanged())
        return MoveSlide(self.id, place)

    def to_data(self) -> dict:
        return {"id": self.id, "at": self.at}

    @classmethod
    def from_data(cls, data, registry) -> MoveSlide:
        return cls(data["id"], data["at"])

    def footprint(self) -> Footprint:
        """The slide's place in the order."""
        return Footprint.of([thing(self.id, "place")])

    def redacted(self) -> Command:
        return self


@register
@dataclass(frozen=True)
class SetPrintSetup(Command):
    """Say how the presentation is printed (D917): the layout and the page. One step for everybody."""

    kind: ClassVar[str] = "creates.SetPrintSetup"
    setup: PrintSetup

    @property
    def label(self) -> str:
        return "Print setup"

    @property
    def summary(self) -> str:
        return f"set printing to {self.setup.describe()}"

    def apply(self, ctx: Context[SlideModel]) -> Command:
        old = ctx.model.print_setup
        ctx.model.print_setup = self.setup
        ctx.emit(PrintSetupChanged(self.setup.to_data()))
        return SetPrintSetup(old)

    def to_data(self) -> dict:
        return {"setup": self.setup.to_data()}

    @classmethod
    def from_data(cls, data, registry) -> SetPrintSetup:
        return cls(PrintSetup.from_data(data["setup"]))

    def footprint(self) -> Footprint:
        """How the presentation is printed."""
        return Footprint.of([Spot("setting", "print-setup")])


@register
@dataclass(frozen=True)
class SetSlideNotes(Command):
    """Set the speaker notes of a slide (D342): Markdown, shown formatted in the presenter view and nowhere else.
    ``""`` clears them."""

    kind: ClassVar[str] = "creates.SetSlideNotes"
    slide: str
    notes: str

    @property
    def label(self) -> str:
        return "Speaker notes"

    @property
    def summary(self) -> str:
        return "cleared the speaker notes of a slide" if not self.notes else "edited the speaker notes of a slide"

    def apply(self, ctx: Context[SlideModel]) -> Command:
        old = ctx.model.set_notes(self.slide, self.notes)
        ctx.emit(SlideNotesChanged(self.slide, ctx.model.notes_of(self.slide)))
        return SetSlideNotes(self.slide, old)

    def to_data(self) -> dict:
        return {"slide": self.slide, "notes": self.notes}

    @classmethod
    def from_data(cls, data, registry) -> SetSlideNotes:
        return cls(data["slide"], data["notes"])

    def footprint(self) -> Footprint:
        """The slide's speaker notes: one piece of text."""
        return Footprint.of([thing(self.slide, "notes")])

    def redacted(self) -> Command:
        return SetSlideNotes(self.slide, "")

    def stub(self) -> dict:
        return {"slide": self.slide}


@register
@dataclass(frozen=True)
class SetSlideTime(Command):
    """Set the planned time of a slide (D343) in whole seconds; ``None`` clears it."""

    kind: ClassVar[str] = "creates.SetSlideTime"
    slide: str
    seconds: int | None

    @property
    def label(self) -> str:
        return "Planned time"

    @property
    def summary(self) -> str:
        if self.seconds is None:
            return "removed the planned time of a slide"
        return f"planned {self.seconds // 60}:{self.seconds % 60:02d} for a slide"

    def apply(self, ctx: Context[SlideModel]) -> Command:
        old = ctx.model.set_time(self.slide, self.seconds)
        ctx.emit(SlideTimeChanged(self.slide, self.seconds))
        return SetSlideTime(self.slide, old)

    def to_data(self) -> dict:
        return {"slide": self.slide, "seconds": self.seconds}

    @classmethod
    def from_data(cls, data, registry) -> SetSlideTime:
        return cls(data["slide"], data.get("seconds"))

    def footprint(self) -> Footprint:
        """The slide's planned time."""
        return Footprint.of([thing(self.slide, "time")])

    def redacted(self) -> Command:
        return self
