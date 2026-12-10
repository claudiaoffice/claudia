"""Files a person brings, held for a moment until they become a document (D440).

The live connection carries JSON frames only, so a file comes in over HTTP first: ``POST /api/uploads`` with the
bytes as the body and the file's name in ``X-Claudia-Name`` (percent-encoded). The server looks at the bytes
(``formats.sniff``), keeps them here under a random token and answers what the file is. Nothing else happens: an
upload is not a document and changes nothing on disk.

What makes it a document is the usual way in: ``hello`` with ``create: true`` and ``upload: <token>`` (an Office or
OpenDocument file becomes a new document of its app, D438), or ``POST /api/uploads/<token>/place`` (a Claudia file
goes in as it is, D442). Either takes the upload away.

An upload is held for ``ttl`` seconds at most. ``most`` uploads wait at once (``most_per_address`` from one address),
each at most ``max_bytes``: someone who may reach the server cannot fill its memory with files that never become
anything (SEC-02).
"""

from __future__ import annotations

import re
import secrets
import tempfile
import time
import unicodedata
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import unquote

from fastapi import HTTPException, Request

from claudia_document_file import DocumentFileError, read_manifest

from .formats import CLAUDIA, CLAUDIA_EXPORT, FORMAT_APPS, export_made, file_details, sniff, zip_of
from .i18n import msg

MAX_UPLOAD_BYTES = 64 * 1024 * 1024
DEFAULT_MOST = 16
DEFAULT_MOST_PER_ADDRESS = 4
DEFAULT_TTL = 300.0
_ID_CHARS = re.compile(r"[^A-Za-z0-9_-]+")
#: What the Open page calls a file of each office format.
KINDS = {
    "docx": "Word document",
    "odt": "OpenDocument text",
    "xlsx": "Excel workbook",
    "ods": "OpenDocument spreadsheet",
    "pptx": "PowerPoint presentation",
    "odp": "OpenDocument presentation",
}


class UploadRefused(Exception):
    """The upload cannot be taken: ``status`` is the HTTP status to answer with, ``message`` the sentence for people (a
    message of the server, said in the language the request asks for: D2003)."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass
class Upload:
    """One file, held: what it is and where it came from."""

    token: str
    name: str  # the file's own name, as the person's computer called it
    data: bytes = field(repr=False)
    fmt: str  # a key of ``formats.FORMAT_APPS``, or ``"claudia"``
    app: str  # the app its document belongs to
    address: str
    expires: float
    doc_id: str  # a Claudia file: its own name; any other: a name made from the file's, which the person may change
    uid: str = ""  # a Claudia file: its random id (D533); held for the check when it is placed, never shown
    description: str = ""  # what the file says about itself: its manifest, or the properties of an office file
    tags: tuple[str, ...] = ()
    made_by: str = ""  # an export: who made it, as the file says (D1272)
    made_at: str = ""  # an export: when
    with_history: bool = False  # an export: does it bring the history of the original (D2005)?

    def describe(self) -> dict:
        """What the person is told about it: never the bytes."""
        answer = {"upload": self.token, "name": self.name, "format": self.fmt, "app": self.app, "size": len(self.data)}
        answer["id" if self.fmt == CLAUDIA else "suggested_id"] = self.doc_id
        answer["description"] = self.description
        answer["tags"] = list(self.tags)
        if self.fmt == CLAUDIA_EXPORT:
            answer["kind"] = EXPORT_KIND
            answer["made_by"], answer["made_at"] = self.made_by, self.made_at
            answer["with_history"] = self.with_history
        elif self.fmt != CLAUDIA:
            answer["kind"] = KINDS[self.fmt]
        return answer


async def read_body(request: Request, most: int) -> bytes:
    """The request's body, refused with 413 past ``most`` bytes (before reading it, when it says how long it is)."""
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > most:
        raise HTTPException(413, msg("the file is larger than {mb} MB", mb=most // (1024 * 1024)))
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > most:
            raise HTTPException(413, msg("the file is larger than {mb} MB", mb=most // (1024 * 1024)))
        chunks.append(chunk)
    return b"".join(chunks)


def file_name(header: str | None) -> str:
    """The file's own name from ``X-Claudia-Name``: percent-decoded, without folders, at most 120 characters."""
    raw = unquote(header or "", errors="replace").strip()
    name = PureWindowsPath(PurePosixPath(raw).name).name
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C")
    return name[:120] or "document"


def id_from_name(name: str) -> str:
    """A document id made from a file's name: ``Budget 2026 (final).xlsx`` gives ``Budget-2026-final``."""
    stem = name.rsplit(".", 1)[0] if "." in name.strip(".") else name
    plain = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode()
    made = _ID_CHARS.sub("-", plain).strip("-_")[:64].rstrip("-_")
    return made or "imported"


EXPORT_KIND = "Claudia export"
"""What the import dialog calls an unencrypted export (D1272)."""


class UploadDesk:
    """The uploads waiting to become a document."""

    def __init__(
        self,
        *,
        max_bytes: int = MAX_UPLOAD_BYTES,
        most: int = DEFAULT_MOST,
        most_per_address: int = DEFAULT_MOST_PER_ADDRESS,
        ttl: float = DEFAULT_TTL,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.max_bytes = max_bytes
        self._most = most
        self._most_per_address = most_per_address
        self._ttl = ttl
        self._clock = clock
        self._held: dict[str, Upload] = {}

    def _expire(self) -> None:
        now = self._clock()
        for token in [t for t, upload in self._held.items() if upload.expires <= now]:
            del self._held[token]

    def room_for(self, address: str) -> None:
        """``UploadRefused(503)`` if no more uploads may wait now, all together or from ``address``."""
        self._expire()
        if len(self._held) >= self._most or sum(u.address == address for u in self._held.values()) >= (
            self._most_per_address
        ):
            raise UploadRefused(503, msg("too many files are waiting to be opened; try again in a few minutes"))

    def put(self, address: str, name: str, data: bytes) -> Upload:
        """Hold ``data``: :meth:`probe` and :meth:`hold` in one, in the caller's thread."""
        self.room_for(address)
        return self.hold(address, self.probe(name, data))

    def probe(self, name: str, data: bytes) -> Upload:
        """What ``data`` is, as an upload not held yet (no token): ``UploadRefused`` for a file that is too large or of
        no kind Claudia opens. Slow for a large file (a Claudia file is unpacked to read its manifest), so the server
        runs it beside its event loop (PERF-27); it touches nothing the desk holds."""
        if len(data) > self.max_bytes:
            raise UploadRefused(413, msg("the file is larger than {mb} MB", mb=self.max_bytes // (1024 * 1024)))
        try:
            archive = zip_of(data)
        except ValueError as error:
            raise UploadRefused(415, msg("this is not a file Claudia can open")) from error
        with archive:  # one opening for every probe (PERF-31)
            return _probed(name, data, archive)

    def hold(self, address: str, probed: Upload) -> Upload:
        """Hold what :meth:`probe` found, under a new token, for ``address``; ``UploadRefused`` if the desk is full."""
        self.room_for(address)
        upload = replace(probed, token=secrets.token_urlsafe(24), address=address, expires=self._clock() + self._ttl)
        self._held[upload.token] = upload
        return upload

    def peek(self, token: object) -> Upload | None:
        """The upload of ``token``, still held; ``None`` if there is none (or it expired)."""
        self._expire()
        return self._held.get(token) if isinstance(token, str) else None

    def take(self, token: object) -> Upload | None:
        """The upload of ``token``, no longer held."""
        upload = self.peek(token)
        if upload is not None:
            del self._held[upload.token]
        return upload


def _probed(name: str, data: bytes, archive: zipfile.ZipFile) -> Upload:
    """What :meth:`UploadDesk.probe` finds in ``data``, opened as ``archive``."""
    try:
        kind = sniff(archive)
    except ValueError as error:
        raise UploadRefused(415, msg("this is not a file Claudia can open")) from error
    uid = ""
    details: tuple[str, tuple[str, ...]] = ("", ())
    if kind.fmt == CLAUDIA:
        app, doc_id, uid, details = _claudia_manifest(data)
    elif kind.fmt == CLAUDIA_EXPORT:
        if kind.app is None:
            raise UploadRefused(415, msg("this Claudia export is damaged or from a newer version"))
        app, doc_id = kind.app, id_from_name(name.removesuffix(".zip").removesuffix(".claudia-export"))
    else:
        app, doc_id, details = FORMAT_APPS[kind.fmt], id_from_name(name), file_details(kind.fmt, archive)
    upload = Upload("", name, data, kind.fmt, app, "", 0.0, doc_id, uid, *details)
    if kind.fmt == CLAUDIA_EXPORT:
        upload.made_by, upload.made_at, upload.with_history = export_made(archive)
    return upload


def _claudia_manifest(data: bytes) -> tuple[str, str, str, tuple[str, tuple[str, ...]]]:
    """The app, name, uid, and (description, tags) a Claudia file's manifest gives (read from a private temporary
    file)."""
    with tempfile.TemporaryDirectory(prefix="claudia-upload-") as folder:
        path = Path(folder) / "upload.claudia"
        path.write_bytes(data)
        try:
            manifest = read_manifest(path)
        except DocumentFileError as error:
            raise UploadRefused(415, msg("this Claudia file is damaged or from a newer version")) from error
    return manifest.app, manifest.name, manifest.uid, (manifest.description, manifest.tags)
