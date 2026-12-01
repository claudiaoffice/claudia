"""The encrypted journal of an open document (E2.1, D106).

While somebody has a document open, every change is appended here as one sealed record and is on disk before the
server answers (``fsync``). Nothing about the content is visible: a record shows only its part, a sequence number and
its size. File layout::

    header   b"CLAUDIA-J1\\n", generation (4 bytes), length of the document id (2 bytes), the document id
    record   length of body (4 bytes), body, CRC-32 of body (4 bytes)
    body     part (1 byte), sequence number (8 bytes), sealed payload (nonce, ciphertext, tag)

The CRC finds accidents. The encryption (AES-GCM, with the document id, generation, part and sequence number as
authenticated data) finds everything else: a record cannot be altered, moved to another place or another document,
swapped with another, repeated or left out without being noticed.

A crash can leave the last record cut off or garbled. Such a record was never acknowledged, so it is dropped (and the
writer repairs the file). Damage anywhere else is an error, never a guess. Not detected in this version: an outsider
who cuts records off the end of the file; that needs the head record of the packed file (design, section 3).
"""

import os
import struct
import zlib
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Self

from claudia_file_writer import fsync_directory, write_atomically

from .crypto import NONCE_SIZE, TAG_SIZE, DecryptionError, open_sealed, seal
from .slots import Part

MAGIC = b"CLAUDIA-J1\n"
MAX_RECORD_BYTES = 16 * 1024 * 1024
"""Largest payload of one record; a file cannot make the reader allocate more than this."""

_PART_BYTE = {Part.CONTENT: 1, Part.HISTORY: 2, Part.CHAT: 3}
_BYTE_PART = {value: part for part, value in _PART_BYTE.items()}
_BODY_FIXED = 1 + 8 + NONCE_SIZE + TAG_SIZE
_MIN_BODY = _BODY_FIXED
_MAX_BODY = _BODY_FIXED + MAX_RECORD_BYTES


class JournalError(Exception):
    """The journal is damaged, was tampered with, belongs to another document or cannot be opened with these keys."""


@dataclass(frozen=True)
class JournalRecord:
    """One opened record: its number (from 1), its part and what was written."""

    seq: int
    part: Part
    payload: bytes


def _header(doc_id: str, generation: int) -> bytes:
    name = doc_id.encode()
    return MAGIC + struct.pack(">IH", generation, len(name)) + name


def _header_end(data: bytes) -> tuple[int, int, str]:
    """``(end of header, generation, document id)``; ``JournalError`` if there is no header."""
    fixed = len(MAGIC) + 6
    if len(data) < fixed or data[: len(MAGIC)] != MAGIC:
        raise JournalError("this is not a Claudia journal")
    generation, length = struct.unpack(">IH", data[len(MAGIC) : fixed])
    if len(data) < fixed + length:
        raise JournalError("the journal header is cut off")
    try:
        doc_id = data[fixed : fixed + length].decode()
    except UnicodeDecodeError as error:
        raise JournalError("the journal header is damaged") from error
    return fixed + length, generation, doc_id


@dataclass(frozen=True)
class _Parsed:
    generation: int
    doc_id: str
    bodies: list[bytes]
    valid_end: int  # the file is sound up to here; anything after it is a cut-off last record


def _parse(data: bytes) -> _Parsed:
    pos, generation, doc_id = _header_end(data)
    bodies: list[bytes] = []
    while pos < len(data):
        if len(data) - pos < 4:
            break  # the length itself was cut off
        (size,) = struct.unpack(">I", data[pos : pos + 4])
        if not _MIN_BODY <= size <= _MAX_BODY:
            if not any(data[pos:]):
                break  # a tail of zeros: the file system had grown the file when the power went out
            raise JournalError("a record has an impossible size")
        end = pos + 4 + size + 4
        if end > len(data):
            break  # the last record is cut off
        body = data[pos + 4 : pos + 4 + size]
        (check,) = struct.unpack(">I", data[end - 4 : end])
        if check != zlib.crc32(body):
            if end == len(data):
                break  # the last record is garbled: it was being written
            raise JournalError("a record in the middle of the journal is damaged")
        bodies.append(body)
        pos = end
    return _Parsed(generation, doc_id, bodies, pos)


def _split(data: bytes) -> list[bytes]:
    """The complete records as they are in the file (length, body, check value). For tests and tools."""
    start, _, _ = _header_end(data)
    parsed = _parse(data)
    frames, pos = [], start
    for body in parsed.bodies:
        frames.append(data[pos : pos + 4 + len(body) + 4])
        pos += 4 + len(body) + 4
    return frames


def _aad(doc_id: str, generation: int, part_byte: int, seq: int) -> bytes:
    name = doc_id.encode()
    fixed = struct.pack(">IBQ", generation, part_byte, seq)
    return b"claudia/journal/1" + struct.pack(">H", len(name)) + name + fixed


class JournalWriter:
    """Appends sealed records to a journal. One writer per open document."""

    def __init__(
        self, handle: BinaryIO, doc_id: str, keys: Mapping[Part, bytes], generation: int, last_seq: int
    ) -> None:
        self._handle = handle
        self._doc_id = doc_id
        self._keys = dict(keys)
        self._generation = generation
        self.seq = last_seq
        """The number of the last record sealed (0 for none)."""
        self._durable_seq = last_seq
        self._unwritten: deque[int] = deque()  # the numbers of the records sealed and not written yet, in order
        self.durable_end = handle.tell()
        """Where the file ends after the last ``fsync`` that returned: everything before it is durable."""

    @property
    def generation(self) -> int:
        """The generation of this journal. It grows by one every time the journal is folded into the document file."""
        return self._generation

    @classmethod
    def create(cls, path: Path, doc_id: str, keys: Mapping[Part, bytes], generation: int = 0) -> Self:
        """Start a new journal; ``FileExistsError`` if there is one."""
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        handle = os.fdopen(fd, "wb")
        handle.write(_header(doc_id, generation))
        handle.flush()
        os.fsync(handle.fileno())
        fsync_directory(path.parent)
        return cls(handle, doc_id, keys, generation, 0)

    @classmethod
    def replace(cls, path: Path, doc_id: str, keys: Mapping[Part, bytes], generation: int) -> Self:
        """Put an empty journal of ``generation`` in place of the one at ``path``, all at once: a crash leaves the old
        journal or the new one, never a mixture. Returns a writer on the new journal."""
        # ``pack_journal`` can land here twice in a row for the same file -- to rotate the journal, and again through
        # ``begin``'s recovery if that rotation's move is what Windows refused -- so the retry (claudia_file_writer)
        # may be waiting out a lock that has been held for a while already.
        write_atomically(path, _header(doc_id, generation), durable=True)
        return cls(path.open("ab"), doc_id, keys, generation, 0)

    @classmethod
    def open(cls, path: Path, doc_id: str, keys: Mapping[Part, bytes]) -> Self:
        """Continue an existing journal. A cut-off last record is removed first; its number is used again."""
        data = path.read_bytes()
        parsed = _parse(data)
        if parsed.doc_id != doc_id:
            raise JournalError("this journal belongs to another document")
        if parsed.valid_end < len(data):
            with path.open("r+b") as repair:
                repair.truncate(parsed.valid_end)
                repair.flush()
                os.fsync(repair.fileno())
        last = struct.unpack(">Q", parsed.bodies[-1][1:9])[0] if parsed.bodies else 0
        return cls(path.open("ab"), doc_id, keys, parsed.generation, last)

    def append(self, part: Part, payload: bytes) -> int:
        """Seal and write one record, and return only when it is on disk. Returns its number."""
        frame = self.seal_record(part, payload)
        self.write_synced([frame])
        return self.seq

    def seal_record(self, part: Part, payload: bytes) -> bytes:
        """Seal one record and give it the next number; nothing is written. The bytes go to :meth:`write_synced`, in
        the order they were sealed (PERF-02, D2011: sealing stays with the keys, writing may happen on another
        thread)."""
        if len(payload) > MAX_RECORD_BYTES:
            raise ValueError(f"the record is too large ({len(payload)} bytes, at most {MAX_RECORD_BYTES})")
        key = self._keys.get(part)
        if key is None:
            raise ValueError(f"this writer holds no key for the {part} records")
        seq = self.seq + 1
        part_byte = _PART_BYTE[part]
        sealed = seal(key, payload, _aad(self._doc_id, self._generation, part_byte, seq))
        body = bytes([part_byte]) + struct.pack(">Q", seq) + sealed
        self.seq = seq
        self._unwritten.append(seq)
        return struct.pack(">I", len(body)) + body + struct.pack(">I", zlib.crc32(body))

    def write_synced(self, frames: Sequence[bytes]) -> None:
        """Write the oldest sealed records not written yet (from :meth:`seal_record`, in the order they were sealed)
        and return only when they are on disk, with one ``fsync`` for all of them; :attr:`durable_end` moves on."""
        self._handle.write(b"".join(frames))
        self._handle.flush()
        os.fsync(self._handle.fileno())  # the change did not happen unless it is on disk
        self.durable_end = self._handle.tell()
        for _ in frames:
            self._durable_seq = self._unwritten.popleft()

    def drop_unsynced(self) -> None:
        """A write failed: cut the file back to :attr:`durable_end` and number on from the last durable record.
        Records written but not synced are complete and readable, so they would come back after a restart if they were
        left (D2013)."""
        self._handle.truncate(self.durable_end)
        self._handle.seek(self.durable_end)  # a new journal's handle is not in append mode (``create``)
        self._handle.flush()
        os.fsync(self._handle.fileno())
        self._unwritten.clear()
        self.seq = self._durable_seq

    def close(self) -> None:
        """Let go of the file."""
        self._handle.close()


def journal_generation(path: Path) -> int:
    """The generation in the header of the journal at ``path`` (no key needed). :class:`JournalError` if it has none."""
    with path.open("rb") as handle:
        data = handle.read(len(MAGIC) + 6 + 2048)
    return _header_end(data)[1]


def read_journal(path: Path, doc_id: str, keys: Mapping[Part, bytes]) -> list[JournalRecord]:
    """Open every record of the journal. ``JournalError`` for damage, tampering, a foreign journal or a missing key."""
    parsed = _parse(path.read_bytes())
    if parsed.doc_id != doc_id:
        raise JournalError("this journal belongs to another document")
    records = []
    expected = 1
    for body in parsed.bodies:
        part_byte = body[0]
        (seq,) = struct.unpack(">Q", body[1:9])
        if seq != expected:
            raise JournalError(f"record {expected} is missing, repeated or out of place (found {seq})")
        part = _BYTE_PART.get(part_byte)
        if part is None:
            raise JournalError(f"record {seq} has an unknown part")
        key = keys.get(part)
        if key is None:
            raise JournalError(f"no key for the {part} records")
        try:
            payload = open_sealed(key, body[9:], _aad(doc_id, parsed.generation, part_byte, seq))
        except DecryptionError as error:
            raise JournalError(f"record {seq} cannot be opened: wrong key, or it was changed") from error
        records.append(JournalRecord(seq, part, payload))
        expected += 1
    return records
