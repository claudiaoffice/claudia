"""The delivery kind *git tree*: font files at a pinned commit of a GitHub repository, as Google Fonts provides them
(``github.com/google/fonts``, D1807).

Each file is downloaded on its own from the commit and checked by its size and its git blob hash (SHA-1 over
``b"blob <size>\\0"`` and the bytes), which the maintainer script reads from GitHub's tree without downloading the fonts
(D1801's reasons stand).
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import quote

from .family import Download, GetRefused, Progress, SourceFamily, download_or_refuse

KIND = "git-tree"
_FOLDER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*")


def blob_hash(data: bytes) -> str:
    """The hash git gives ``data`` as a blob (what GitHub's tree calls a file's ``sha``)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


@dataclass(frozen=True)
class GitTree:
    """Files of ``repo`` (``"google/fonts"``) at ``commit`` (40 hex digits)."""

    repo: str
    commit: str
    kind = KIND
    checks_each_file = True

    def folder_of(self, entry: Mapping) -> str:
        """The family's own folder at the commit (``ofl/lato``)."""
        folder = str(entry["folder"])
        if not _FOLDER.fullmatch(folder):
            raise ValueError(f"sources lock: bad folder {folder!r}")
        return folder

    def raw_url(self, path: str) -> str:
        """Where the file at ``path`` of the commit is downloaded from."""
        return f"https://raw.githubusercontent.com/{self.repo}/{self.commit}/{quote(path, safe='/,')}"

    def download_size(self, family: SourceFamily) -> int:
        """The sum of the family's files."""
        return sum(f.size for f in family.all_files)

    def largest_download(self, family: SourceFamily) -> int:
        """The family's largest file."""
        return max(f.size for f in family.all_files)

    def get(self, family: SourceFamily, download: Download, on_progress: Progress) -> list[tuple[str, bytes]]:
        """Each file of ``family`` from the commit, checked by size and blob hash; ``on_progress`` after each file."""
        total = family.download_size
        done = 0
        got: list[tuple[str, bytes]] = []
        for f in family.all_files:
            data = download_or_refuse(download, self.raw_url(f.path))
            if len(data) != f.size or blob_hash(data) != f.check:
                raise GetRefused(GetRefused.NOT_EXPECTED, f"{f.path}: {len(data)} bytes, git hash {blob_hash(data)}")
            got.append((f.name, data))
            done += f.size
            on_progress(done, total)
        return got
