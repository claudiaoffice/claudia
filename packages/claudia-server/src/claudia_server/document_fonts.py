"""The fonts of one open document (E3.13 slices g, h and i; D1042, D1043, D1044, D1045): what it asks for, which files
it was written with, whether it is shown with them here, and the files its windows draw with.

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
"""

from __future__ import annotations

import base64
import hashlib
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from claudia_core import Document, DocumentModel, FontPin, FontPins, PinnedFile
from claudia_fonts import FontFile, FontProblem, read_font_data
from claudia_fonts.collection import CollectionRecord

from .i18n import msg
from .protocol import Context, MethodTable, RequestError

#: Where a font a document keeps comes from, for :func:`claudia_fonts.read_font_data`: the document, and nowhere else.
_KEPT = CollectionRecord("This document", "", redistributable=False)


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


class DocumentFonts:
    """The server's fonts and a document's kept fonts, for one open document.

    ``catalogue`` gives the server's :class:`~claudia_fonts.Catalogue` now (``None``: a server that cannot say what it
    has); ``kept`` gives the bytes of the fonts the document keeps, by hash. Both are asked each time, as an
    administrator may add a font and a person may keep one while the document is open; the kept fonts are read once
    per file."""

    def __init__(self, catalogue: Callable[[], Any], kept: Callable[[], Mapping[str, bytes]]) -> None:
        self._catalogue = catalogue
        self._kept = kept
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
    def _shown(self, family: str, pin: FontPin | None, kept: _Files, server: _Files) -> _Shown:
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
        stand_in, shown_with}`. ``written_with`` is the pinned files (``null`` if none are), ``here`` the files there
        are of the family, ``stand_in`` the family shown instead when it is not here, ``shown_with`` the files the
        windows draw it with (none for a missing font)."""
        kept, server = self._kept_of(family), self._server_of(family)
        shown = self._shown(family, pin, kept, server)
        return {
            "family": family,
            "status": shown.status,
            "written_with": None if pin is None else [_file_view(f) for f in pin.files],
            "here": [_file_view(f) for f in (*kept.files, *server.files)],
            "stand_in": shown.stand_in,
            "shown_with": [_file_view(f) for f in shown.files],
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
        carried: set[str] = set()
        for model in models:
            pins = getattr(model, "font_pins", FontPins())
            for need in model.requirements().fonts:
                pin = pins.get(need.family)
                carried |= pin.hashes if pin is not None else self._kept_of(need.family).hashes
        return frozenset(carried)

    def font_file(self, model: DocumentModel, sha256: str) -> tuple[FontFile, bytes] | None:
        """The file with hash ``sha256`` and its bytes, if ``model`` pins it or is shown with it here (D1045), and it is
        here intact; ``None`` otherwise."""
        pins = getattr(model, "font_pins", FontPins())
        wanted = {h for pin in pins for h in pin.hashes}
        for need in model.requirements().fonts:
            family = need.family
            shown = self._shown(family, pins.get(family), self._kept_of(family), self._server_of(family))
            wanted |= {f.sha256 for f in shown.files}
        if sha256 not in wanted:
            return None
        kept = {f.sha256: f for f in self._kept_files()}
        if sha256 in kept:
            return kept[sha256], self._kept()[sha256]
        catalogue = self._catalogue()
        font = catalogue.by_hash(sha256) if catalogue is not None else None
        if font is None:
            return None
        data = font.path.read_bytes()
        return (font, data) if hashlib.sha256(data).hexdigest() == sha256 else None

    @property
    def checked(self) -> bool:
        """Whether the server can say which fonts it has."""
        return self._catalogue() is not None


def add_fonts_in_document_methods(table: MethodTable) -> None:
    """Add the methods of a document's fonts to an app's method table: the Fonts… dialog's list, and the files the
    windows draw with."""

    @table.method("fonts_in_document")
    def fonts_in_document(ctx: Context) -> dict:
        """Every font the document's styles ask for and what it is shown with here: `{checked, fonts}`, `fonts` a list
        of `{family, status, written_with, here, stand_in, shown_with}`. `status` is `as-written` (the files it was
        written with are here), `kept` (the document holds them itself), `other-version` (the family is here, other
        files), `stand-in` (not here, `stand_in` has its widths) or `missing`. `written_with`, `here` and
        `shown_with` (the files the windows draw the family with: its own, or its stand-in's) list files as
        `{sha256, style, weight, italic}`. `checked` is false for a server that cannot say what it has (nothing is
        listed then). A read for anybody, a viewer too; it changes nothing."""
        fonts = ctx.document_fonts()
        if fonts is None or not fonts.checked:
            return {"checked": False, "fonts": []}
        return {"checked": True, "fonts": fonts.rows(ctx.document.model)}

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
