"""The delivery kind *release archive*: font files inside an archive at a fixed release, as the Liberation fonts provide
them (D1807).

The archive is checked by its SHA-256, which the maintainer script recorded when it downloaded it once. Only the
members the list names are taken out, by name: no path from the archive is used for writing, each member is capped at
its listed size, and anything unexpected (a member missing or of another size, a link, a member outside the archive's
folder, a damaged archive) stops it with nothing taken out. The starter set takes Selawik out of its release archive in
the same way (:func:`take_out`).
"""

from __future__ import annotations

import hashlib
import io
import stat
import tarfile
import zipfile
import zlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

from .family import Download, GetRefused, Progress, SourceFamily, download_or_refuse

KIND = "release-archive"
_ZIP = b"PK\x03\x04"
_GZIP = b"\x1f\x8b"


class UnexpectedArchive(ValueError):
    """An archive that is not as the list says; nothing is taken out of it."""


def _inside(name: str, folder: str) -> bool:
    """Whether the member ``name`` stays in the archive's ``folder`` ("" for an archive without one)."""
    path = PurePosixPath(name)
    if "\\" in name or path.is_absolute() or ".." in path.parts or not path.parts:
        return False
    return not folder or path.parts[0] == folder


def _check_names(names: list[str], folder: str, wanted: Mapping[str, int]) -> None:
    for name in names:
        if not _inside(name, folder):
            raise UnexpectedArchive(f"{name!r} is outside the archive's folder {folder!r}")
    for member in wanted:
        if names.count(member) != 1:
            raise UnexpectedArchive(f"{member} is in the archive {names.count(member)} times")


def _capped(read, member: str, size: int) -> bytes:
    data = read(size + 1)
    if len(data) != size:
        raise UnexpectedArchive(f"{member}: {len(data)} bytes, the list says {size}")
    return data


def _from_zip(data: bytes, folder: str, wanted: Mapping[str, int]) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        _check_names([i.filename for i in infos], folder, wanted)
        by_name = {i.filename: i for i in infos}
        out: dict[str, bytes] = {}
        for member, size in wanted.items():
            info = by_name[member]
            if info.is_dir() or stat.S_ISLNK(info.external_attr >> 16) or info.file_size != size:
                raise UnexpectedArchive(f"{member} is not a file of {size} bytes")
            with archive.open(info) as stream:
                out[member] = _capped(stream.read, member, size)
        return out


def _from_tar(data: bytes, folder: str, wanted: Mapping[str, int]) -> dict[str, bytes]:
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        members = archive.getmembers()
        _check_names([m.name for m in members], folder, wanted)
        by_name = {m.name: m for m in members}
        out: dict[str, bytes] = {}
        for member, size in wanted.items():
            info = by_name[member]
            stream = archive.extractfile(info) if info.isreg() and info.size == size else None
            if stream is None:
                raise UnexpectedArchive(f"{member} is not a file of {size} bytes")
            out[member] = _capped(stream.read, member, size)
        return out


def take_out(data: bytes, folder: str, wanted: Mapping[str, int]) -> dict[str, bytes]:
    """The bytes of each member ``wanted`` names (member name → its size) of the zip or tar.gz ``data``, whose members
    all lie in ``folder`` ("" when they lie at the top). :class:`UnexpectedArchive` if anything is not so."""
    try:
        if data.startswith(_ZIP):
            return _from_zip(data, folder, wanted)
        if data.startswith(_GZIP):
            return _from_tar(data, folder, wanted)
    except (zipfile.BadZipFile, tarfile.TarError, zlib.error, EOFError, OSError) as error:
        raise UnexpectedArchive(f"the archive cannot be read: {error}") from error
    raise UnexpectedArchive("not a zip or tar.gz archive")


def sha256_matches(data: bytes, sha256: str, size: int | None = None) -> bool:
    """Whether ``data`` has the SHA-256 ``sha256`` (and is ``size`` bytes, when the list says how many)."""
    return (size is None or len(data) == size) and hashlib.sha256(data).hexdigest() == sha256


@dataclass(frozen=True)
class ReleaseArchive:
    """The archive at ``url`` (a fixed release), ``size`` bytes with the SHA-256 ``sha256``, its members in
    ``folder`` ("" when they lie at its top)."""

    url: str
    sha256: str
    size: int
    folder: str
    kind = KIND
    checks_each_file = False

    def folder_of(self, entry: Mapping) -> str:  # noqa: ARG002 - the archive's folder, whatever the family
        """The archive's folder: every family's files lie in it."""
        return self.folder

    def download_size(self, family: SourceFamily) -> int:
        """The whole archive, whatever the family."""
        return self.size

    def largest_download(self, family: SourceFamily) -> int:
        """The archive: it is one download."""
        return self.size

    def get(self, family: SourceFamily, download: Download, on_progress: Progress) -> list[tuple[str, bytes]]:
        """The family's members of the archive, after the archive's SHA-256; ``on_progress`` once it has arrived."""
        data = download_or_refuse(download, self.url)
        if not sha256_matches(data, self.sha256, self.size):
            raise GetRefused(GetRefused.NOT_EXPECTED, f"{self.url}: not the archive of the list ({len(data)} bytes)")
        on_progress(self.size, self.size)
        try:
            members = take_out(data, self.folder, {f.path: f.size for f in family.all_files})
        except UnexpectedArchive as error:
            raise GetRefused(GetRefused.NOT_EXPECTED, f"{self.url}: {error}") from error
        return [(f.name, members[f.path]) for f in family.all_files]
