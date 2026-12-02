"""The list of font sources that ships with Claudia, ``sources.lock.json`` (D1807), and finding a family in it.

The list is written by ``scripts/make_font_sources.py``; new families arrive with a release. Its format (1)::

    {"format": 1, "note": "…", "sources": [
      {"id": "google-fonts", "name": "Google Fonts", "kind": "git-tree", "repo": "google/fonts", "commit": "<40 hex>",
       "hosts": ["raw.githubusercontent.com"],
       "families": [{"family": "Lato", "licence": "OFL-1.1", "folder": "ofl/lato",
                     "files": [["Lato-Regular.ttf", <size>, "<git blob hash>"], …],
                     "licence_file": ["OFL.txt", <size>, "<git blob hash>"]}, …]},
      {"id": "liberation", "name": "the Liberation fonts", "kind": "release-archive",
       "version": "liberation-fonts 2.1.5", "url": "https://…tar.gz", "sha256": "<64 hex>", "size": <bytes>,
       "folder": "liberation-fonts-ttf-2.1.5", "hosts": […],
       "families": [{"family": "Liberation Serif", "licence": "OFL-1.1",
                     "files": [["LiberationSerif-Regular.ttf", <size>], …], "licence_file": ["LICENSE", <size>]}]}]}

A git tree's file is downloaded from ``<folder>/<name>`` at the commit, an archive's file is the member
``<folder>/<name>``; URLs are derived, not stored. The sources are listed in the order they answer for a family.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping
from functools import cache
from importlib import resources
from typing import Any, Self

from .family import FontSource, SourceFamily, SourceFile
from .git_tree import KIND as GIT_TREE
from .git_tree import GitTree
from .release_archive import KIND as RELEASE_ARCHIVE
from .release_archive import ReleaseArchive

LOCK_FORMAT = 1
LOCK_FILE = "sources.lock.json"
# The name a file gets in its font collection's folder stays there on every system (as claudia_file_writer's pinned
# files): no separators, no drive letter, not hidden.
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._,+\[\]-]*")
_FOLDER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*")
_ARCHIVE_FOLDER = re.compile(r"|[A-Za-z0-9][A-Za-z0-9._-]*")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_BLOB = _COMMIT
_SHA256 = re.compile(r"[0-9a-f]{64}")
_REPO = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")

#: The words Word adds to a family's name for a style it links to it ("Open Sans Light", "Roboto SemiBold", "Lato Bold
#: Italic"), compared with casefold.
STYLE_WORDS = frozenset(
    word.casefold()
    for word in (
        *("Thin", "Hairline", "ExtraLight", "UltraLight", "Light", "SemiLight", "DemiLight", "Book", "Regular"),
        *("Normal", "Medium", "SemiBold", "DemiBold", "Bold", "ExtraBold", "UltraBold", "Heavy", "Black"),
        *("ExtraBlack", "UltraBlack", "Italic", "Oblique", "Extra", "Ultra", "Semi", "Demi"),
    )
)


def _checked(pattern: re.Pattern[str], value: Any, what: str) -> str:
    text = str(value)
    if not pattern.fullmatch(text):
        raise ValueError(f"sources lock: bad {what} {text!r}")
    return text


def _file(entry: list, folder: str) -> SourceFile:
    """``[name, size]`` or ``[name, size, git blob hash]``; a git tree's file without a hash is never accepted."""
    name = _checked(_NAME, entry[0], "file name")
    path = f"{folder}/{name}" if folder else name
    check = _checked(_BLOB, entry[2], "git blob hash") if len(entry) > 2 else None
    return SourceFile(name, path, int(entry[1]), check)


def _git_tree(data: Mapping) -> tuple[GitTree, str, str]:
    repo = _checked(_REPO, data["repo"], "repository")
    commit = _checked(_COMMIT, data["commit"], "commit")
    return GitTree(repo, commit), f"{repo}@{commit[:12]}", f"https://github.com/{repo}/tree/{commit}"


def _release_archive(data: Mapping) -> tuple[ReleaseArchive, str, str]:
    url = str(data["url"])
    if not url.startswith("https://"):
        raise ValueError(f"sources lock: {url!r} is not fetched over https")
    folder = _checked(_ARCHIVE_FOLDER, data["folder"], "archive folder")
    archive = ReleaseArchive(url, _checked(_SHA256, data["sha256"], "SHA-256"), int(data["size"]), folder)
    return archive, str(data["version"]), url


_READERS: dict[str, Callable[[Mapping], tuple[GitTree | ReleaseArchive, str, str]]] = {
    GIT_TREE: _git_tree,
    RELEASE_ARCHIVE: _release_archive,
}


def _source(data: Mapping) -> tuple[FontSource, list[SourceFamily]]:
    reader = _READERS.get(data["kind"])
    if reader is None:
        raise ValueError(f"sources lock: delivery kind {data['kind']!r} is not known")
    delivery, version, url = reader(data)
    hosts = tuple(str(h) for h in data["hosts"])
    if not hosts:
        raise ValueError(f"sources lock: {data['id']} names no host")
    source = FontSource(str(data["id"]), str(data["name"]), version, url, hosts, delivery)
    families = []
    for entry in data["families"]:
        folder = (
            delivery.folder if isinstance(delivery, ReleaseArchive) else _checked(_FOLDER, entry["folder"], "folder")
        )
        licence_file = entry.get("licence_file")
        families.append(
            SourceFamily(
                str(entry["family"]),
                source,
                str(entry["licence"]),
                tuple(_file(f, folder) for f in entry["files"]),
                _file(licence_file, folder) if licence_file else None,
            )
        )
    return source, families


class FontSources:
    """The font sources Claudia knows, in the order they answer for a family (Google Fonts first, D1807)."""

    def __init__(self, sources: Iterable[tuple[FontSource, Iterable[SourceFamily]]]) -> None:
        self._sources: list[FontSource] = []
        self._by_name: dict[str, SourceFamily] = {}
        for source, families in sources:
            self._sources.append(source)
            for family in families:
                self._by_name.setdefault(family.family.casefold(), family)

    @classmethod
    def from_data(cls, data: Mapping) -> Self:
        """The list ``data`` (the parsed JSON of a lock); ``ValueError`` if it is malformed or of another format."""
        if data.get("format") != LOCK_FORMAT:
            raise ValueError(f"sources lock format {data.get('format')!r} is not known (this reads {LOCK_FORMAT})")
        return cls(_source(entry) for entry in data["sources"])

    @classmethod
    def shipped(cls) -> FontSources:
        """The list that ships with this package (``sources.lock.json``), read once."""
        return _shipped()

    @property
    def sources(self) -> tuple[FontSource, ...]:
        """The font sources, in order."""
        return tuple(self._sources)

    def find(self, family: str) -> SourceFamily | None:
        """The family a Get of ``family`` gets, from the first source that has it: the family of that name (casefold),
        else, for a name Word links to one style ("Open Sans Light", "Lato Bold Italic"), the whole family it names.
        ``None`` when no source has it."""
        words = family.split()
        while words:
            found = self._by_name.get(" ".join(words).casefold())
            if found is not None:
                return found
            if words[-1].casefold() not in STYLE_WORDS:
                return None
            words.pop()
        return None


@cache
def _shipped() -> FontSources:
    text = resources.files("claudia_fonts").joinpath(LOCK_FILE).read_text(encoding="utf-8")
    return FontSources.from_data(json.loads(text))
