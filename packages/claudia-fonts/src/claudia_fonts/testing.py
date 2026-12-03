"""Tiny fonts for tests: real TrueType (or CFF) files built on the spot, so that no binary fixture is committed.

Not part of the public API (like ``claudia_core.testing``); other packages' tests may use it.

:func:`write_font_sources` and :func:`served_from` make a list of font sources whose files lie in a folder and a
download that serves them from there, so a test of a Get never reaches the internet.
"""

from __future__ import annotations

import hashlib
import io
import tarfile
import urllib.error
from collections.abc import Callable, Iterable
from pathlib import Path
from urllib.parse import unquote, urlsplit

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.DefaultTable import DefaultTable

UNITS = 1000
FS_SELECTION_ITALIC = 0x01
FS_SELECTION_REGULAR = 0x40
MAC_STYLE_ITALIC = 0x02


def _draw(pen, points: list[tuple[int, int]]) -> None:
    if points:
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()


def _glyph(points: list[tuple[int, int]]):
    pen = TTGlyphPen(None)
    _draw(pen, points)
    return pen.glyph()


def _charstring(points: list[tuple[int, int]], width: int):
    pen = T2CharStringPen(width, None)
    _draw(pen, points)
    return pen.getCharString()


def make_font(
    path: str | Path,
    family: str = "Test Sans",
    style: str = "Regular",
    *,
    weight: int = 400,
    italic: bool = False,
    fs_type: int = 0,
    math: bool = False,
    typographic: bool = False,
    version: str = "1.0",
    axes: tuple[tuple[str, float, float, float], ...] = (),
    licence: str = "",
    cff: bool = False,
    vendor: str = "",
    copyright: str = "",  # noqa: A002 - the name table's own word
    trademark: str = "",
) -> Path:
    """Write a small valid TrueType font with one letter (``A``) and return its path.

    ``fs_type`` is the embedding permission of the OS/2 table; ``math`` adds a (meaningless) ``MATH`` table, which is
    all the catalogue looks at; with ``typographic`` the family and style are stored as the typographic names (IDs 16
    and 17) and the legacy family (ID 1) is ``"<family> <style>"``, as fonts with many weights do. Different
    ``version`` strings make different bytes. ``axes`` (tag, minimum, default, maximum) adds an ``fvar`` table, which
    makes the font look variable to a reader (it has no variation data). ``licence`` is the licence description of the
    name table (ID 13), which a font may carry. With ``cff`` the letters are CFF (PostScript) outlines, as in many
    ``.otf`` files, instead of TrueType ones. ``vendor`` is the OS/2 table's maker (``achVendID``, four letters, such as
    ``"MS  "``), ``copyright`` and ``trademark`` the name table's notices (IDs 0 and 7): how a font that comes with
    Windows or Office is recognised (D1806)."""
    target = Path(path)
    builder = FontBuilder(UNITS, isTTF=not cff)
    builder.setupGlyphOrder([".notdef", "A"])
    builder.setupCharacterMap({65: "A"})
    letter = [(0, 0), (0, 700), (500, 700)]
    if cff:
        strings = {".notdef": _charstring([], 500), "A": _charstring(letter, 600)}
        builder.setupCFF(family.replace(" ", ""), {"FullName": f"{family} {style}"}, strings, {})
    else:
        builder.setupGlyf({".notdef": TTGlyphPen(None).glyph(), "A": _glyph(letter)})
    builder.setupHorizontalMetrics({".notdef": (500, 0), "A": (600, 0)})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    names = {"familyName": family, "styleName": style, "version": f"Version {version}"}
    if licence:
        names["licenseDescription"] = licence
    if copyright:
        names["copyright"] = copyright
    if trademark:
        names["trademark"] = trademark
    if typographic:
        names |= {"familyName": f"{family} {style}", "styleName": "Regular"}
        names |= {"typographicFamily": family, "typographicSubfamily": style}
    builder.setupNameTable(names)
    builder.setupOS2(
        sTypoAscender=800,
        sTypoDescender=-200,
        usWinAscent=800,
        usWinDescent=200,
        usWeightClass=weight,
        fsType=fs_type,
        fsSelection=FS_SELECTION_ITALIC if italic else FS_SELECTION_REGULAR,
        **({"achVendID": vendor} if vendor else {}),
    )
    builder.setupPost()
    builder.font["head"].macStyle = MAC_STYLE_ITALIC if italic else 0
    if axes:
        builder.setupFvar([(tag, low, default, high, tag) for tag, low, default, high in axes], [])
    if math:
        table = DefaultTable("MATH")
        table.data = b"\x00\x01\x00\x00"
        builder.font["MATH"] = table
    builder.save(target)
    return target


#: The commit and the release archive of the font sources :func:`write_font_sources` makes.
FAKE_COMMIT = "0123456789abcdef0123456789abcdef01234567"
FAKE_ARCHIVE = "https://github.com/liberationfonts/liberation-fonts/files/1/liberation-fonts-ttf-2.1.5.tar.gz"
_FAKE_FOLDER = "liberation-fonts-ttf-2.1.5"
_OFL = b"SIL Open Font License, Version 1.1 (a test's copy)"


def _served(folder: Path, url: str) -> Path:
    parts = urlsplit(url)
    return folder / str(parts.hostname) / unquote(parts.path).lstrip("/")


def _family_files(made: Path, family: str) -> dict[str, bytes]:
    stem = family.replace(" ", "")
    return {
        f"{stem}-Regular.ttf": make_font(made / f"{stem}-Regular.ttf", family).read_bytes(),
        f"{stem}-Bold.ttf": make_font(made / f"{stem}-Bold.ttf", family, "Bold", weight=700).read_bytes(),
    }


def _blob(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def _git_tree(folder: Path, made: Path, families: Iterable[str]) -> dict:
    entries = []
    for family in families:
        path = f"ofl/{family.replace(' ', '').lower()}"
        files = _family_files(made, family)
        for name, data in {**files, "OFL.txt": _OFL}.items():
            served = _served(folder, f"https://raw.githubusercontent.com/google/fonts/{FAKE_COMMIT}/{path}/{name}")
            served.parent.mkdir(parents=True, exist_ok=True)
            served.write_bytes(data)
        entries.append(
            {
                "family": family,
                "licence": "OFL-1.1",
                "folder": path,
                "files": [[name, len(data), _blob(data)] for name, data in files.items()],
                "licence_file": ["OFL.txt", len(_OFL), _blob(_OFL)],
            }
        )
    return {
        "id": "google-fonts",
        "name": "Google Fonts",
        "kind": "git-tree",
        "repo": "google/fonts",
        "commit": FAKE_COMMIT,
        "hosts": ["raw.githubusercontent.com"],
        "families": entries,
    }


def _release_archive(folder: Path, made: Path, families: Iterable[str]) -> dict:
    members: dict[str, bytes] = {"LICENSE": _OFL}
    entries = []
    for family in families:
        files = _family_files(made, family)
        members |= files
        entries.append(
            {
                "family": family,
                "licence": "OFL-1.1",
                "files": [[name, len(data)] for name, data in files.items()],
                "licence_file": ["LICENSE", len(_OFL)],
            }
        )
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as archive:
        for name, data in members.items():
            info = tarfile.TarInfo(f"{_FAKE_FOLDER}/{name}")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    data = out.getvalue()
    served = _served(folder, FAKE_ARCHIVE)
    served.parent.mkdir(parents=True, exist_ok=True)
    served.write_bytes(data)
    return {
        "id": "liberation",
        "name": "the Liberation fonts",
        "kind": "release-archive",
        "version": "liberation-fonts 2.1.5",
        "url": FAKE_ARCHIVE,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "folder": _FAKE_FOLDER,
        "hosts": ["github.com", "objects.githubusercontent.com"],
        "families": entries,
    }


def write_font_sources(
    folder: str | Path,
    google: Iterable[str] = ("Lato", "Lora"),
    liberation: Iterable[str] = ("Liberation Serif",),
) -> dict:
    """A list of font sources (the data of a ``sources.lock.json``, for ``FontSources.from_data``) as Claudia's is, a
    git tree "Google Fonts" with the families ``google`` and a release archive "the Liberation fonts" with the families
    ``liberation``, each family a Regular and a Bold made with :func:`make_font` and a licence file. The files lie in
    ``folder`` under their host and path, where :func:`served_from` finds them."""
    root = Path(folder)
    made = root / "made"
    made.mkdir(parents=True, exist_ok=True)
    return {
        "format": 1,
        "note": "a test's font sources",
        "sources": [_git_tree(root, made, google), _release_archive(root, made, liberation)],
    }


def served_from(folder: str | Path) -> Callable[[str], bytes]:
    """A download that gives the bytes :func:`write_font_sources` put in ``folder`` for a URL; ``URLError`` (as an
    unreachable host gives) for any other URL."""
    root = Path(folder)

    def download(url: str) -> bytes:
        path = _served(root, url)
        if not path.is_file():
            raise urllib.error.URLError(f"{url} is not served here")
        return path.read_bytes()

    return download
