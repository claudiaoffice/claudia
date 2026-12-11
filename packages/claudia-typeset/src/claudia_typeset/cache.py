"""Keeping typeset results by what they were made from (E3.4).

The key is a digest of everything that changes the picture: the job, the engine's version and
the font catalogue's digest (coarse in v1: a new font anywhere makes every result stale).
"""

import hashlib
import json
import re
from pathlib import Path

from claudia_file_writer import write_atomically

from .job import Job

#: Bumped when the way a source is built changes, so that old results are not reused.
BUILD_VERSION = 1

_KEY = re.compile(r"[0-9a-f]{64}")


def cache_key(job: Job, *, engine: str, fonts: str) -> str:
    """The key under which the result of ``job`` is kept."""
    identity = {
        "build": BUILD_VERSION,
        "mode": job.mode.value,
        "source": job.source,
        "font": job.font,
        "width_mm": job.width_mm,
        "engine": engine,
        "fonts": fonts,
    }
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode("utf-8")).hexdigest()


class ResultCache:
    """SVG results in a folder, one file per key, written atomically. Without a folder nothing is kept: every ``get``
    misses, for results that must not lie on disk (SEC-42)."""

    def __init__(self, directory: str | Path | None) -> None:
        self._directory = None if directory is None else Path(directory)

    def _path(self, key: str) -> Path | None:
        if not _KEY.fullmatch(key):
            raise ValueError("a cache key is a lower-case sha256 digest")
        return None if self._directory is None else self._directory / f"{key}.svg"

    def get(self, key: str) -> str | None:
        """The result kept under ``key``, or None."""
        path = self._path(key)
        if path is None:
            return None
        try:
            return path.read_text(encoding="utf-8")
        except (FileNotFoundError, UnicodeDecodeError):
            return None

    def put(self, key: str, svg: str) -> None:
        """Keep ``svg`` under ``key``."""
        path = self._path(key)
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        # Not ``write_once``: a result is put after ``get`` missed, and a garbled file counts as missing (CODE-34).
        write_atomically(path, svg.encode("utf-8"))
