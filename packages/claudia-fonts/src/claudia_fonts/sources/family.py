"""What the list of font sources says: a font source, its families and their files (D1807).

A font source provides its fonts in one way, its *delivery kind*; a ``Delivery`` knows that way, and the rest of
Claudia knows none (``claudia_server``'s Get only calls ``claudia_fonts.get_family``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from claudia_file_writer import FetchError

#: Gives the bytes at a URL; raises ``OSError`` (``URLError`` is one) or ``claudia_file_writer.FetchError``.
Download = Callable[[str], bytes]
#: Told ``(done_bytes, total_bytes)`` as a Get goes on.
Progress = Callable[[int, int], None]

#: The codes of :class:`GetRefused`: the source could not be reached, it gave other bytes than the list says, or the
#: family is larger than a Get may download.
UNREACHABLE = "unreachable"
NOT_EXPECTED = "not-expected"
TOO_LARGE = "too-large"


class GetRefused(Exception):
    """A Get that took nothing: ``code`` is ``"unreachable"``, ``"not-expected"`` or ``"too-large"``, ``detail`` says
    which file or archive and why (for a log, not for people: a page puts the code in its own words)."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def download_or_refuse(download: Download, url: str) -> bytes:
    """The bytes at ``url``; :class:`GetRefused` ``"unreachable"`` when the download fails."""
    try:
        return download(url)
    except (OSError, FetchError) as error:
        raise GetRefused(UNREACHABLE, f"{url}: {error}") from error


@dataclass(frozen=True)
class SourceFile:
    """One file of a family: its ``name`` in the font collection a Get adds, where the source has it (``path``: the
    path in the git tree, or the member of the release archive), its ``size``, and ``check``: the git blob hash for a
    git tree, ``None`` for an archive member (the archive's SHA-256 checks its bytes)."""

    name: str
    path: str
    size: int
    check: str | None = None


class Delivery(Protocol):
    """How a font source provides its fonts: one per delivery kind, each with the same interface."""

    @property
    def kind(self) -> str:
        """The delivery kind's name in the list, ``"git-tree"`` or ``"release-archive"``."""
        ...

    def download_size(self, family: SourceFamily) -> int:
        """The bytes a Get of ``family`` downloads."""
        ...

    def get(self, family: SourceFamily, download: Download, on_progress: Progress) -> list[tuple[str, bytes]]:
        """The checked ``(name, bytes)`` of the family's files, its licence file included; :class:`GetRefused`
        otherwise."""
        ...


@dataclass(frozen=True)
class FontSource:
    """A font source of the list: ``id`` (``"google-fonts"``), the ``name`` people see (``"Google Fonts"``), its pinned
    ``version`` (``"google/fonts@3be84ecaa1b2"``), the ``url`` a font collection records as its source, the ``hosts``
    a server may reach for it (D1803), and its ``delivery``, which has the kind's own fields."""

    id: str
    name: str
    version: str
    url: str
    hosts: tuple[str, ...]
    delivery: Delivery

    @property
    def kind(self) -> str:
        """The delivery kind, ``"git-tree"`` or ``"release-archive"``."""
        return self.delivery.kind


@dataclass(frozen=True)
class SourceFamily:
    """A family a font source has: its name, the source, its licence (SPDX: ``"OFL-1.1"``), its font files and the
    family's licence file, if the source has one (``OFL.txt``)."""

    family: str
    source: FontSource
    licence: str
    files: tuple[SourceFile, ...]
    licence_file: SourceFile | None = None

    @property
    def all_files(self) -> tuple[SourceFile, ...]:
        """The files a Get gives, the font files and then the licence file."""
        return self.files + ((self.licence_file,) if self.licence_file else ())

    @property
    def download_size(self) -> int:
        """The bytes a Get downloads, the family's files from a git tree or the whole archive from a release."""
        return self.source.delivery.download_size(self)
