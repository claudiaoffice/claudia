"""The fonts of one open document (E3.13 slices g, h, i and j; D1042–D1045, D1048, D1049): what it asks for, which
files it was written with, whether it is shown with them here, the files its windows draw with, and which fonts it may
keep.

The server holds fonts; a document keeps only those the server lacks, or that a person asks it to keep. Both come
together here, for one document: the server's catalogue and the fonts the document keeps (read from its file). From
them this module gives the document its pins (the step that first asks for a family records its files, D1043) and says
for every family the styles ask for what it is shown with, in one of five words:

``as-written``    the files it was written with are here (or it was never pinned and the server has the family)
``kept``          the document holds those files itself
``other-version`` the family is here, other files than those it was written with
``stand-in``      not here; a font with the same widths is shown, so lines and pages break the same
``missing``       not here, nothing with its widths either

The windows draw a document with the very files it is shown with here (``shown_with``), and print with them too; they
get them through the document's own connection (``font_file``), never through the server's public font routes, so a
font this server keeps for its own people reaches the document's people and nobody else (D1045).

A font comes into a document through one door, :meth:`DocumentFonts.keep`, which checks it against what may be kept
(D1048) and says for each file it refuses why: ``unreadable`` (no font, or a damaged one), ``forbids-embedding``,
``preview-and-print`` (its maker allows a document only to be shown and printed with it, not edited),
``too-large`` (over :data:`~claudia_core.MAX_KEPT_FONT_BYTES`) or ``document-full`` (the document would keep more than
:data:`~claudia_core.MAX_KEPT_FONTS_BYTES` in all). An import keeps the fonts its file carries this way, but not those
of a family the server has, nor a font the file carried only the letters of (``subsetted``, Word's ``w:subsetted``)
(:meth:`DocumentFonts.keep_carried`).

A person brings a font with Add font… (D1056): :meth:`DocumentFonts.check` says what each file is and whether the
document may keep it (also ``other-family``: a font of another family than the one asked for) and changes nothing;
the files that pass are held a while, and the second step keeps them in the document (:meth:`DocumentFonts.keep_step`)
or gives them to the server (:meth:`DocumentFonts.to_server`, :meth:`DocumentFonts.on_server_step`), which also takes
a font the document keeps (Add to server…, D1058). A font that may only stay on this server never leaves with the
document (D1059).
"""

from __future__ import annotations

import base64
import hashlib
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from claudia_core import (
    MAX_KEPT_FONT_BYTES,
    MAX_KEPT_FONTS_BYTES,
    Batch,
    Command,
    Document,
    DocumentModel,
    FontPin,
    FontPins,
    FontUse,
    KeepFont,
    KeepServerFonts,
    PinFonts,
    PinnedFile,
    Refusal,
    StyleBook,
    WithFontPins,
    plan_replace_font,
)
from claudia_core.stand_ins import fall_backs
from claudia_fonts import AddRefused, FontFile, FontProblem, embedding_rights, read_font_data
from claudia_fonts.collection import CollectionRecord
from claudia_opc_io import EmbeddedFont

from .i18n import message_of, msg
from .office_export import import_of
from .protocol import Context, Limits, MethodTable, RequestError

#: Where a font a document keeps comes from, for :func:`claudia_fonts.read_font_data`: the document, and nowhere else.
_KEPT = CollectionRecord("This document", "", redistributable=False)
#: What a font's maker must allow for a document people edit to carry it (OS/2 ``fsType``, D1048).
_EDITABLE = frozenset({"installable", "editable"})


@dataclass(frozen=True)
class _Files:
    """The files of one family that are somewhere: on the server or in the document."""

    family: str
    files: tuple[FontFile, ...]

    @property
    def hashes(self) -> frozenset[str]:
        return frozenset(f.sha256 for f in self.files)


def _pinned(family: str, files: tuple[FontFile, ...], *, kept: bool) -> FontPin:
    return FontPin(family, tuple(PinnedFile(f.sha256, f.style, f.weight, f.italic) for f in files), kept)


_HASH = re.compile(r"[0-9a-f]{64}")


def _unique(files: tuple[FontFile, ...]) -> tuple[FontFile, ...]:
    """``files`` without a second copy of the same file (the first one stays)."""
    seen: dict[str, FontFile] = {}
    for font in files:
        seen.setdefault(font.sha256, font)
    return tuple(seen.values())


@dataclass(frozen=True)
class _Shown:
    """What a family is shown with here: its status word, the files drawn, and the family of a stand-in."""

    status: str
    files: tuple[FontFile, ...]
    stand_in: str | None = None


def _file_view(font: FontFile | PinnedFile) -> dict:
    return {"sha256": font.sha256, "style": font.style, "weight": font.weight, "italic": font.italic}


def _use_view(book: StyleBook, use: FontUse) -> dict:
    """A style that uses a font, as Used by lists it: whether it sets the font, else the style it inherits it from."""
    style = book.get(use.style)
    parent = None if use.sets or style.based_on is None else book.get(style.based_on).name
    return {"style": style.id, "name": style.name, "sets": use.sets, "based_on": parent}


class DocumentFonts:
    """The server's fonts and a document's kept fonts, for one open document.

    ``catalogue`` gives the server's :class:`~claudia_fonts.Catalogue` now (``None``: a server that cannot say what it
    has); ``kept`` gives the bytes of the fonts the document keeps, by hash. Both are asked each time, as an
    administrator may add a font and a person may keep one while the document is open; the kept fonts are read once
    per file."""

    def __init__(
        self,
        catalogue: Callable[[], Any],
        kept: Callable[[], Mapping[str, bytes]],
        store: Callable[[list[bytes]], object] = lambda _files: None,
    ) -> None:
        self._catalogue = catalogue
        self._kept = kept
        self._store = store  # keeps font files in the document's file; a store that keeps none ignores them
        self._read: dict[str, FontFile | None] = {}
        self._held: dict[str, tuple[str, bytes]] = {}  # files Add font… checked, by hash: (name, bytes), oldest first

    def attach(self, document: Document) -> None:
        """Let the steps of ``document`` pin the families they first ask for (D1043)."""
        document.font_pinner = self

    # -- what is where ------------------------------------------------------------------------------------------
    def _kept_files(self) -> list[FontFile]:
        found = []
        for digest, data in self._kept().items():
            if digest not in self._read:
                self._read[digest] = self._describe(digest, data)
            font = self._read[digest]
            if font is not None:
                found.append(font)
        return found

    @staticmethod
    def _describe(digest: str, data: bytes) -> FontFile | None:
        if hashlib.sha256(data).hexdigest() != digest:
            return None
        try:
            return read_font_data(data, Path(f"{digest}.ttf"), _KEPT)
        except FontProblem:
            return None

    def _kept_of(self, family: str) -> _Files:
        wanted = family.casefold()
        return _Files(family, tuple(f for f in self._kept_files() if f.family.casefold() == wanted))

    def _server_of(self, family: str) -> _Files:
        catalogue = self._catalogue()
        return _Files(family, tuple(catalogue.fonts_of(family)) if catalogue is not None else ())

    def _here(self, family: str, pin: FontPin | None) -> tuple[_Files, _Files]:
        """The files of ``family`` here, the document's and the server's. A family pinned to files the document does not
        keep has none of the document's: its copies there (of a font moved to the server, or kept and then undone) are
        neither shown nor carried (D1058)."""
        kept = self._kept_of(family) if pin is None or pin.kept else _Files(family, ())
        return kept, self._server_of(family)

    def _data(self, font: FontFile) -> bytes:
        """The bytes of a file here: the document's own copy, else the server's."""
        kept = self._kept()
        return kept[font.sha256] if font.sha256 in kept else font.path.read_bytes()

    def _may_go(self, font: FontFile) -> bool:
        """Whether a file here may go wherever the document goes: one it keeps, or a server's that may go anywhere;
        never a font of a *This server* collection, even when the document holds a copy (D1041, D1059)."""
        return (font.sha256 in self._kept() or font.redistributable) and not self._stays_here(font.sha256)

    # -- pins -----------------------------------------------------------------------------------------------------
    def pins_for(self, families: tuple[str, ...]) -> tuple[FontPin, ...]:
        """A pin for each family that has files here: the document's own when it keeps the family, else the
        server's (:class:`~claudia_core.FontPinner`)."""
        return self._pins(families, lambda family, files: _pinned(family, files, kept=False))

    def kept_pins_for(self, families: tuple[str, ...]) -> tuple[FontPin, ...]:
        """:meth:`pins_for`, the document keeping the server's files too ("Also keep the fonts this server has",
        D1053)."""
        return self._pins(families, self._keeping)

    def _pins(
        self, families: tuple[str, ...], server_pin: Callable[[str, tuple[FontFile, ...]], FontPin]
    ) -> tuple[FontPin, ...]:
        pins = []
        for family in families:
            kept = self._kept_of(family)
            if kept.files:
                pins.append(_pinned(family, kept.files, kept=True))
                continue
            server = self._server_of(family)
            if server.files:
                pins.append(server_pin(family, server.files))
        return tuple(pins)

    def _keeping(self, family: str, files: tuple[FontFile, ...]) -> FontPin:
        """``family`` pinned to ``files``, which the document keeps (:meth:`keep`) when all of them may go where it
        goes; a pin not kept, which says why, when one is refused; a pin not kept for a font that stays on this
        server."""
        if not all(self._may_go(f) for f in files):
            return _pinned(family, files, kept=False)
        refused = next((p for p in self.keep([self._data(f) for f in files]) if p is not None), None)
        return replace(_pinned(family, files, kept=refused is None), problem=refused or "")

    def _to_keep(self, model: DocumentModel) -> list[tuple[str, tuple[FontFile, ...]]]:
        """The families "Also keep the fonts this server has" keeps, with their files: those shown *as written* from
        the server's files, as far as they may go where the document goes."""
        pins = model.font_pins
        found = []
        for need in model.requirements().fonts:
            family = need.family
            shown = self._shown(family, pins.get(family))
            if shown.status == "as-written" and all(self._may_go(f) for f in shown.files):
                found.append((family, shown.files))
        return found

    def keep_server_cost(self, model: DocumentModel) -> int:
        """How many bytes the document would keep in addition if "Also keep the fonts this server has" were on."""
        kept = self._kept()
        return sum(f.path.stat().st_size for _, files in self._to_keep(model) for f in files if f.sha256 not in kept)

    def keep_server_on_step(self, model: DocumentModel) -> Command:
        """The step that turns "Also keep the fonts this server has" on (D1053): it keeps the server's files of the
        families asked for, and pins them kept, in the same step. (Turning it off keeps nothing new:
        ``KeepServerFonts(False)``.)"""
        pins = tuple(self._keeping(family, files) for family, files in self._to_keep(model))
        return WithFontPins((KeepServerFonts(True), PinFonts(pins))) if pins else KeepServerFonts(True)

    def use_this_version(self, model: DocumentModel, family: str) -> Command:
        """Pin a family shown in *another version* to the files here (D1054): a step of its own."""
        pins = model.font_pins
        pin = pins.get(family)
        if pin is None or self._shown(family, pin).status != "other-version":
            raise Refusal("“{family}” is not shown in another version", family=family)
        (here,) = (self.kept_pins_for if pins.keep_server else self.pins_for)((pin.family,))
        return Batch((PinFonts((here,)),), f"{pin.family}: the version on this server is used")

    # -- what a family is shown with -------------------------------------------------------------------------------
    def _shown(self, family: str, pin: FontPin | None) -> _Shown:
        kept, server = self._here(family, pin)
        here = _unique((*kept.files, *server.files))
        if pin is not None and pin.hashes and pin.hashes <= kept.hashes | server.hashes:
            status = "kept" if pin.hashes <= kept.hashes else "as-written"
            return _Shown(status, tuple(f for f in here if f.sha256 in pin.hashes))
        if here:
            # the document's own copy before the server's, as a pin takes it (pins_for)
            status = "other-version" if pin is not None else "kept" if kept.files else "as-written"
            return _Shown(status, kept.files or server.files)
        catalogue = self._catalogue()
        resolution = catalogue.resolve(family) if catalogue is not None else None
        if resolution is None or resolution.provided is None or resolution.closeness != "same-widths":
            return _Shown("missing", ())
        return _Shown("stand-in", catalogue.fonts_of(resolution.provided), resolution.provided)

    def row(self, family: str, pin: FontPin | None) -> dict:
        """What ``family`` is shown with, as the Fonts… dialog lists it: `{family, status, written_with, here,
        stand_in, shown_with, problem}`. ``written_with`` is the pinned files (``null`` if none are), ``here`` the files
        there are of the family, ``stand_in`` the family shown instead when it is not here, ``shown_with`` the files the
        windows draw it with (none for a missing font), ``problem`` why the document does not keep the files its
        imported file carried (``null`` if nothing was refused, D1049)."""
        kept, server = self._here(family, pin)
        shown = self._shown(family, pin)
        return {
            "family": family,
            "status": shown.status,
            "written_with": None if pin is None else [_file_view(f) for f in pin.files],
            "here": [_file_view(f) for f in (*kept.files, *server.files)],
            "stand_in": shown.stand_in,
            "shown_with": [_file_view(f) for f in shown.files],
            "problem": pin.problem if pin is not None and pin.problem else None,
        }

    def rows(self, model: DocumentModel) -> list[dict]:
        """A row for every family the document's styles ask for, by name, with the styles that use it (``used_by``,
        :meth:`~claudia_core.StyleBook.font_usage`), whether it stays on this server (``stays_on_server``: a font of a
        *This server* collection, which the document never keeps, D1041) and, for a missing font, the font of its
        style's list that it is drawn in (``stand_in``; its widths differ)."""
        pins = model.font_pins
        book: StyleBook = model.styles  # type: ignore[attr-defined]  # every app's model has styles
        usage = book.font_usage()
        rows = []
        for need in model.requirements().fonts:
            row = self.row(need.family, pins.get(need.family))
            uses = usage.get(need.family, ())
            row["used_by"] = [_use_view(book, use) for use in uses]
            server = self._server_of(need.family).files
            row["stays_on_server"] = bool(server) and not any(self._may_go(f) for f in server)
            if row["status"] == "missing" and uses:
                row["stand_in"] = self._fallback(book, next(use.style for use in uses if use.sets))
            rows.append(row)
        return rows

    def _fallback(self, book: StyleBook, style: str) -> str | None:
        """The font a missing font is drawn in: the next family of the style's list that is here, or the font its
        generic family is shown with (D1045's stand-ins have the same widths; this one has not)."""
        catalogue = self._catalogue()
        if catalogue is None:
            return None
        here = (font for font in fall_backs(book.get(style).css["font-family"]) if catalogue.fonts_of(font))
        return next(here, None)

    def to_carry(self, document: Document) -> frozenset[str]:
        """The kept fonts a copy of ``document`` without its history carries (D1044): those the styles ask for now. A
        font nobody asks for any more is left out; the document on the server keeps it. A font that may only stay on
        this server never leaves, whatever the document holds of it (D1059)."""
        return frozenset(self._carried_hashes(document.model))

    def to_carry_with_history(self, document: Document) -> frozenset[str]:
        """:meth:`to_carry` for a copy with the history: also the fonts its checkpoints asked for, so that going back
        to one shows it as it was."""
        models = [document.materialize(checkpoint.marks) for checkpoint in document.checkpoints]
        return self.to_carry(document).union(*(self._carried_hashes(model) for model in models))

    def _carried_hashes(self, model: DocumentModel) -> set[str]:
        """The kept fonts the styles of ``model`` ask for: the files of a kept pin, or the document's own of an unpinned
        family; never a file of a *This server* collection (D1059)."""
        pins = model.font_pins
        carried: set[str] = set()
        for need in model.requirements().fonts:
            pin = pins.get(need.family)
            kept = self._here(need.family, pin)[0].hashes
            carried |= kept & pin.hashes if pin is not None else kept
        return {digest for digest in carried if not self._stays_here(digest)}

    def _stays_here(self, digest: str) -> bool:
        """Whether the file with this hash is one of this server's that may only stay on it (D1041)."""
        catalogue = self._catalogue()
        font = catalogue.by_hash(digest) if catalogue is not None else None
        return font is not None and not font.redistributable

    def carries_what_stays_here(self, files: Iterable[bytes]) -> bool:
        """Whether one of ``files`` (the fonts a kept original carries) may only stay on this server (D1059)."""
        return any(self._stays_here(hashlib.sha256(data).hexdigest()) for data in files)

    def files_of(self, hashes: Iterable[str]) -> list[bytes]:
        """The bytes of the kept fonts with these hashes (:meth:`to_carry`), for a copy that holds them itself."""
        kept = self._kept()
        return [kept[digest] for digest in sorted(hashes) if digest in kept]

    def to_embed(self, model: DocumentModel) -> list[EmbeddedFont]:
        """The kept fonts an ODF or Word export of ``model`` carries (D1044, D1048): those its styles ask for whose
        maker lets a document people edit carry them, each under the family name the styles use. A stand-in is never
        among them: it is no kept font."""
        kept = self._kept()
        wanted = self._carried_hashes(model)
        return [
            EmbeddedFont(need.family, font.style, font.weight, font.italic, kept[font.sha256])
            for need in model.requirements().fonts
            for font in self._kept_of(need.family).files
            if font.sha256 in wanted and embedding_rights(kept[font.sha256]) in _EDITABLE
        ]

    # -- keeping ----------------------------------------------------------------------------------------------------
    def keep(self, files: Sequence[bytes]) -> tuple[str | None, ...]:
        """Keep font files in the document (D1048), and say for each file why it is not kept (``None``: kept, or kept
        already). The one door for every font a document keeps: an import's and a person's."""
        kept = self._kept()
        room = self._room()
        problems: list[str | None] = []
        taken: dict[str, bytes] = {}
        for data in files:
            digest = hashlib.sha256(data).hexdigest()
            if digest in kept or digest in taken:
                problems.append(None)
                continue
            problem = _problem_of(data)
            if problem is None and len(data) > room:
                problem = "document-full"
            if problem is None:
                taken[digest], room = data, room - len(data)
            problems.append(problem)
        if taken:
            self._store(list(taken.values()))
        return tuple(problems)

    def _room(self) -> int:
        """How many bytes of fonts the document may still keep."""
        return MAX_KEPT_FONTS_BYTES - sum(len(data) for data in self._kept().values())

    # -- Add font… and Add to server… (D1056–D1058) ---------------------------------------------------------------
    def check(self, family: str, name: str, data: bytes) -> dict:
        """Add font…'s check of one file for ``family`` (D1056): `{sha256, name, size, family, style, weight, italic,
        outlines, embedding, problem}`; ``problem`` is ``None`` when the document may keep it, else why not, in
        :meth:`keep`'s words or ``other-family`` (a font of another family). Changes nothing: a font of ``family`` is
        only held a while, for the second step (:meth:`keep_step`, :meth:`to_server`)."""
        look = _look(data)
        problem = self._problem_for(family, look, data, self._room())
        digest = hashlib.sha256(data).hexdigest()
        if problem in _MAY_GO_TO_SERVER:
            self._hold(digest, name, data)
        font = look.font
        return {
            "sha256": digest,
            "name": name,
            "size": len(data),
            "family": look.family,
            "style": look.style,
            "weight": None if font is None else font.weight,
            "italic": None if font is None else font.italic,
            "outlines": None if font is None else font.outlines,
            "embedding": look.rights,
            "problem": problem,
        }

    def _problem_for(self, family: str, look: _Look, data: bytes, room: int) -> str | None:
        """Why ``data`` cannot be kept for ``family`` in a document with ``room`` bytes left, ``None`` if it can."""
        if look.family is not None and look.family.casefold() != family.casefold():
            return _OTHER_FAMILY
        if look.problem is None and hashlib.sha256(data).hexdigest() not in self._kept() and len(data) > room:
            return "document-full"
        return look.problem

    def _hold(self, digest: str, name: str, data: bytes) -> None:
        """Hold a checked file for the second step; the oldest go when more than a document may keep is held."""
        self._held.pop(digest, None)
        self._held[digest] = (name, data)
        while sum(len(held) for _, held in self._held.values()) > MAX_KEPT_FONTS_BYTES:
            del self._held[next(iter(self._held))]

    def _chosen(self, family: str, hashes: Iterable[object], allowed: frozenset[str | None]) -> list[tuple[str, bytes]]:
        """The files Add font… checked for ``family``, by hash, as (name, bytes), all of them passing the check again
        with a problem in ``allowed``; :class:`Refusal` otherwise (nothing is added in part)."""
        room, chosen = self._room(), []
        for digest in dict.fromkeys(hashes):
            if not isinstance(digest, str) or digest not in self._held:
                raise Refusal("a font file is no longer held; choose it again")
            name, data = self._held[digest]
            if self._problem_for(family, _look(data), data, room) not in allowed:
                raise Refusal("“{file}” cannot be added; check it again", file=name)
            room -= len(data)
            chosen.append((name, data))
        if not chosen:
            raise Refusal("choose a font file first")
        return chosen

    def _let_go(self, files: Iterable[tuple[str, bytes]]) -> None:
        for _, data in files:
            self._held.pop(hashlib.sha256(data).hexdigest(), None)

    def _not_here(self, model: DocumentModel, family: str) -> str:
        """``family`` as the styles name it, when it is missing or shown in a stand-in: what Add font… is for."""
        pins = model.font_pins
        for need in model.requirements().fonts:
            same = need.family.casefold() == family.casefold()
            if same and self._shown(need.family, pins.get(need.family)).status in ("stand-in", "missing"):
                return need.family
        raise Refusal("“{family}” is not missing here; Add font… is for a font that is not here", family=family)

    def keep_step(self, model: DocumentModel, family: str, hashes: Iterable[object]) -> Command:
        """Add font… ▸ Only to this document (D1056): keep the checked files in the document, and the step that pins
        the family to every file of it the document keeps (:class:`~claudia_core.KeepFont`). Nothing is kept unless
        all of them may be."""
        family = self._not_here(model, family)
        chosen = self._chosen(family, hashes, _MAY_BE_KEPT)
        if any(problem is not None for problem in self.keep([data for _, data in chosen])):
            raise Refusal("“{family}” cannot be kept in the document; check the files again", family=family)
        self._let_go(chosen)
        return KeepFont(_pinned(family, self._kept_of(family).files, kept=True))

    def checked_to_server(
        self, model: DocumentModel, family: str, hashes: Iterable[object]
    ) -> tuple[str, list[tuple[str, bytes]]]:
        """The family, as the document names it, and its files (name, bytes) to add to the server: the files Add font…
        checked (``hashes``, D1057)."""
        family = self._not_here(model, family)
        return family, self._chosen(family, hashes, _MAY_GO_TO_SERVER)

    def kept_to_server(self, model: DocumentModel, family: str) -> tuple[str, list[tuple[str, bytes]]]:
        """The family, as the document names it, and the files the document keeps of it (name, bytes) to add to the
        server (Add to server…, D1058)."""
        pin = model.font_pins.get(family)
        if pin is None or self._shown(pin.family, pin).status != "kept":
            raise Refusal("“{family}” is not kept in this document", family=family)
        kept, files = self._kept(), {f.sha256: f for f in self._kept_files()}
        return pin.family, [(_file_name(files[digest]), kept[digest]) for digest in sorted(pin.hashes)]

    def on_server_step(self, family: str, server: str, given: Iterable[tuple[str, bytes]]) -> Command:
        """After ``given`` went to the server: the step that pins ``family`` to the server's files, not kept, whose
        history line says where it went ("Segoe UI was added to Studio server"); the author is the person, never the
        administrator who signed in (D1057)."""
        self._let_go(given)
        files = self._server_of(family).files
        if not files:
            raise Refusal("“{family}” is not on this server", family=family)
        return Batch((PinFonts((_pinned(family, files, kept=False),)),), f"{family} was added to {server}")

    def keep_carried(self, state: dict, fonts: Iterable[EmbeddedFont]) -> dict:
        """Keep the fonts an imported file carries, but not those of a family the server has (it is shown *as
        written* from the server's files), and give ``state`` (what the import loads) with a pin for each family none
        of whose files could be kept: a pin to the files it came with that says why (D1049), so Fonts… can tell."""
        catalogue = self._catalogue()
        wanted = [f for f in fonts if catalogue is None or not catalogue.fonts_of(f.family)]
        whole = [f for f in wanted if not f.subsetted]
        kept_problems = iter(self.keep([f.data for f in whole]))
        problems = [_SUBSETTED if f.subsetted else next(kept_problems) for f in wanted]
        kept_families = {f.family.casefold() for f, problem in zip(wanted, problems, strict=True) if problem is None}
        refused: dict[str, list[tuple[EmbeddedFont, str]]] = {}
        for font, problem in zip(wanted, problems, strict=True):
            if problem is not None and font.family.casefold() not in kept_families:
                refused.setdefault(font.family, []).append((font, problem))
        if not refused:
            return state
        pins = FontPins.from_state(state)
        for family, files in refused.items():
            pinned = tuple(
                PinnedFile(hashlib.sha256(f.data).hexdigest(), f.style, f.weight, f.italic) for f, _ in files
            )
            pins.set(FontPin(family, pinned, problem=files[0][1]))
        return {**state, **pins.state()}

    def font_file(self, model: DocumentModel, sha256: str) -> tuple[FontFile, bytes] | None:
        """The file with hash ``sha256`` and its bytes, if ``model`` pins it or is shown with it here (D1045), and it is
        here intact; ``None`` otherwise."""
        pins = model.font_pins
        wanted = {h for pin in pins for h in pin.hashes}
        for need in model.requirements().fonts:
            family = need.family
            wanted |= {f.sha256 for f in self._shown(family, pins.get(family)).files}
        if sha256 not in wanted:
            return None
        kept = {f.sha256: f for f in self._kept_files()}
        catalogue = self._catalogue()
        font = kept.get(sha256) or (catalogue.by_hash(sha256) if catalogue is not None else None)
        if font is None:
            return None
        data = self._data(font)
        return (font, data) if hashlib.sha256(data).hexdigest() == sha256 else None

    @property
    def checked(self) -> bool:
        """Whether the server can say which fonts it has."""
        return self._catalogue() is not None


#: A font the file carried only the letters of (Word's ``w:subsetted``): new words would fall back to another font, so
#: it is never kept (the owner's decision of 2026-11-30, D1049).
_SUBSETTED = "subsetted"
#: A file Add font… was given for one family that is a font of another (D1056).
_OTHER_FAMILY = "other-family"
#: What a file may have against it and still be kept in the document, or given to the server: a font this document has
#: no more room for may still go to the server (D1057).
_MAY_BE_KEPT: frozenset[str | None] = frozenset({None})
_MAY_GO_TO_SERVER: frozenset[str | None] = frozenset({None, "document-full"})


@dataclass(frozen=True)
class _Look:
    """What a font file is, as far as it can be read, and why a document may not keep it (``None``: it may)."""

    font: FontFile | None
    family: str | None
    style: str | None
    rights: str | None
    problem: str | None


def _look(data: bytes) -> _Look:
    """Read a font file a document is given (D1048). The size comes first: a file that is too large is not read."""
    if len(data) > MAX_KEPT_FONT_BYTES:
        return _Look(None, None, None, None, "too-large")
    try:
        font = read_font_data(data, Path("kept.ttf"), _KEPT)
    except FontProblem as problem:
        if problem.code == "forbids-embedding":
            return _Look(None, problem.family, problem.style, "restricted", "forbids-embedding")
        return _Look(None, None, None, None, "unreadable")
    rights = embedding_rights(data)
    return _Look(font, font.family, font.style, rights, None if rights in _EDITABLE else "preview-and-print")


def _problem_of(data: bytes) -> str | None:
    """Why a font file may not be kept in a document (D1048), ``None`` if it may."""
    return _look(data).problem


def _file_name(font: FontFile) -> str:
    """A name for a file the document keeps, as the server's folder gets it: "Segoe UI Bold.ttf"."""
    return f"{font.family} {font.style}{'.otf' if font.outlines == 'cff' else '.ttf'}"


def _font_bytes(value: Any, limits: Limits) -> bytes:
    """base64 text of a font file"""
    if not isinstance(value, str):
        raise ValueError("must be base64 text")
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, TypeError):
        raise ValueError("must be valid base64 text") from None


def add_fonts_in_document_methods(table: MethodTable) -> None:
    """Add the methods of a document's fonts to an app's method table: the Fonts… dialog's list and its steps, Add
    font… and Add to server…, and the files the windows draw with."""
    table.kind("font")(_font_bytes)

    @table.method("fonts_in_document")
    def fonts_in_document(ctx: Context) -> dict:
        """Every font the document's styles ask for and what it is shown with here: `{checked, fonts, keep_server}`,
        `fonts` a list of `{family, status, written_with, here, stand_in, shown_with, problem, used_by,
        stays_on_server}`. `status` is `as-written` (the files it was written with are here), `kept` (the document
        holds them itself), `other-version` (the family is here, other files), `stand-in` (not here, `stand_in` has its
        widths) or `missing` (`stand_in` is then the font of the style's list it is drawn in, whose widths differ, or
        `null`). `written_with`, `here` and `shown_with` (the files the windows draw the family with: its own, or its
        stand-in's) list files as `{sha256, style, weight, italic}`. `problem` says why the document does not keep the
        font its imported file carried, or the server's file it was asked to keep: `unreadable`, `forbids-embedding`,
        `preview-and-print` (its maker allows only showing and printing), `subsetted` (the file carried only the letters
        it used), `too-large` (over 8 MB) or `document-full` (over 24 MB in all); `null` otherwise. `used_by` lists
        every style that resolves to the family, hidden ones too, as `{style, name, sets, based_on}`: `sets` when the
        style names the font itself, else `based_on` names the style it inherits from. `stays_on_server` is true for a
        font of a *This server* collection, which the document never keeps. `came_with` names the file the document was
        imported from for a kept font that file carried, `null` otherwise. `keep_server` is `{on, cost}`: whether the
        document also keeps the fonts this server has, and how many bytes turning it on would add. `checked` is false
        for a server that cannot say what it has (nothing is listed then). A read for anybody, a viewer too; it changes
        nothing."""
        fonts = ctx.document_fonts()
        if fonts is None or not fonts.checked:
            return {"checked": False, "fonts": [], "keep_server": {"on": False, "cost": 0}}
        model = ctx.document.model
        keep = {"on": model.font_pins.keep_server, "cost": fonts.keep_server_cost(model)}
        return {"checked": True, "fonts": _with_came_with(ctx, fonts.rows(model)), "keep_server": keep}

    @table.method("replace_font", "family:str by:str base:revision?", write=True)
    def replace_font(ctx: Context, family: str, by: str, base) -> dict:
        """Replace… (D1052): every style that sets `family` asks for `by` instead; styles based on them follow. Only the
        first family of a style's list changes. One step, undone as one, whose history line counts the styles
        ("Segoe UI replaced by Inter in 1 style"); `by` may be a font that is not here. `command_error` when no style
        sets `family`, or `by` is no font name."""
        return _apply(ctx, plan_replace_font(_book(ctx), family, by), base)

    @table.method("use_this_version", "family:str base:revision?", write=True)
    def use_this_version(ctx: Context, family: str, base) -> dict:
        """Use this version (D1054): pin a family shown in another version to the files here, as a step of its own.
        `command_error` for a family that is not shown in another version."""
        return _apply(ctx, _fonts(ctx).use_this_version(ctx.document.model, family), base)

    @table.method("keep_server_fonts", "on:bool base:revision?", write=True)
    def keep_server_fonts(ctx: Context, on: bool, base) -> dict:
        """Also keep the fonts this server has (D1053), on or off: a step in the history, so it says who. Turning it on
        keeps the server's files of the fonts shown as written in the document (never those of a *This server*
        collection) and pins them kept, and keeps those of every font a later step first asks for; turning it off keeps
        nothing new. Nothing happens when it is already so."""
        if ctx.document.model.font_pins.keep_server == on:
            revision = ctx.document.revision
            return {"revision": None if revision is None else revision.to_data()}
        step = _fonts(ctx).keep_server_on_step(ctx.document.model) if on else KeepServerFonts(False)
        return _apply(ctx, step, base)

    @table.method("check_font_file", "family:str name:str data:font", write=True)
    def check_font_file(ctx: Context, family: str, name: str, data: bytes) -> dict:
        """Add font…, first step (D1056): what the font file `data` (base64, as its own `name` calls it) is, and whether
        the document may keep it for `family`. Returns `{sha256, name, size, family, style, weight, italic, outlines,
        embedding, problem}`: `embedding` what its maker allows (`installable`, `editable`, `preview-and-print`,
        `restricted`), `problem` `null` or why not: `other-family` (a font of another family, `family` says which),
        `unreadable`, `forbids-embedding`, `preview-and-print`, `too-large` (over 8 MB) or `document-full` (the
        document would keep more than 24 MB; it may still go to the server). Changes nothing; a file of the family is
        held a while for `add_font` or `add_font_to_server`, by its `sha256`. Editors and owners."""
        return _fonts(ctx).check(family, name, data)

    @table.method("add_font", "family:str files:list base:revision?", write=True)
    def add_font(ctx: Context, family: str, files: list, base) -> dict:
        """Add font… ▸ Only to this document (D1056): keep the files `check_font_file` checked (`files`, their
        `sha256`) in the document and pin `family` to them, as a step of its own ("Segoe UI: kept in this document").
        Only for a family that is missing or shown in a stand-in; nothing is kept unless every file may be
        (`command_error` otherwise, and for a file that is no longer held)."""
        return _apply(ctx, _fonts(ctx).keep_step(ctx.document.model, family, files), base)

    @table.method(
        "add_font_to_server", "family:str admin:str server:str licence:str files:list? base:revision?", write=True
    )
    def add_font_to_server(
        ctx: Context, family: str, admin: str, server: str, licence: str, files: list | None, base
    ) -> dict:
        """Add font… ▸ Add to <server>, and Add to server… on a kept font (D1057, D1058). `admin` is the token of an
        administrator's sign-in to this server's settings (D153): without a valid one the answer is `unauthorized` and
        nothing changes, whoever asks (a name in a document is never an administrator, D151). The files
        `check_font_file` checked (`files`), or with no `files` the files the document keeps of `family`, go to the
        server as a collection for its own people only (*This server*) with `licence` in words, and the document pins
        `family` to the server's files, not kept, in a step whose history line names the person and `server` ("Segoe
        UI was added to Studio server"). The server's side is not undone with the step. `command_error` for a family
        Add font… is not for, a font that is not kept, or fonts the server cannot take."""
        adder = ctx.server_fonts()
        if adder is None:
            raise RequestError("command_error", msg("this server takes no fonts from a document"))
        signed_in = adder.administrator(admin)
        if signed_in is None:
            raise RequestError("unauthorized", msg("sign in as an administrator first"))
        if not server.strip():
            raise RequestError("bad_request", msg("server: the name of the server is missing"))
        fonts = _fonts(ctx)
        model = ctx.document.model
        family, given = (
            fonts.kept_to_server(model, family) if files is None else fonts.checked_to_server(model, family, files)
        )
        try:
            adder.add(given, family=family, licence=licence, admin=signed_in)
        except AddRefused as exc:
            raise RequestError("command_error", message_of(exc)) from exc
        return _apply(ctx, fonts.on_server_step(family, server.strip(), given), base)

    @table.method("font_file", "sha256:str")
    def font_file(ctx: Context, sha256: str) -> dict:
        """A font file the document's windows draw with (D1045): one the document pins, or one a family it asks for is
        shown with here (`shown_with` of `fonts_in_document`), from the fonts it keeps or from the server's. Returns
        `{sha256, family, style, weight, italic, axes, outlines, data}`, `data` the file as base64, `axes` its variation
        axes (`{tag, min, default, max}`), `outlines` `truetype` or `cff`. `not_found` for any other hash. A read for
        anybody, a viewer too; it changes nothing."""
        fonts = ctx.document_fonts()
        found = None
        if fonts is not None and _HASH.fullmatch(sha256):
            found = fonts.font_file(ctx.document.model, sha256)
        if found is None:
            raise RequestError("not_found", msg("this document has no such font file"))
        font, data = found
        return {
            **_file_view(font),
            "family": font.family,
            "axes": [axis.to_data() for axis in font.axes],
            "outlines": font.outlines,
            "data": base64.b64encode(data).decode("ascii"),
        }


def _with_came_with(ctx: Context, rows: list[dict]) -> list[dict]:
    """``rows`` with ``came_with``: the name of the file the document was imported from, for a kept font that file
    carried (the import pinned it kept, to the same files), so that Add to server… can say where it came from."""
    imported = import_of(ctx.document.log, ctx.document.branch)
    carried = FontPins.from_state(imported.state) if imported is not None else FontPins()
    for row in rows:
        pin = carried.get(row["family"])
        pinned = {f["sha256"] for f in row["written_with"] or ()}
        came = row["status"] == "kept" and pin is not None and pin.kept and pin.hashes == pinned
        row["came_with"] = imported.name if came and imported is not None else None
    return rows


def _fonts(ctx: Context) -> DocumentFonts:
    fonts = ctx.document_fonts()
    if fonts is None or not fonts.checked:
        raise RequestError("command_error", msg("this server cannot say which fonts it has"))
    return fonts


def _book(ctx: Context) -> StyleBook:
    book = getattr(ctx.document.model, "styles", None)
    if not isinstance(book, StyleBook):
        raise RequestError("bad_request", msg("this document has no styles"))
    return book


def _apply(ctx: Context, command: Command, base) -> dict:
    applied = ctx.document.execute(command, author=ctx.user, base=base)
    return {"revision": applied.revision.to_data()}
