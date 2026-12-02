"""The starter set: open fonts every server has, so that it can always lay out and print (D93, D905, D500).

The set is pinned in ``starter.lock.json``: every file by URL (a fixed commit of github.com/google/fonts) and SHA-256,
or, for a family that is only released in an archive (Selawik, D1807), by the archive's URL and SHA-256, the member
taken out of it and the member's SHA-256.
Since D500 the set ships inside this package (:func:`builtin_folder`), so a server has it without the network — the
desktop apps' local server above all, which nobody sets fonts up for. :func:`fetch` downloads what is missing into one
folder per collection, each with its ``collection.json``, and refuses a file whose bytes are not the pinned ones; it is
the only part of this package that uses the network, and it runs only when an operator asks for it
(``python -m claudia_fonts fetch DIR``). The test suite checks that the shipped files are the pinned ones.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from claudia_file_writer import FetchError, PinnedFile, fetch_pinned, write_atomically
from claudia_file_writer import download as https_download

from .collection import COLLECTION_FILE, RECORD_FORMAT
from .sources.release_archive import UnexpectedArchive, take_out

LOCK_FORMAT = 1
#: The largest file the fetch accepts (the largest pinned file is about 1 MB).
MAX_FILE_BYTES = 16 * 1024 * 1024


#: One file of the lock: its name in the collection folder, where it comes from and its SHA-256 (D701: the pinned files
#: of fonts and hyphenation patterns are one kind of thing).
LockedFile = PinnedFile
_PUBLIC = 0o644
_SHA256 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class LockedCollection:
    """A collection of the lock: its folder name, licence record and files, and the SHA-256 of each release archive
    its files are taken out of, by the archive's URL (a file of an archive has the URL ``<archive>#<member>``)."""

    name: str
    folder: str
    licence: str
    redistributable: bool
    source: str
    version: str
    files: tuple[LockedFile, ...]
    archives: Mapping[str, str] = field(default_factory=dict)


def _archive_member(entry: dict, archives: dict[str, str]) -> dict:
    """A lock entry of a file inside a release archive, as a file whose URL is ``<archive>#<member>``; the archive's
    SHA-256 goes into ``archives``."""
    archive, sha256 = str(entry["archive"]), str(entry["archive_sha256"]).lower()
    if not _SHA256.fullmatch(sha256) or archives.setdefault(archive, sha256) != sha256:
        raise ValueError(f"lock: {archive} has no single SHA-256")
    return {**entry, "url": f"{archive}#{entry['member']}"}


def read_lock(text: str | None = None) -> tuple[LockedCollection, ...]:
    """The collections of a lock file (by default the packaged ``starter.lock.json``); ``ValueError`` if malformed."""
    if text is None:
        text = resources.files("claudia_fonts").joinpath("starter.lock.json").read_text(encoding="utf-8")
    data = json.loads(text)
    if data.get("format") != LOCK_FORMAT:
        raise ValueError(f"lock format {data.get('format')!r} is not known (this version reads {LOCK_FORMAT})")
    out: list[LockedCollection] = []
    for c in data["collections"]:
        folder = str(c["folder"])
        if not folder or "/" in folder or "\\" in folder or folder.startswith("."):
            raise ValueError(f"lock: bad folder name {folder!r}")
        archives: dict[str, str] = {}
        files = [LockedFile.from_lock(_archive_member(f, archives) if "archive" in f else f) for f in c["files"]]
        out.append(
            LockedCollection(
                str(c["name"]),
                folder,
                str(c["licence"]),
                bool(c["redistributable"]),
                str(c.get("source", "")),
                str(c.get("version", "")),
                tuple(files),
                archives,
            )
        )
    return tuple(out)


def _download(url: str) -> bytes:
    return https_download(url, max_bytes=MAX_FILE_BYTES)


def _from_archives(collection: LockedCollection, download: Callable[[str], bytes]) -> Callable[[str], bytes]:
    """``download``, except that a URL ``<archive>#<member>`` gives the member of the archive, downloaded once and
    checked by its SHA-256, taken out as a Get takes a font source's files (``sources.release_archive.take_out``)."""
    sizes = {f.url: f.size for f in collection.files}
    archives: dict[str, bytes] = {}

    def get(url: str) -> bytes:
        archive, _, member = url.partition("#")
        if archive not in collection.archives:
            return download(url)
        if archive not in archives:
            data = download(archive)
            if hashlib.sha256(data).hexdigest() != collection.archives[archive]:
                raise FetchError(f"{archive}: not the archive of the lock")
            archives[archive] = data
        folder = member.split("/")[0] if "/" in member else ""
        try:
            return take_out(archives[archive], folder, {member: sizes[url]})[member]
        except UnexpectedArchive as error:
            raise FetchError(f"{archive}: {error}") from error

    return get


def fetch(
    target: str | Path,
    collections: Iterable[LockedCollection] | None = None,
    *,
    download: Callable[[str], bytes] | None = None,
    report: Callable[[str], None] = lambda _line: None,
) -> list[Path]:
    """Fetch every file of ``collections`` (default: the starter set) into ``target``, one folder per collection with
    its ``collection.json``; files already there with the right bytes are kept. The collection folders, in order.
    ``download`` gives the bytes of a URL (default: an HTTPS request).

    ``FetchError`` (:class:`claudia_file_writer.FetchError`) names the first file that could not be fetched or whose
    bytes differ from the lock."""
    root = Path(target)
    folders: list[Path] = []
    for collection in read_lock() if collections is None else collections:
        folder = root / collection.folder
        fetch_pinned(
            collection.files,
            folder,
            download=_from_archives(collection, download or _download),
            report=report,
            label=collection.name,
        )
        record = {
            "format": RECORD_FORMAT,
            "name": collection.name,
            "licence": collection.licence,
            "redistributable": collection.redistributable,
            "source": collection.source,
            "version": collection.version,
        }
        write_atomically(folder / COLLECTION_FILE, (json.dumps(record, indent=2) + "\n").encode("utf-8"), mode=_PUBLIC)
        folders.append(folder)
    return folders


def builtin_folder() -> Path:
    """The starter set as this package ships it: a folder of collection folders (D500). Every server reads it first;
    the fonts an operator adds come after it and win for the same family and style."""
    return Path(str(resources.files("claudia_fonts").joinpath("builtin")))


def collection_folders(path: str | Path) -> list[Path]:
    """The collection folders under ``path``: ``path`` itself if it has a ``collection.json``, else each of its
    subfolders that has one and is not hidden, sorted by name. Empty if ``path`` is not a folder."""
    root = Path(path)
    if (root / COLLECTION_FILE).is_file():
        return [root]
    if not root.is_dir():
        return []
    # a hidden folder is an add that never finished (add_collection moves it into place whole)
    return sorted(
        p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".") and (p / COLLECTION_FILE).is_file()
    )
