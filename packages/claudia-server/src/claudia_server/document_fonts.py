"""The fonts of one open document (E3.13 slices g, i and j; D1042, D1043, D1044, D1048, D1049): what it asks for,
which files it was written with, whether it is shown with them here, and which fonts it may keep.

The server holds fonts; a document keeps only those the server lacks, or that a person asks it to keep. Both come
together here, for one document: the server's catalogue and the fonts the document keeps (read from its file). From
them this module gives the document its pins (the step that first asks for a family records its files, D1043) and says
for every family the styles ask for what it is shown with, in one of five words:

``as-written``    the files it was written with are here (or it was never pinned and the server has the family)
``kept``          the document holds those files itself
``other-version`` the family is here, other files than those it was written with
``stand-in``      not here; a font with the same widths is shown, so lines and pages break the same
``missing``       not here, nothing with its widths either

A font comes into a document through one door, :meth:`DocumentFonts.keep`, which checks it against what may be kept
(D1048) and says for each file it refuses why: ``unreadable`` (no font, or a damaged one), ``forbids-embedding``,
``preview-and-print`` (its maker allows a document only to be shown and printed with it, not edited),
``too-large`` (over :data:`~claudia_core.MAX_KEPT_FONT_BYTES`) or ``document-full`` (the document would keep more than
:data:`~claudia_core.MAX_KEPT_FONTS_BYTES` in all). An import keeps the fonts its file carries this way, but not those
of a family the server has (:meth:`DocumentFonts.keep_carried`).
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from claudia_core import (
    MAX_KEPT_FONT_BYTES,
    MAX_KEPT_FONTS_BYTES,
    Document,
    DocumentModel,
    FontPin,
    FontPins,
    PinnedFile,
)
from claudia_fonts import FontFile, FontProblem, embedding_rights, read_font_data
from claudia_fonts.collection import CollectionRecord
from claudia_opc_io import EmbeddedFont

from .protocol import Context, MethodTable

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


def _file_view(font: FontFile | PinnedFile) -> dict:
    return {"sha256": font.sha256, "style": font.style, "weight": font.weight, "italic": font.italic}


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

    def attach(self, document: Document) -> None:
        """Let the steps of ``document`` pin the families they first ask for (D1043)."""
        document.font_pinner = self.pins_for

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

    # -- pins -----------------------------------------------------------------------------------------------------
    def pins_for(self, families: tuple[str, ...]) -> tuple[FontPin, ...]:
        """A pin for each family that has files here: the document's own when it keeps the family, else the
        server's."""
        pins = []
        for family in families:
            kept = self._kept_of(family)
            if kept.files:
                pins.append(_pinned(family, kept.files, kept=True))
                continue
            server = self._server_of(family)
            if server.files:
                pins.append(_pinned(family, server.files, kept=False))
        return tuple(pins)

    # -- what a family is shown with -------------------------------------------------------------------------------
    def row(self, family: str, pin: FontPin | None) -> dict:
        """What ``family`` is shown with, as the Fonts… dialog lists it: `{family, status, written_with, here,
        stand_in, problem}`. ``written_with`` is the pinned files (``null`` if none are), ``here`` the files there are
        of the family, ``stand_in`` the family shown instead when it is not here, ``problem`` why the document does not
        keep the files its imported file carried (``null`` if nothing was refused, D1049)."""
        kept, server = self._kept_of(family), self._server_of(family)
        here = kept.hashes | server.hashes
        status: str | None = None
        if pin is not None and pin.hashes and pin.hashes <= here:
            status = "kept" if pin.hashes <= kept.hashes else "as-written"
        elif pin is not None and here:
            status = "other-version"
        elif pin is None and kept.files:
            status = "kept"
        elif pin is None and server.files:
            status = "as-written"
        stand_in = None
        if status is None:
            catalogue = self._catalogue()
            resolution = catalogue.resolve(family) if catalogue is not None else None
            stand_in = resolution.provided if resolution is not None else None
            status = "stand-in" if resolution is not None and resolution.closeness == "same-widths" else "missing"
        return {
            "family": family,
            "status": status,
            "written_with": None if pin is None else [_file_view(f) for f in pin.files],
            "here": [_file_view(f) for f in (*kept.files, *server.files)],
            "stand_in": stand_in,
            "problem": pin.problem if pin is not None and pin.problem else None,
        }

    def rows(self, model: DocumentModel) -> list[dict]:
        """A row for every family the document's styles ask for, by name."""
        pins = getattr(model, "font_pins", FontPins())
        return [self.row(need.family, pins.get(need.family)) for need in model.requirements().fonts]

    def to_carry(self, document: Document, *, with_history: bool) -> frozenset[str]:
        """The kept fonts a copy of ``document`` carries (D1044): those the styles ask for now and, for a copy with the
        history, those its checkpoints asked for, so that going back to one shows it as it was. A font nobody asks for
        any more is left out; the document on the server keeps it."""
        models = [document.model]
        if with_history:
            models += [document.materialize(checkpoint.marks) for checkpoint in document.checkpoints]
        return frozenset().union(*(self._carried_hashes(model) for model in models))

    def _carried_hashes(self, model: DocumentModel) -> set[str]:
        """The kept fonts the styles of ``model`` ask for: the pinned files, or the document's own of an unpinned
        family."""
        pins = getattr(model, "font_pins", FontPins())
        carried: set[str] = set()
        for need in model.requirements().fonts:
            pin = pins.get(need.family)
            carried |= pin.hashes if pin is not None else self._kept_of(need.family).hashes
        return carried

    def files_to_carry(self, document: Document, *, with_history: bool) -> list[bytes]:
        """The bytes of the kept fonts a copy carries (:meth:`to_carry`), for a copy that holds them itself."""
        kept = self._kept()
        return [kept[digest] for digest in sorted(self.to_carry(document, with_history=with_history)) if digest in kept]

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
        room = MAX_KEPT_FONTS_BYTES - sum(len(data) for data in kept.values())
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

    def keep_carried(self, state: dict, fonts: Iterable[EmbeddedFont]) -> dict:
        """Keep the fonts an imported file carries, but not those of a family the server has (it is shown *as
        written* from the server's files), and give ``state`` (what the import loads) with a pin for each family none
        of whose files could be kept: a pin to the files it came with that says why (D1049), so Fonts… can tell."""
        catalogue = self._catalogue()
        wanted = [f for f in fonts if catalogue is None or not catalogue.fonts_of(f.family)]
        problems = self.keep([f.data for f in wanted])
        kept_families = {f.family.casefold() for f, problem in zip(wanted, problems, strict=True) if problem is None}
        refused: dict[str, list[tuple[EmbeddedFont, str]]] = {}
        for font, problem in zip(wanted, problems, strict=True):
            if problem is not None and font.family.casefold() not in kept_families:
                refused.setdefault(font.family, []).append((font, problem))
        if not refused:
            return state
        pins = FontPins.from_data(state.get("font_pins", ()))
        for family, files in refused.items():
            pinned = tuple(
                PinnedFile(hashlib.sha256(f.data).hexdigest(), f.style, f.weight, f.italic) for f, _ in files
            )
            pins.set(FontPin(family, pinned, problem=files[0][1]))
        return {**state, **pins.state()}

    @property
    def checked(self) -> bool:
        """Whether the server can say which fonts it has."""
        return self._catalogue() is not None


def _problem_of(data: bytes) -> str | None:
    """Why a font file may not be kept in a document (D1048), ``None`` if it may. The size comes first: a file that is
    too large is not read."""
    if len(data) > MAX_KEPT_FONT_BYTES:
        return "too-large"
    try:
        read_font_data(data, Path("kept.ttf"), _KEPT)
    except FontProblem as problem:
        return "forbids-embedding" if problem.code == "forbids-embedding" else "unreadable"
    return None if embedding_rights(data) in _EDITABLE else "preview-and-print"


def add_fonts_in_document_methods(table: MethodTable) -> None:
    """Add the methods of the Fonts… dialog to an app's method table."""

    @table.method("fonts_in_document")
    def fonts_in_document(ctx: Context) -> dict:
        """Every font the document's styles ask for and what it is shown with here: `{checked, fonts}`, `fonts` a list
        of `{family, status, written_with, here, stand_in, problem}`. `status` is `as-written` (the files it was
        written with are here), `kept` (the document holds them itself), `other-version` (the family is here, other
        files), `stand-in` (not here, `stand_in` has its widths) or `missing`. `written_with` and `here` list files as
        `{sha256, style, weight, italic}`. `problem` says why the document does not keep the font its imported file
        carried: `unreadable`, `forbids-embedding`, `preview-and-print` (its maker allows only showing and printing),
        `too-large` (over 8 MB) or `document-full` (over 24 MB in all); `null` otherwise. `checked` is false for a
        server that cannot say what it has (nothing is listed then). A read for anybody, a viewer too; it changes
        nothing."""
        fonts = ctx.document_fonts()
        if fonts is None or not fonts.checked:
            return {"checked": False, "fonts": []}
        return {"checked": True, "fonts": fonts.rows(ctx.document.model)}
