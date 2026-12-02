"""Web fonts: WOFF2 files made from the font files, named by hash, and the CSS that points at them (E3.3).

The files are never fetched from anywhere else: a client gets its fonts from the server it works with, so a document
looks the same offline and nothing about a person's documents leaks to a font CDN (D26).
"""

from __future__ import annotations

import hashlib
import io
import re
from collections.abc import Callable
from pathlib import Path

from fontTools.ttLib import TTFont

from claudia_file_writer import write_once

from .catalogue import Catalogue
from .font import FontFile

_HASH = re.compile(r"[0-9a-f]{64}")


class NotServable(Exception):
    """A font that may not be handed to a client, or cannot be, and why."""


def _quote(text: str) -> str:
    """A CSS string: quotes, backslashes and line breaks cannot end it early."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\a ").replace("\r", "\\d ")
    return f'"{escaped}"'


def to_woff2(data: bytes) -> bytes:
    """The font file ``data`` as WOFF2: seconds for an ordinary font (2.4 s for DejaVu Sans, PERF-09)."""
    font = TTFont(io.BytesIO(data))
    font.flavor = "woff2"
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


class WebFontCache:
    """Folder of ``<sha256>.woff2`` files, made on first use and kept. The name is the hash of the font file, so
    a file can be cached by browsers for ever: other bytes would have another name."""

    def __init__(self, directory: str | Path, *, compress: Callable[[bytes], bytes] = to_woff2) -> None:
        """``compress`` makes a WOFF2 file of a font file (a test gives a slow one, CODE-106)."""
        self._directory = Path(directory)
        self._compress = compress

    def get(self, font: FontFile, *, local: bool = False) -> Path:
        """The WOFF2 file of ``font``, made now if it does not exist yet. ``local``: it is for one of the server's own
        people, who may have the fonts for this server only too (D1041).

        :class:`NotServable` if the font's collection does not allow handing it out (to anybody, or without
        ``local``), or if the file on disk is no longer the one the catalogue read."""
        if not (font.redistributable or local):
            raise NotServable(f"{font.family} {font.style} ({font.collection}) may not be handed out to clients")
        target = self._directory / f"{font.sha256}.woff2"
        if target.is_file():
            return target
        data = font.path.read_bytes()
        if hashlib.sha256(data).hexdigest() != font.sha256:
            raise NotServable(f"{font.path.name} changed since the catalogue was made; load the catalogue again")
        self._directory.mkdir(parents=True, exist_ok=True)
        # Another request may make the same file at once, and on Windows the first one's may be being sent: the name is
        # the hash, so whichever is there is right (CODE-34).
        write_once(target, self._compress(data))
        return target

    def forget(self, sha256: str) -> None:
        """Delete the WOFF2 copy made of the font file with this hash, if there is one (D1805: a removed collection's
        copies go too). Whether another font still needs it is the caller's to know. ``ValueError`` for anything
        that is not a SHA-256 in hex, so no other file can be named."""
        if not _HASH.fullmatch(sha256):
            raise ValueError(f"not a SHA-256 hash: {sha256!r}")
        (self._directory / f"{sha256}.woff2").unlink(missing_ok=True)


def _rule(font: FontFile, url: str) -> str:
    slant = "italic" if font.italic else "normal"
    return (
        "@font-face {\n"
        f"  font-family: {_quote(font.family)};\n"
        f"  font-weight: {font.weight};\n"
        f"  font-style: {slant};\n"
        "  font-display: swap;\n"
        f'  src: url({_quote(url)}) format("woff2");\n'
        "}\n"
    )


def font_face_css(catalogue: Catalogue, family: str, url_for: Callable[[FontFile], str]) -> str:
    """The ``@font-face`` rules of a family, one per style, each pointing at the address ``url_for`` gives.

    Fonts that may not be handed out are left out, so the result can be empty. ``KeyError`` for an unknown family."""
    fonts = catalogue.fonts_of(family)
    if not fonts:
        raise KeyError(family)
    return "\n".join(_rule(font, url_for(font)) for font in fonts if font.redistributable)
