"""A person's scrapbook (E16.7, E16.8, D2121): her notes beside a document, kept in her private notes (D1110, D1265).

A **note** is a text, or an image with an optional text. It sits in at most one of her own **folders**; a note in none
is in the Inbox. A **pin** links a note to a spot in the document: an element id and, optionally, the words it was
pinned to (D1108). The Inbox and Media (the image notes) are views, not folders, so they cannot be out of date (D1117).

A :class:`Scrapbook` is a value: every change returns a new one. The kernel makes no ids and reads no clock, so whoever
changes a scrapbook passes the note's id and the time. :meth:`Scrapbook.to_payloads` and :meth:`Scrapbook.from_payloads`
are its kept form, the blocks of the person's private notes: one JSON record, then one block per image.

The same record keeps which glasses she wears in the document and the glosses she dismissed there
(:class:`WornGlasses`, E17.6, D1857): the private notes are the one place per person in a document.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any, Literal

from .assets import ImageError, decode_image
from .errors import N_, KernelError, Refusal

FORMAT = "claudia-scrapbook"
VERSION = 1
MAX_NOTE_CHARS = 20_000
MAX_NOTES = 5_000
MAX_FOLDERS = 200
MAX_FOLDER_NAME_CHARS = 80
MAX_PINS = 50
MAX_DISMISSED = 2_000
MAX_ELEMENT_CHARS = 200
MAX_QUOTE_CHARS = 300


class ScrapbookRefusal(Refusal):
    """A change to a scrapbook that cannot be made; the sentence says why, for the person who asked."""


class UnreadableScrapbook(KernelError):
    """The blocks of private notes do not hold a scrapbook this version can read: a newer version, or a broken one."""

    code = "unreadable_scrapbook"


#: A dismissed gloss: the glasses, the paragraph, where its words are (code points) and the words (E17.6, D1842).
Dismissal = tuple[str, str, int, int, str]


@dataclass(frozen=True)
class WornGlasses:
    """Which glasses a person wears in a document, and the glosses she dismissed there (E17.6, D1842, D1857). The
    glasses are named, not known here: the server says which it has."""

    on: tuple[str, ...] = ()
    dismissed: tuple[Dismissal, ...] = ()

    def to_data(self) -> dict[str, Any]:
        """The glasses as the record keeps them: their names and each dismissal as a list of five."""
        return {"on": list(self.on), "dismissed": [list(d) for d in self.dismissed]}

    @classmethod
    def from_data(cls, data: object) -> WornGlasses:
        """The glasses of a kept record; what is not a name or a dismissal is left out, never refused (a help)."""
        if not isinstance(data, dict):
            return cls()
        on = tuple(dict.fromkeys(n for n in data.get("on", ()) if isinstance(n, str) and n))
        dismissed = tuple(
            dict.fromkeys(d for d in (_dismissal(raw) for raw in data.get("dismissed", ())) if d is not None)
        )
        return cls(on, dismissed[-MAX_DISMISSED:])


def _dismissal(raw: object) -> Dismissal | None:
    if not isinstance(raw, list | tuple) or len(raw) != 5:
        return None
    glasses, paragraph, start, end, words = raw
    texts = all(isinstance(t, str) for t in (glasses, paragraph, words))
    numbers = all(isinstance(n, int) and not isinstance(n, bool) for n in (start, end))
    return (glasses, paragraph, start, end, words) if texts and numbers else None


@dataclass(frozen=True)
class Pin:
    """A link from a note to a spot in the document: an element id, and optionally the words it was pinned to."""

    element: str
    quote: str | None = None

    def __post_init__(self) -> None:
        if not self.element or len(self.element) > MAX_ELEMENT_CHARS:
            raise ScrapbookRefusal(N_("a pin names an element of at most {limit} characters"), limit=MAX_ELEMENT_CHARS)
        if self.quote is not None and not 0 < len(self.quote) <= MAX_QUOTE_CHARS:
            raise ScrapbookRefusal(N_("a pinned quote has 1 to {limit} characters"), limit=MAX_QUOTE_CHARS)


@dataclass(frozen=True)
class Folder:
    """One of the person's own folders."""

    id: str
    name: str


@dataclass(frozen=True)
class Note:
    """One note: its text, the id of its image if it has one (the sha256 of the bytes), its folder (``None``: the
    Inbox), its pins, when it was made, and when its person last shared a copy of it into the document (D1113, D2124:
    ``None`` if never; only she sees it)."""

    id: str
    text: str
    made: str
    image: str | None = None
    folder: str | None = None
    pins: tuple[Pin, ...] = ()
    shared: str | None = None

    @property
    def kind(self) -> Literal["text", "image"]:
        """``"image"`` for a note with a picture, else ``"text"``."""
        return "text" if self.image is None else "image"


@dataclass(frozen=True)
class Scrapbook:
    """A person's notes and folders, and the bytes of the images her notes show (by id)."""

    notes: tuple[Note, ...] = ()
    folders: tuple[Folder, ...] = ()
    images: Mapping[str, bytes] = field(default_factory=lambda: MappingProxyType({}))
    #: the glasses she wears in the document and what she dismissed there (E17.6, D1857)
    glasses: WornGlasses = field(default_factory=WornGlasses)

    def wearing(self, glasses: WornGlasses) -> Scrapbook:
        """The same scrapbook, keeping ``glasses`` as what she wears; at most ``MAX_DISMISSED`` dismissals, the
        latest."""
        return replace(self, glasses=WornGlasses(glasses.on, tuple(glasses.dismissed)[-MAX_DISMISSED:]))

    # --- views ------------------------------------------------------------------------------------------------------

    @property
    def inbox(self) -> tuple[Note, ...]:
        """The notes in no folder of the person's own."""
        return tuple(note for note in self.notes if note.folder is None)

    @property
    def media(self) -> tuple[Note, ...]:
        """The notes with a picture."""
        return tuple(note for note in self.notes if note.image is not None)

    def in_folder(self, folder_id: str) -> tuple[Note, ...]:
        """The notes filed into this folder."""
        return tuple(note for note in self.notes if note.folder == folder_id)

    def pinned_to(self, element: str) -> tuple[Note, ...]:
        """The notes with a pin on this element."""
        return tuple(note for note in self.notes if any(pin.element == element for pin in note.pins))

    def search(self, words: str) -> tuple[Note, ...]:
        """The notes whose text holds ``words``, letter case ignored; every note for nothing but spaces."""
        wanted = words.strip().casefold()
        return tuple(note for note in self.notes if wanted in note.text.casefold())

    def image(self, note: Note) -> bytes | None:
        """The bytes of the note's picture, or ``None`` for a text note."""
        return None if note.image is None else self.images[note.image]

    # --- notes ------------------------------------------------------------------------------------------------------

    def jot(self, note_id: str, text: str, *, made: str) -> Scrapbook:
        """A new text note in the Inbox."""
        if not text.strip():
            raise ScrapbookRefusal(N_("a note needs some text"))
        return self._added(Note(note_id, _checked_text(text), made))

    def add_image(self, note_id: str, data: bytes, *, made: str, text: str = "") -> Scrapbook:
        """A new note in the Inbox showing the picture in ``data`` (checked as for any image), with an optional text."""
        try:
            asset = decode_image(data)
        except ImageError as error:
            raise ScrapbookRefusal(error.template, **error.params) from None
        book = self._added(Note(note_id, _checked_text(text), made, image=asset.id))
        return replace(book, images=MappingProxyType({**book.images, asset.id: asset.data}))

    def edit(self, note_id: str, text: str) -> Scrapbook:
        """The note with a new text."""
        note = self._note(note_id)
        if note.image is None and not text.strip():
            raise ScrapbookRefusal(N_("a note needs some text"))
        return self._with(replace(note, text=_checked_text(text)))

    def remove(self, note_id: str) -> Scrapbook:
        """The scrapbook without this note; a picture no other note shows goes with it."""
        self._note(note_id)
        return self._kept(tuple(note for note in self.notes if note.id != note_id), self.folders)

    # --- folders ----------------------------------------------------------------------------------------------------

    def make_folder(self, folder_id: str, name: str) -> Scrapbook:
        """A new, empty folder of the person's own."""
        if len(self.folders) >= MAX_FOLDERS:
            raise ScrapbookRefusal(N_("a scrapbook has at most {limit} folders"), limit=MAX_FOLDERS)
        if any(folder.id == folder_id for folder in self.folders):
            raise ScrapbookRefusal(N_("there is already a folder with this id"))
        return replace(self, folders=(*self.folders, Folder(folder_id, self._free_name(name))))

    def rename_folder(self, folder_id: str, name: str) -> Scrapbook:
        """The folder under a new name."""
        self._folder(folder_id)
        others = replace(self, folders=tuple(folder for folder in self.folders if folder.id != folder_id))
        new = Folder(folder_id, others._free_name(name))
        return replace(self, folders=tuple(new if folder.id == folder_id else folder for folder in self.folders))

    def remove_folder(self, folder_id: str) -> Scrapbook:
        """The scrapbook without this folder; its notes go back into the Inbox."""
        self._folder(folder_id)
        notes = tuple(replace(note, folder=None) if note.folder == folder_id else note for note in self.notes)
        return replace(self, notes=notes, folders=tuple(folder for folder in self.folders if folder.id != folder_id))

    def file(self, note_id: str, folder_id: str | None) -> Scrapbook:
        """The note filed into this folder, or back into the Inbox for ``None``."""
        if folder_id is not None:
            self._folder(folder_id)
        return self._with(replace(self._note(note_id), folder=folder_id))

    # --- pins -------------------------------------------------------------------------------------------------------

    def pin(self, note_id: str, pin: Pin) -> Scrapbook:
        """The note pinned to one more spot; a pin it already has is kept once."""
        note = self._note(note_id)
        if pin in note.pins:
            return self
        if len(note.pins) >= MAX_PINS:
            raise ScrapbookRefusal(N_("a note has at most {limit} pins"), limit=MAX_PINS)
        return self._with(replace(note, pins=(*note.pins, pin)))

    def unpin(self, note_id: str, pin: Pin) -> Scrapbook:
        """The note without this pin."""
        note = self._note(note_id)
        return self._with(replace(note, pins=tuple(kept for kept in note.pins if kept != pin)))

    def mark_shared(self, note_id: str, *, at: str) -> Scrapbook:
        """The note marked as shared at ``at``: a copy of it went into the document (D1113). The note itself does not
        change, and nothing in the copy points back to it."""
        return self._with(replace(self._note(note_id), shared=at))

    # --- the kept form ----------------------------------------------------------------------------------------------

    def to_payloads(self) -> list[bytes]:
        """The blocks of private notes that keep this scrapbook: the record, then each image in the record's order."""
        order = _image_order(self.notes)
        record = {
            "format": FORMAT,
            "version": VERSION,
            "notes": [_note_data(note) for note in self.notes],
            "folders": [{"id": folder.id, "name": folder.name} for folder in self.folders],
            "images": order,
        }
        if self.glasses != WornGlasses():
            record["glasses"] = self.glasses.to_data()
        encoded = json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return [encoded, *(self.images[image_id] for image_id in order)]

    @classmethod
    def from_payloads(cls, payloads: Sequence[bytes]) -> Scrapbook:
        """The scrapbook the blocks of private notes keep; no blocks is an empty one. :class:`UnreadableScrapbook` for
        a newer version, or blocks that are not a scrapbook or break its rules."""
        if not payloads:
            return cls()
        record = _record(payloads[0])
        try:
            return _scrapbook_of(record, payloads[1:])
        except (KeyError, TypeError, ValueError) as error:
            raise UnreadableScrapbook(f"the scrapbook does not fit its rules: {error}") from None

    # --- inside -----------------------------------------------------------------------------------------------------

    def _note(self, note_id: str) -> Note:
        for note in self.notes:
            if note.id == note_id:
                return note
        raise ScrapbookRefusal(N_("this note is not in the scrapbook any more"))

    def _folder(self, folder_id: str) -> Folder:
        for folder in self.folders:
            if folder.id == folder_id:
                return folder
        raise ScrapbookRefusal(N_("this folder is not in the scrapbook any more"))

    def _added(self, note: Note) -> Scrapbook:
        if any(kept.id == note.id for kept in self.notes):
            raise ScrapbookRefusal(N_("there is already a note with this id"))
        if len(self.notes) >= MAX_NOTES:
            raise ScrapbookRefusal(N_("a scrapbook has at most {limit} notes"), limit=MAX_NOTES)
        return replace(self, notes=(*self.notes, note))

    def _with(self, changed: Note) -> Scrapbook:
        return replace(self, notes=tuple(changed if note.id == changed.id else note for note in self.notes))

    def _kept(self, notes: tuple[Note, ...], folders: tuple[Folder, ...]) -> Scrapbook:
        shown = {note.image for note in notes}
        images = {image_id: data for image_id, data in self.images.items() if image_id in shown}
        return Scrapbook(notes, folders, MappingProxyType(images), self.glasses)

    def _free_name(self, name: str) -> str:
        name = name.strip()
        if not 0 < len(name) <= MAX_FOLDER_NAME_CHARS:
            raise ScrapbookRefusal(N_("a folder's name has 1 to {limit} characters"), limit=MAX_FOLDER_NAME_CHARS)
        if any(folder.name.casefold() == name.casefold() for folder in self.folders):
            raise ScrapbookRefusal(N_("there is already a folder called “{name}”"), name=name)
        return name


def _checked_text(text: str) -> str:
    if len(text) > MAX_NOTE_CHARS:
        raise ScrapbookRefusal(N_("a note has at most {limit} characters"), limit=MAX_NOTE_CHARS)
    return text


def _image_order(notes: Iterable[Note]) -> list[str]:
    return list(dict.fromkeys(note.image for note in notes if note.image is not None))


def _note_data(note: Note) -> dict[str, Any]:
    return {
        "id": note.id,
        "text": note.text,
        "made": note.made,
        "image": note.image,
        "folder": note.folder,
        "pins": [{"element": pin.element, "quote": pin.quote} for pin in note.pins],
        "shared": note.shared,
    }


def _record(payload: bytes) -> dict[str, Any]:
    try:
        record = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise UnreadableScrapbook("the private notes do not hold a scrapbook") from None
    if not isinstance(record, dict) or record.get("format") != FORMAT:
        raise UnreadableScrapbook("the private notes do not hold a scrapbook")
    version = record.get("version")
    if not isinstance(version, int) or version < 1:
        raise UnreadableScrapbook("the scrapbook has no version")
    if version > VERSION:
        raise UnreadableScrapbook(f"the scrapbook was written by a newer claudia (version {version})")
    return record


def _scrapbook_of(record: Mapping[str, Any], pictures: Sequence[bytes]) -> Scrapbook:
    images = _images_of(record["images"], pictures)
    book = Scrapbook(images=MappingProxyType(images))
    for data in record["folders"]:
        book = book.make_folder(_text(data["id"]), _text(data["name"]))
    for data in record["notes"]:
        book = _with_note(book, data)
    if set(_image_order(book.notes)) != set(images):
        raise ValueError("the images do not match the notes")
    return book.wearing(WornGlasses.from_data(record.get("glasses")))


def _images_of(order: Sequence[str], pictures: Sequence[bytes]) -> dict[str, bytes]:
    if len(order) != len(pictures):
        raise UnreadableScrapbook("the scrapbook's images are not all there")
    for image_id, data in zip(order, pictures, strict=True):
        if hashlib.sha256(data).hexdigest() != image_id:
            raise UnreadableScrapbook("an image of the scrapbook does not match its id")
    return dict(zip(order, pictures, strict=True))


def _with_note(book: Scrapbook, data: Mapping[str, Any]) -> Scrapbook:
    image, folder = data["image"], data["folder"]
    if image is not None and image not in book.images:
        raise ValueError("a note shows an image that is not there")
    if folder is not None:
        book._folder(_text(folder))
    pins = tuple(_pin_of(pin) for pin in data["pins"])
    if len(pins) > MAX_PINS:
        raise ValueError("a note has too many pins")
    shared = data.get("shared")  # a record written before D2124 has none
    note = Note(_text(data["id"]), _checked_text(_text(data["text"])), _text(data["made"]), image, folder, pins)
    if shared is not None:
        note = replace(note, shared=_text(shared))
    return book._added(note)


def _pin_of(data: Mapping[str, Any]) -> Pin:
    quote = data["quote"]
    return Pin(_text(data["element"]), None if quote is None else _text(quote))


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("a text was expected")
    return value
