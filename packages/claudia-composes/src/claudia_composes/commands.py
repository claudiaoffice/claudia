"""Commands of the text model (E9.1). Every one carries final values and returns its exact inverse.

Text is addressed by paragraph id and offset, and a paragraph that is split or joined keeps its identity through its
id, so a command written for the old structure can follow later structural edits (``follow`` and ``through``).
Typing, deleting, splitting, joining and styling are the ways people change a document; accepting a proposal is an
ordinary edit by the person who accepts it (D63), made of the same steps.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import ClassVar

from claudia_core import (
    IDENTITY,
    Batch,
    Command,
    Context,
    DeleteText,
    Footprint,
    InsertText,
    ObjectSet,
    PageSetup,
    Refusal,
    Region,
    SetLanguage,
    SetListItem,
    Spot,
    clean_name,
    words_of,
)
from claudia_core.language import normalize_language
from claudia_core.object_commands import thing
from claudia_core.paragraphs import languages_of, word_styles_of

from .bibliography import BibliographyChanged, KeptEntry
from .bibtex import read_entry
from .events import (
    LanguagesChanged,
    PageSetupChanged,
    ParagraphsJoined,
    ParagraphsMoved,
    ParagraphSplit,
    ProposalsChanged,
    StyleChanged,
)
from .model import Proposal, TextModel
from .region import TextRange
from .runs import Run
from .spans import Span, TextCommand

register = TextModel.registry.register
SHOWN = 40  # characters of typed text a history sentence quotes


def _quote(text: str) -> str:
    return f"“{text if len(text) <= SHOWN else text[: SHOWN - 1] + '…'}”"


def _moved(ctx: Context[TextModel], command: TextCommand) -> None:
    """Let the open proposals and the floating objects follow a text command, and tell the clients about those
    that moved (:meth:`TextModel.text_moved`)."""
    for event in ctx.model.text_moved(command):
        ctx.emit(event)


# ------------------------------------------------------------------------------ structure
@register
@dataclass(frozen=True)
class SplitParagraph(TextCommand):
    """Cut the paragraph ``paragraph`` at ``offset``: the rest becomes the new paragraph ``new_id``, in ``style``.

    What hangs from the rest goes along with it, and so does what hangs exactly at the cut, unless ``keep``: then that
    stays where it is (D1331: an empty paragraph after a table that hangs at the end of its paragraph)."""

    kind: ClassVar[str] = "composes.SplitParagraph"
    paragraph: str
    offset: int
    new_id: str
    style: str
    #: What the new paragraph is called (D1310); ``""`` for what an older log wrote, which gave it none.
    name: str = ""
    #: What hangs exactly at the cut stays in ``paragraph`` (D1331); not written when false, so older logs read the
    #: same.
    keep: bool = False

    @property
    def label(self) -> str:
        return "New paragraph"

    @property
    def summary(self) -> str:
        return "new paragraph"

    def apply(self, ctx: Context[TextModel]) -> Command:
        ctx.model.split(self.paragraph, self.offset, self.new_id, self.style, self.name)
        ctx.emit(ParagraphSplit(self.paragraph, self.offset, self.new_id, self.style))
        _moved(ctx, self)
        return JoinParagraphs(self.new_id, self.paragraph, self.offset)

    def to_data(self) -> dict:
        data: dict = {"paragraph": self.paragraph, "offset": self.offset, "new_id": self.new_id, "style": self.style}
        if self.name:
            data["name"] = self.name
        if self.keep:
            data["keep"] = True
        return data

    @classmethod
    def from_data(cls, data, registry) -> SplitParagraph:
        return cls(
            data["paragraph"],
            data["offset"],
            data["new_id"],
            data["style"],
            data.get("name", ""),
            data.get("keep", False),
        )

    def regions(self, model) -> tuple[Region, ...]:
        return (TextRange(self.paragraph, self.offset, self.offset + 1),)

    def follow(self, span: Span) -> Span:
        paragraph, start, end = span
        if paragraph != self.paragraph:
            return span
        if start > self.offset or (start == self.offset and not (self.keep and end == start)):
            return (self.new_id, start - self.offset, end - self.offset)
        return (paragraph, start, min(end, self.offset))

    def through(self, other: Command) -> Command | None:
        """Where it splits moves with colleagues' typing."""
        if not isinstance(other, TextCommand):
            return self
        paragraph, offset, _ = other.follow((self.paragraph, self.offset, self.offset))
        return replace(self, paragraph=paragraph, offset=offset)

    def footprint(self) -> Footprint:
        """The place where it splits, and the new paragraph, made whole; it needs the new paragraph's style."""
        return Footprint.of(
            [words_of(self.paragraph, self.offset, self.offset), thing(self.new_id)], [Spot("style", self.style)]
        )


#: What a paragraph has of its own beside its words: lost when it is joined into the one before it.
_OWN = ("style", "item", "generated", "language")


@register
@dataclass(frozen=True)
class JoinParagraphs(TextCommand):
    """Put the paragraph ``paragraph`` at the end of ``into``, the one right before it, whose text is ``at`` long."""

    kind: ClassVar[str] = "composes.JoinParagraphs"
    paragraph: str
    into: str
    at: int

    @property
    def label(self) -> str:
        return "Join paragraphs"

    @property
    def summary(self) -> str:
        return "joined paragraphs"

    def apply(self, ctx: Context[TextModel]) -> Command:
        # Undone, the join is a split at ``at``. What hangs there now came from ``into`` (its end) or from ``paragraph``
        # (its start). When ``paragraph`` had nothing hanging from it, it was all ``into``'s, and the split keeps it
        # there.
        kept = not ctx.model.objects_on(self.paragraph)
        gone = ctx.model.join(self.paragraph, self.into, self.at)
        ctx.emit(ParagraphsJoined(self.paragraph, self.into, self.at))
        joined = ctx.model.paragraph(self.into)
        if any(r.language is None for r in gone.runs) and any(
            r.language is not None for r in joined.runs
        ):  # its words may have been stated in their language (``TextModel._as_stated``): a replica learns how
            ctx.emit(LanguagesChanged(self.into, joined.language, joined.runs))
        _moved(ctx, self)
        split = SplitParagraph(self.into, self.at, self.paragraph, gone.style, keep=kept)
        undo: list[Command] = [split]
        if gone.item != joined.item:  # a split gives the new paragraph that item anyway
            undo.append(SetListItem(self.paragraph, gone.item))
        if gone.language != joined.language:  # a split gives the new paragraph the joined one's language (E17.7)
            undo.append(SetParagraphLanguage((self.paragraph,), gone.language))
        if gone.text and languages_of(gone.runs, 0, len(gone.text)) != languages_of(
            joined.runs, self.at, self.at + len(gone.text)
        ):  # its words were stated in the language they had (``TextModel._as_stated``)
            undo.append(SetWordsLanguage(self.paragraph, 0, languages_of(gone.runs, 0, len(gone.text))))
        return undo[0] if len(undo) == 1 else Batch(tuple(undo))

    def to_data(self) -> dict:
        return {"paragraph": self.paragraph, "into": self.into, "at": self.at}

    @classmethod
    def from_data(cls, data, registry) -> JoinParagraphs:
        return cls(data["paragraph"], data["into"], data["at"])

    def regions(self, model) -> tuple[Region, ...]:
        return (TextRange(self.into, self.at, self.at + 1), TextRange(self.paragraph, 0, 1))

    def follow(self, span: Span) -> Span:
        paragraph, start, end = span
        if paragraph == self.paragraph:
            return (self.into, start + self.at, end + self.at)
        return span

    def through(self, other: Command) -> Command | None:
        """Where the joined words go moves with colleagues' typing."""
        if not isinstance(other, TextCommand):
            return self
        into, at, _ = other.follow((self.into, self.at, self.at))
        return replace(self, into=into, at=at)

    def footprint(self) -> Footprint:
        """What the joined paragraph loses: the paragraph itself (:data:`~claudia_core.IDENTITY`: what points at it,
        a cross-reference, needs it), its own style, item, table of contents, language, name and description. Its words
        go on in ``into``, so a colleague's typing in them does not stop the join."""
        return Footprint.of(
            [
                thing(self.paragraph, IDENTITY),
                *(Spot("paragraph", self.paragraph, f) for f in _OWN),
                *(thing(self.paragraph, f) for f in ("name", "description")),
            ]
        )


@register
@dataclass(frozen=True)
class SetStyle(TextCommand):
    """Give a paragraph another named style."""

    kind: ClassVar[str] = "composes.SetStyle"
    paragraph: str
    style: str

    @property
    def label(self) -> str:
        return "Style"

    @property
    def summary(self) -> str:
        return f"style {self.style}"

    def apply(self, ctx: Context[TextModel]) -> Command:
        model = ctx.model
        model.check_style(self.style)
        paragraph = model.paragraph(self.paragraph)
        old = paragraph.style
        ctx.model.restyle(paragraph.id, self.style)
        ctx.emit(StyleChanged(self.paragraph, self.style))
        return SetStyle(self.paragraph, old)

    def to_data(self) -> dict:
        return {"paragraph": self.paragraph, "style": self.style}

    @classmethod
    def from_data(cls, data, registry) -> SetStyle:
        return cls(data["paragraph"], data["style"])

    def regions(self, model) -> tuple[Region, ...]:
        length = len(model.paragraph(self.paragraph).text) if isinstance(model, TextModel) else 0
        return (TextRange(self.paragraph, 0, max(1, length)),)

    def footprint(self) -> Footprint:
        """The paragraph's style; it needs that style."""
        return Footprint.of([Spot("paragraph", self.paragraph, "style")], [Spot("style", self.style)])


def _tag(language: str | None) -> str | None:
    return None if language is None else normalize_language(language)


@register
@dataclass(frozen=True)
class SetParagraphLanguage(Command):
    """State the language of the paragraphs ``paragraphs`` (E17.7, D1843): a BCP 47 tag, ``"zxx"`` for no language
    (never checked), or ``None`` for the document's. One step; undone, each paragraph gets back what it had."""

    kind: ClassVar[str] = "composes.SetParagraphLanguage"
    paragraphs: tuple[str, ...]
    language: str | None
    #: What each paragraph had, in the order of ``paragraphs``, given back by an undo (``language`` is unused then).
    each: tuple[str | None, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "paragraphs", tuple(self.paragraphs))
        object.__setattr__(self, "language", _tag(self.language))
        object.__setattr__(self, "each", tuple(_tag(t) for t in self.each))
        if self.each and len(self.each) != len(self.paragraphs):
            raise ValueError("one language for each paragraph")

    @property
    def label(self) -> str:
        return "Set paragraph language"

    @property
    def summary(self) -> str:
        return f"stated the language of {len(self.paragraphs)} paragraph{'' if len(self.paragraphs) == 1 else 's'}"

    def apply(self, ctx: Context[TextModel]) -> Command:
        wanted = self.each or (self.language,) * len(self.paragraphs)
        before = tuple(ctx.model.paragraph(p).language for p in self.paragraphs)
        for paragraph, language in zip(self.paragraphs, wanted, strict=True):
            ctx.emit(ctx.model.set_paragraph_language(paragraph, language))
        return SetParagraphLanguage(self.paragraphs, None, before)

    def to_data(self) -> dict:
        data: dict = {"paragraphs": list(self.paragraphs), "language": self.language}
        if self.each:
            data["each"] = list(self.each)
        return data

    @classmethod
    def from_data(cls, data, registry) -> SetParagraphLanguage:
        return cls(tuple(data["paragraphs"]), data.get("language"), tuple(data.get("each", ())))

    def regions(self, model) -> tuple[Region, ...]:
        if not isinstance(model, TextModel):
            return ()
        here = {p.id: p for p in model.paragraphs}
        # a paragraph not there yet is made by the step before in the same batch (the undo of a join)
        return tuple(TextRange(p, 0, max(1, len(here[p].text))) for p in self.paragraphs if p in here)

    def footprint(self) -> Footprint:
        """The stated language of each paragraph."""
        return Footprint.of(Spot("paragraph", p, "language") for p in self.paragraphs)


@register
@dataclass(frozen=True)
class SetWordsLanguage(TextCommand):
    """State the language of words of a paragraph (E17.7, D1843): from ``start`` on, one ``(length, language)`` after
    the other, on their runs; who wrote them stays as it was. A person states one language over a stretch
    (:meth:`of`); the undo puts back what each part had."""

    kind: ClassVar[str] = "composes.SetWordsLanguage"
    paragraph: str
    start: int
    languages: tuple[tuple[int, str | None], ...]

    def __post_init__(self) -> None:
        parts = tuple((int(n), _tag(t)) for n, t in self.languages)
        if any(n <= 0 for n, _ in parts) or self.start < 0:
            raise ValueError("the words whose language is stated are a stretch of a paragraph")
        object.__setattr__(self, "languages", parts)

    @classmethod
    def of(cls, paragraph: str, start: int, end: int, language: str | None) -> SetWordsLanguage:
        """State the words ``start <= i < end`` of ``paragraph`` as ``language``."""
        return cls(paragraph, start, ((end - start, language),))

    @property
    def end(self) -> int:
        """Where the words whose language is stated end."""
        return self.start + sum(n for n, _ in self.languages)

    @property
    def label(self) -> str:
        return "Set language of words"

    @property
    def summary(self) -> str:
        return f"stated the language of {self.end - self.start} character{'' if self.end - self.start == 1 else 's'}"

    def apply(self, ctx: Context[TextModel]) -> Command:
        before = languages_of(ctx.model.paragraph(self.paragraph).runs, self.start, self.end)
        ctx.emit(ctx.model.set_words_language(self.paragraph, self.start, self.languages))
        return SetWordsLanguage(self.paragraph, self.start, before)

    def to_data(self) -> dict:
        return {"paragraph": self.paragraph, "start": self.start, "languages": [list(p) for p in self.languages]}

    @classmethod
    def from_data(cls, data, registry) -> SetWordsLanguage:
        return cls(data["paragraph"], data["start"], tuple((n, t) for n, t in data["languages"]))

    def regions(self, model) -> tuple[Region, ...]:
        return (TextRange(self.paragraph, self.start, self.end),)

    def through(self, other: Command) -> Command | None:
        """The words move with colleagues' typing; once words were typed into them or taken out, what to state
        is no longer clear: their place is gone."""
        if not isinstance(other, TextCommand):
            return self
        paragraph, start, end = other.follow((self.paragraph, self.start, self.end))
        return None if end - start != self.end - self.start else replace(self, paragraph=paragraph, start=start)

    def footprint(self) -> Footprint:
        """The stated language of the words from ``start`` to ``end``."""
        return Footprint.of([Spot("paragraph", self.paragraph, "words-language", (self.start, self.end))])


@register
@dataclass(frozen=True)
class SetWordStyle(TextCommand):
    """Give words of a paragraph a word style (E9.35, D2241, D2242): from ``start`` on, one ``(length, word style)``
    after the other, ``None`` for none, on their runs; who wrote them and their language stay as they were. A person
    styles a stretch with one word style (:meth:`of`), which replaces whatever word styles were there, since a
    character has at most one; the undo puts back what each part had."""

    kind: ClassVar[str] = "composes.SetWordStyle"
    paragraph: str
    start: int
    styles: tuple[tuple[int, str | None], ...]

    def __post_init__(self) -> None:
        parts = tuple((int(n), s) for n, s in self.styles)
        if not parts or any(n <= 0 for n, _ in parts) or self.start < 0:
            raise ValueError("the words that take a word style are a stretch of a paragraph")
        object.__setattr__(self, "styles", parts)

    @classmethod
    def of(cls, paragraph: str, start: int, end: int, style: str | None) -> SetWordStyle:
        """Give the words ``start <= i < end`` of ``paragraph`` the word style ``style`` (``None``: none)."""
        return cls(paragraph, start, ((end - start, style),))

    @property
    def end(self) -> int:
        """Where the styled words end."""
        return self.start + sum(n for n, _ in self.styles)

    @property
    def label(self) -> str:
        return "Set word style"

    @property
    def summary(self) -> str:
        n = self.end - self.start
        characters = f"{n} character{'' if n == 1 else 's'}"
        named = {s for _, s in self.styles}
        if named == {None}:
            return f"took the word style off {characters}"
        if len(named) == 1:
            return f"styled {characters} as {next(iter(named))}"
        return f"gave {characters} their word styles back"

    def apply(self, ctx: Context[TextModel]) -> Command:
        before = word_styles_of(ctx.model.paragraph(self.paragraph).runs, self.start, self.end)
        ctx.emit(ctx.model.set_word_style(self.paragraph, self.start, self.styles))
        return SetWordStyle(self.paragraph, self.start, before)

    def to_data(self) -> dict:
        return {"paragraph": self.paragraph, "start": self.start, "styles": [list(p) for p in self.styles]}

    @classmethod
    def from_data(cls, data, registry) -> SetWordStyle:
        return cls(data["paragraph"], data["start"], tuple((n, s) for n, s in data["styles"]))

    def regions(self, model) -> tuple[Region, ...]:
        return (TextRange(self.paragraph, self.start, self.end),)

    def through(self, other: Command) -> Command | None:
        """The words move with colleagues' typing; once words were typed into them or taken out, what to style is
        no longer clear: their place is gone."""
        if not isinstance(other, TextCommand):
            return self
        paragraph, start, end = other.follow((self.paragraph, self.start, self.end))
        return None if end - start != self.end - self.start else replace(self, paragraph=paragraph, start=start)

    def footprint(self) -> Footprint:
        """The word style of the words from ``start`` to ``end``; it needs the word styles it gives them."""
        return Footprint.of(
            [Spot("paragraph", self.paragraph, "words-style", (self.start, self.end))],
            [Spot("style", s) for s in sorted({s for _, s in self.styles if s is not None})],
        )


@register
@dataclass(frozen=True)
class MoveParagraphs(TextCommand):
    """Put the paragraphs from ``first`` to ``last`` right before ``before``, or at the end of the text when it is
    ``None``: a section moved in the outline or on the corkboard (E9.12, D1105's ``move_section``; D1980).

    No character changes, so the zones of colleagues inside the paragraphs do not stop it and go along with them; only
    the drop point is claimed, so nobody lands a section in the middle of a colleague's sentence (D1981).

    ``paragraphs`` is set on the undo of a move only: the paragraphs it puts back. Colleagues' splits and joins are
    followed; when the paragraphs from ``first`` to ``last`` are no longer those, a colleague moved a section into
    them or part of them away, and the undo is refused rather than carry their section along."""

    kind: ClassVar[str] = "composes.MoveParagraphs"
    first: str
    last: str
    before: str | None
    paragraphs: tuple[str, ...] = ()

    @property
    def label(self) -> str:
        return "Move section"

    @property
    def summary(self) -> str:
        return "moved a section"

    def apply(self, ctx: Context[TextModel]) -> Command:
        moved = self._moved(ctx.model)
        if self.paragraphs and moved != self.paragraphs:
            raise Refusal("A colleague moved a section into these paragraphs or some of them away")
        follower = ctx.model.move(self.first, self.last, self.before)
        ctx.emit(ParagraphsMoved(self.first, self.last, self.before))
        return MoveParagraphs(self.first, self.last, follower, moved)

    def _moved(self, model: TextModel) -> tuple[str, ...]:
        start, end = model.index_of(self.first), model.index_of(self.last)
        return tuple(p.id for p in model.paragraphs[start : end + 1])

    def to_data(self) -> dict:
        data: dict = {"first": self.first, "last": self.last, "before": self.before}
        if self.paragraphs:
            data["paragraphs"] = list(self.paragraphs)
        return data

    @classmethod
    def from_data(cls, data, registry) -> MoveParagraphs:
        return cls(data["first"], data["last"], data["before"], tuple(data.get("paragraphs", ())))

    def regions(self, model) -> tuple[Region, ...]:
        if self.before is not None:
            return (TextRange(self.before, 0, 1),)
        end = model.paragraphs[-1]
        return (TextRange(end.id, max(0, len(end.text) - 1), max(1, len(end.text))),)

    def through(self, other: Command) -> Command | None:
        """Colleagues' splits and joins are followed; a move whose first paragraph or drop point went into
        another one has no place left."""
        if isinstance(other, JoinParagraphs):
            return self._after_join(other)
        if isinstance(other, SplitParagraph):
            return self._after_split(other)
        return self

    def _after_split(self, split: SplitParagraph) -> MoveParagraphs:
        """What a colleague split off a paragraph of the section belongs to it; split off the end, it is the end."""
        moved = self
        if split.paragraph in self.paragraphs:
            at = self.paragraphs.index(split.paragraph) + 1
            moved = replace(self, paragraphs=(*self.paragraphs[:at], split.new_id, *self.paragraphs[at:]))
        if split.paragraph == self.last:
            moved = replace(moved, last=split.new_id)
        return moved

    def _after_join(self, join: JoinParagraphs) -> MoveParagraphs | None:
        """This move after a colleague joined a paragraph into the one before it: refused when its first paragraph
        or its drop point went into another one, or the section is gone; its end moves back when its last one did."""
        if join.paragraph in (self.first, self.before):
            return None
        moved = self
        if join.paragraph in self.paragraphs:
            moved = replace(self, paragraphs=tuple(p for p in self.paragraphs if p != join.paragraph))
        if join.paragraph == self.last:
            moved = replace(moved, last=join.into)
        return moved

    def footprint(self) -> Footprint:
        """Where the paragraphs of the section stand; no character changes."""
        return Footprint.of(thing(p, "place") for p in dict.fromkeys((self.first, self.last, *self.paragraphs)))

    def redacted(self) -> Command:
        return self  # ids only, no words: what comes after depends on where the paragraphs stand


# ------------------------------------------------------------------------------ the page (D904)
@register
@dataclass(frozen=True)
class SetPageSetup(Command):
    """Lay the text out on another page: paper, orientation, margins, page numbers. One step in the history, shared
    by everybody, so every preview and every PDF of the document uses the same page."""

    kind: ClassVar[str] = "composes.SetPageSetup"
    setup: PageSetup

    @property
    def label(self) -> str:
        return "Page setup"

    @property
    def summary(self) -> str:
        return f"set the page to {self.setup.describe()}"

    def apply(self, ctx: Context[TextModel]) -> Command:
        old = ctx.model.page
        ctx.model.page = self.setup
        ctx.emit(PageSetupChanged(self.setup.to_data()))
        return SetPageSetup(old)

    def to_data(self) -> dict:
        return {"setup": self.setup.to_data()}

    @classmethod
    def from_data(cls, data, registry) -> SetPageSetup:
        return cls(PageSetup.from_data(data["setup"]))

    def footprint(self) -> Footprint:
        """The page."""
        return Footprint.of([Spot("setting", "page-setup")])


# ------------------------------------------------------------------------------ the bibliography (E9.15, D2183–D2185)
@register
@dataclass(frozen=True)
class AddBibliographyEntry(Command):
    """Add one BibTeX entry to the bibliography of the text, under the id ``id`` the server made for it and as the
    very ``text`` it was given (D2183), at the place ``at`` (at the end for ``None``) and with the name a person chose
    for it (``name``; none, the worked-out one, by default). Undoing a removal gives it back its place and its name.
    Refused, with a sentence, when ``text`` is not exactly one entry or the bibliography has its citation key already,
    in any case (D2184)."""

    kind: ClassVar[str] = "composes.AddBibliographyEntry"
    id: str
    text: str
    at: int | None = None
    name: str = ""

    @property
    def label(self) -> str:
        return "Add a bibliography entry"

    @property
    def summary(self) -> str:
        return f"added {read_entry(self.text).key} to the bibliography"

    def apply(self, ctx: Context[TextModel]) -> Command:
        entry = read_entry(self.text)
        book = ctx.model.bibliography
        taken = book.with_key(entry.key)
        if taken is not None:
            raise Refusal("The bibliography has an entry with the citation key “{key}” already", key=taken.entry.key)
        if self.at is not None and not 0 <= self.at <= len(book):
            raise ValueError(f"the bibliography has no place {self.at}")
        book.add(KeptEntry(self.id, entry, clean_name(self.name)), self.at)
        ctx.emit(BibliographyChanged(tuple(book.to_summaries())))
        return RemoveBibliographyEntry(self.id)

    def to_data(self) -> dict:
        return (
            {"id": self.id, "text": self.text}
            | ({} if self.at is None else {"at": self.at})
            | ({"name": self.name} if self.name else {})
        )

    @classmethod
    def from_data(cls, data, registry) -> AddBibliographyEntry:
        return cls(str(data["id"]), str(data["text"]), data.get("at"), str(data.get("name", "")))

    def footprint(self) -> Footprint:
        """The entry, made whole."""
        return Footprint.of([Spot("bibliography", self.id)])

    def through(self, other: Command) -> Command | None:
        """An entry put back at its old place (the undo of a removal) has no place once colleagues added or
        removed entries since: the places of the others moved."""
        moved = isinstance(other, AddBibliographyEntry | RemoveBibliographyEntry)
        return None if self.at is not None and moved else self


@register
@dataclass(frozen=True)
class RemoveBibliographyEntry(Command):
    """Take the entry ``id`` out of the bibliography. Its undo puts the entry back where it was, with its name."""

    kind: ClassVar[str] = "composes.RemoveBibliographyEntry"
    id: str

    @property
    def label(self) -> str:
        return "Remove a bibliography entry"

    @property
    def summary(self) -> str:
        return "removed an entry from the bibliography"

    def apply(self, ctx: Context[TextModel]) -> Command:
        book = ctx.model.bibliography
        try:
            kept, at = book.remove(self.id)
        except KeyError:
            raise ValueError(f"the bibliography has no entry {self.id!r}") from None
        ctx.emit(BibliographyChanged(tuple(book.to_summaries())))
        return AddBibliographyEntry(kept.id, kept.entry.text, at, kept.chosen)

    def to_data(self) -> dict:
        return {"id": self.id}

    @classmethod
    def from_data(cls, data, registry) -> RemoveBibliographyEntry:
        return cls(str(data["id"]))

    def footprint(self) -> Footprint:
        """The whole entry: what anybody did to it, and the citations that cite it need it."""
        return Footprint.of([Spot("bibliography", self.id)])


@register
@dataclass(frozen=True)
class RenameBibliographyEntry(Command):
    """Give the entry ``id`` the name ``name``, or back its worked-out name for ``""`` (D2185). Names are the
    bibliography's own: refused, with a sentence, when another entry is called so now, or the name cannot be one."""

    kind: ClassVar[str] = "composes.RenameBibliographyEntry"
    id: str
    name: str

    @property
    def label(self) -> str:
        return "Rename a bibliography entry"

    @property
    def summary(self) -> str:
        name = clean_name(self.name)
        return f"named a bibliography entry “{name}”" if name else "gave a bibliography entry back its worked-out name"

    def apply(self, ctx: Context[TextModel]) -> Command:
        book = ctx.model.bibliography
        try:
            old = book.choose_name(self.id, self.name)
        except KeyError:
            raise ValueError(f"the bibliography has no entry {self.id!r}") from None
        ctx.emit(BibliographyChanged(tuple(book.to_summaries())))
        return RenameBibliographyEntry(self.id, old)

    def to_data(self) -> dict:
        return {"id": self.id, "name": self.name}

    @classmethod
    def from_data(cls, data, registry) -> RenameBibliographyEntry:
        return cls(str(data["id"]), str(data["name"]))

    def footprint(self) -> Footprint:
        """The entry's name; it needs the entry."""
        return Footprint.of([Spot("bibliography", self.id, "name")], [Spot("bibliography", self.id)])


# ------------------------------------------------------------------------------ the language (D915, D917)
@register
@dataclass(frozen=True)
class _SetLanguageAsFirstWritten(SetLanguage):
    """The kind ``SetLanguage`` had before it moved to the kernel (D917), so that a log written with it still opens.
    Its inverse is the kernel's own command."""

    kind: ClassVar[str] = "composes.SetLanguage"


# ------------------------------------------------------------------------------ proposals (D63)
@register
@dataclass(frozen=True)
class Propose(Command):
    """Put a proposal on the document: replace ``original`` (what is at ``start:end`` now) by ``replacement``,
    or ``None`` for a remark that proposes no change. It changes no text and is nobody's undo step."""

    kind: ClassVar[str] = "composes.Propose"
    undoable = False
    id: str
    paragraph: str
    start: int
    end: int
    original: str
    replacement: str | None
    reason: str

    @property
    def label(self) -> str:
        return "Remark" if self.replacement is None else "Proposal"

    @property
    def summary(self) -> str:
        if self.replacement is None:
            return f"remarks on {_quote(self.original)}"
        return f"proposes {_quote(self.original)} → {_quote(self.replacement)}"

    def apply(self, ctx: Context[TextModel]) -> Command:
        proposal = Proposal(
            self.id,
            ctx.author,
            TextRange(self.paragraph, self.start, self.end),
            self.original,
            self.replacement,
            self.reason,
        )
        ctx.model.add_proposal(proposal)
        ctx.emit(ProposalsChanged((ctx.model.proposal_data(proposal),)))
        return ResolveProposal(self.id, "withdrawn")

    def to_data(self) -> dict:
        return {
            "id": self.id,
            "paragraph": self.paragraph,
            "start": self.start,
            "end": self.end,
            "original": self.original,
            "replacement": self.replacement,
            "reason": self.reason,
        }

    @classmethod
    def from_data(cls, data, registry) -> Propose:
        return cls(
            data["id"],
            data["paragraph"],
            data["start"],
            data["end"],
            data["original"],
            data["replacement"],
            data["reason"],
        )

    def footprint(self) -> Footprint:
        """The proposal, made whole."""
        return Footprint.of([Spot("proposal", self.id)])

    def through(self, other: Command) -> Command | None:
        """The words it is about move with colleagues' typing."""
        if not isinstance(other, TextCommand):
            return self
        paragraph, start, end = other.follow((self.paragraph, self.start, self.end))
        return replace(self, paragraph=paragraph, start=start, end=end)

    def redacted(self) -> Command:
        blank = "█" * len(self.original)
        return replace(self, original=blank, replacement=None if self.replacement is None else blank, reason="")

    def stub(self) -> dict:
        return {"id": self.id}


@register
@dataclass(frozen=True)
class ResolveProposal(Command):
    """Set the state of a proposal: rejected, dismissed (a remark), accepted, open again, or withdrawn.

    ``anchor`` puts the proposal back where it was (``[paragraph, start, end]``); the inverse of an accept uses it."""

    kind: ClassVar[str] = "composes.ResolveProposal"
    id: str
    state: str
    anchor: tuple[str, int, int] | None = None

    @property
    def label(self) -> str:
        return {"rejected": "Reject proposal", "dismissed": "Dismiss remark", "accepted": "Accept proposal"}.get(
            self.state, "Proposal"
        )

    @property
    def summary(self) -> str:
        return {
            "rejected": "rejected a proposal",
            "dismissed": "dismissed a remark",
            "accepted": "accepted a proposal",
            "open": "reopened a proposal",
            "withdrawn": "withdrew a proposal",
        }.get(self.state, self.label)

    def apply(self, ctx: Context[TextModel]) -> Command:
        model = ctx.model
        old = model.proposal(self.id)
        if self.state not in ("open", "accepted", "rejected", "dismissed", "withdrawn"):
            raise ValueError(f"no proposal state {self.state!r}")
        anchor = TextRange(*self.anchor) if self.anchor else old.anchor
        updated = replace(old, state=self.state, anchor=anchor)
        model.put_proposal(updated)
        ctx.emit(ProposalsChanged((model.proposal_data(updated),)))
        return ResolveProposal(self.id, old.state, old.anchor.span)

    def to_data(self) -> dict:
        data: dict = {"id": self.id, "state": self.state}
        if self.anchor:
            data["anchor"] = list(self.anchor)
        return data

    @classmethod
    def from_data(cls, data, registry) -> ResolveProposal:
        anchor = data.get("anchor")
        return cls(data["id"], data["state"], None if anchor is None else (anchor[0], anchor[1], anchor[2]))

    def through(self, other: Command) -> Command | None:
        """The text it anchors the proposal to again moves with colleagues' typing."""
        if self.anchor is None or not isinstance(other, TextCommand):
            return self
        return replace(self, anchor=other.follow(self.anchor))

    def footprint(self) -> Footprint:
        """The proposal's state."""
        return Footprint.of([Spot("proposal", self.id, "state")])

    def stub(self) -> dict:
        return {"id": self.id}


@register
@dataclass(frozen=True)
class AcceptProposal(TextCommand):
    """Accept a proposal: the person who runs this command replaces the text, and is its author; the proposal's
    author is recorded as the one it came through (``via``). The command repeats what it does (final values) so that
    cursors and zones can follow it without looking the proposal up."""

    kind: ClassVar[str] = "composes.AcceptProposal"
    id: str
    paragraph: str
    start: int
    end: int
    replacement: str
    proposed_by: str | None = None

    @property
    def label(self) -> str:
        return "Accept proposal"

    @property
    def summary(self) -> str:
        who = self.proposed_by or "somebody"
        what = f": {_quote(self.replacement)}" if self.replacement else " (a deletion)"
        return f"accepted a proposal by {who}{what}"

    def _steps(self, by: str | None) -> list[Command]:
        steps: list[Command] = []
        if self.end > self.start:
            steps.append(DeleteText(self.paragraph, self.start, self.end - self.start))
        if self.replacement:
            runs = (Run(len(self.replacement), by, self.proposed_by),)
            steps.append(InsertText(self.paragraph, self.start, self.replacement, runs))
        return steps

    def leaves(self):
        yield from self._steps(None)

    def apply(self, ctx: Context[TextModel]) -> Command:
        model = ctx.model
        proposal = model.proposal(self.id)
        anchor = proposal.anchor
        if proposal.state != "open" or proposal.replacement is None:
            raise Refusal("only an open proposal that proposes a change can be accepted")
        if model.is_outdated(proposal):
            raise Refusal("the text changed since this was proposed; look at it again")
        if (anchor.paragraph, anchor.start, anchor.end, proposal.replacement) != (
            self.paragraph,
            self.start,
            self.end,
            self.replacement,
        ):
            raise Refusal("this is not the proposal that is on the document")
        steps = [ResolveProposal(self.id, "accepted"), *self._steps(ctx.author)]
        inverses = [step.apply(ctx) for step in steps]
        return Batch(tuple(reversed(inverses)))

    def to_data(self) -> dict:
        return {
            "id": self.id,
            "paragraph": self.paragraph,
            "start": self.start,
            "end": self.end,
            "replacement": self.replacement,
            "proposed_by": self.proposed_by,
        }

    @classmethod
    def from_data(cls, data, registry) -> AcceptProposal:
        return cls(data["id"], data["paragraph"], data["start"], data["end"], data["replacement"], data["proposed_by"])

    def regions(self, model) -> tuple[Region, ...]:
        return (TextRange(self.paragraph, self.start, max(self.end, self.start + 1)),)

    def follow(self, span: Span) -> Span:
        for leaf in self.leaves():
            span = leaf.follow(span)
        return span

    def footprint(self) -> Footprint:
        """The words it replaces, and the proposal's state."""
        return Footprint.of([words_of(self.paragraph, self.start, self.end), Spot("proposal", self.id, "state")])

    def through(self, other: Command) -> Command | None:
        """The words it replaces move with colleagues' typing."""
        if not isinstance(other, TextCommand):
            return self
        paragraph, start, end = other.follow((self.paragraph, self.start, self.end))
        return replace(self, paragraph=paragraph, start=start, end=end)

    def redacted(self) -> Command:
        return replace(self, replacement="█" * len(self.replacement))

    def stub(self) -> dict:
        return {"id": self.id}


# ------------------------------------------------------------------------------ documents are forever
@TextModel.registry.upcaster("composes.InsertText", 1)
@TextModel.registry.upcaster("composes.DeleteText", 1)
def _paragraph_by_id(data: dict) -> dict:
    """Schema 1 named the paragraph by its number. The only paragraph there ever was is ``b1``."""
    return {**data, "paragraph": "b1" if data["paragraph"] == 0 else f"b{data['paragraph'] + 1}"}


_WRAP_SUMMARY = {
    "over": "put an object over the text",
    "around": "let the text flow around an object",
    "above-below": "put an object above and below the text",
    "behind": "put an object behind the text",
}


@register
@dataclass(frozen=True)
class SetObjectWrap(Command):
    """How the text flows round an object, and how far it keeps from it (D1061, D1064); where the object hangs and
    its size do not change. It is one step, so one undo takes back one press of the key that cycles the modes."""

    kind: ClassVar[str] = "composes.SetObjectWrap"
    id: str
    wrap: str
    gap: int

    @property
    def label(self) -> str:
        return "Wrap text"

    @property
    def summary(self) -> str:
        return _WRAP_SUMMARY.get(self.wrap, "changed how the text flows round an object").capitalize()

    def apply(self, ctx: Context[TextModel]) -> Command:
        model = ctx.model
        old = model.get_object(self.id)
        anchor = replace(old.anchor, wrap=self.wrap, gap=self.gap)
        anchor.check_wrap()
        new = replace(old, anchor=anchor)
        model.replace_object(new)
        ctx.emit(model.objects_changed(new.holder, changed=(new,)))
        return SetObjectWrap(self.id, old.anchor.wrap, old.anchor.gap)

    def to_data(self) -> dict:
        return {"id": self.id, "wrap": self.wrap, "gap": self.gap}

    @classmethod
    def from_data(cls, data, registry) -> SetObjectWrap:
        return cls(data["id"], data["wrap"], data["gap"])

    def regions(self, model: object) -> tuple[ObjectSet, ...]:
        return model.selection_of(self.id) if isinstance(model, TextModel) else ()

    def footprint(self) -> Footprint:
        """How the text flows round the object."""
        return Footprint.of([thing(self.id, "wrap")])

    def redacted(self) -> Command:
        return self
