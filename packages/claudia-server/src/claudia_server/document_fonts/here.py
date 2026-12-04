"""What is where for one document, at one look: the server's fonts and those the document keeps, and so what a family
is shown with (D1042, D1045, D1058, D1059)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from claudia_core import FontPin, PinnedFile
from claudia_fonts import Catalogue, FontFile, linked_families

from .words import FontStatus


@dataclass(frozen=True)
class Files:
    """The files of one family that are somewhere: on the server or in the document."""

    family: str
    files: tuple[FontFile, ...]

    @property
    def hashes(self) -> frozenset[str]:
        return frozenset(f.sha256 for f in self.files)


@dataclass(frozen=True)
class Shown:
    """What a family is shown with here: its status word, the files drawn, and the family of a stand-in."""

    status: FontStatus
    files: tuple[FontFile, ...]
    stand_in: str | None = None


def pinned(family: str, files: tuple[FontFile, ...], *, kept: bool) -> FontPin:
    """``family`` pinned to ``files``; ``kept`` when the document holds them."""
    return FontPin(family, tuple(PinnedFile(f.sha256, f.style, f.weight, f.italic) for f in files), kept)


def file_view(font: FontFile | PinnedFile) -> dict:
    """A file as the rows list it: `{sha256, style, weight, italic}`."""
    return {"sha256": font.sha256, "style": font.style, "weight": font.weight, "italic": font.italic}


def _unique(files: tuple[FontFile, ...]) -> tuple[FontFile, ...]:
    """``files`` without a second copy of the same file (the first one stays)."""
    seen: dict[str, FontFile] = {}
    for font in files:
        seen.setdefault(font.sha256, font)
    return tuple(seen.values())


class Here:
    """The server's catalogue (``None``: a server that cannot say what it has) and the fonts the document keeps (their
    bytes by hash, and the files read from them), as they are at one moment. A request looks once: everything it asks
    of the fonts is answered from the same look, the document's files sorted by family once."""

    def __init__(self, catalogue: Catalogue | None, kept: Mapping[str, bytes], kept_files: Iterable[FontFile]):
        self.catalogue = catalogue
        self.kept = kept
        self.kept_files = {font.sha256: font for font in kept_files}
        self._kept_by_family: dict[str, list[FontFile]] = {}
        for font in self.kept_files.values():
            self._kept_by_family.setdefault(font.family.casefold(), []).append(font)

    def kept_of(self, family: str) -> Files:
        """The document's own files of ``family``."""
        return Files(family, tuple(self._kept_by_family.get(family.casefold(), ())))

    def server_of(self, family: str) -> Files:
        """The server's files of ``family``: of the family of that name, else, for a name Word links to one style of a
        family ("Open Sans Light"), of the family it names (D1800)."""
        if self.catalogue is None:
            return Files(family, ())
        catalogue = self.catalogue
        return Files(family, next((fs for name in linked_families(family) if (fs := catalogue.fonts_of(name))), ()))

    def of(self, family: str, pin: FontPin | None) -> tuple[Files, Files]:
        """The files of ``family`` here, the document's and the server's. A family pinned to files the document does
        not keep has none of the document's: its copies there (of a font moved to the server, or kept and then undone)
        are neither shown nor carried (D1058)."""
        kept = self.kept_of(family) if pin is None or pin.kept else Files(family, ())
        return kept, self.server_of(family)

    def data(self, font: FontFile) -> bytes:
        """The bytes of a file here: the document's own copy, else the server's."""
        return self.kept[font.sha256] if font.sha256 in self.kept else font.path.read_bytes()

    def staying(self) -> frozenset[str]:
        """The hashes of the server's files that may only stay on it (D1041)."""
        fonts = self.catalogue.fonts() if self.catalogue is not None else ()
        return frozenset(font.sha256 for font in fonts if not font.redistributable)

    def stays_here(self, digest: str) -> bool:
        """Whether the file with this hash is one of this server's that may only stay on it (D1041)."""
        font = self.catalogue.by_hash(digest) if self.catalogue is not None else None
        return font is not None and not font.redistributable

    def may_go(self, font: FontFile) -> bool:
        """Whether a file here may go wherever the document goes: one it keeps, or a server's that may go anywhere;
        never a font of a *This server* collection, even when the document holds a copy (D1041, D1059)."""
        return (font.sha256 in self.kept or font.redistributable) and not self.stays_here(font.sha256)

    def shown(self, family: str, pin: FontPin | None) -> Shown:
        """What ``family``, pinned with ``pin``, is shown with here."""
        kept, server = self.of(family, pin)
        here = _unique((*kept.files, *server.files))
        if pin is not None and pin.hashes and pin.hashes <= kept.hashes | server.hashes:
            status = FontStatus.KEPT if pin.hashes <= kept.hashes else FontStatus.AS_WRITTEN
            return Shown(status, tuple(f for f in here if f.sha256 in pin.hashes))
        if here:
            # the document's own copy before the server's, as a pin takes it (DocumentFonts.pins_for)
            if pin is not None:
                status = FontStatus.OTHER_VERSION
            else:
                status = FontStatus.KEPT if kept.files else FontStatus.AS_WRITTEN
            return Shown(status, kept.files or server.files)
        resolution = self.catalogue.resolve(family) if self.catalogue is not None else None
        if resolution is None or resolution.provided is None or resolution.closeness != "same-widths":
            return Shown(FontStatus.MISSING, ())
        return Shown(FontStatus.STAND_IN, self.server_of(resolution.provided).files, resolution.provided)
