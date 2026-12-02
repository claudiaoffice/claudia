"""The font sources Claudia ships a list of, and getting a family from one (E3.13 slice d, D1807).

:class:`~claudia_fonts.FontSources` reads the list (``sources.lock.json``) and finds a family in it;
:func:`~claudia_fonts.get_family` downloads a
family's files with the download function it is given and checks them the way its source provides them (its delivery
kind: a git tree or a release archive). This package does no network of its own; a server passes its download.
"""

from __future__ import annotations

from .family import Download, FontSource, GetRefused, Progress, SourceFamily, SourceFile
from .limits import MAX_FAMILY_BYTES, MAX_FILE_BYTES
from .lock import FontSources, linked_families

__all__ = [
    "MAX_FAMILY_BYTES",
    "MAX_FILE_BYTES",
    "Download",
    "FontSource",
    "FontSources",
    "GetRefused",
    "SourceFamily",
    "SourceFile",
    "get_family",
    "linked_families",
]


def get_family(
    family: SourceFamily,
    download: Download,
    *,
    max_bytes: int = MAX_FAMILY_BYTES,
    max_file_bytes: int = MAX_FILE_BYTES,
    on_progress: Progress | None = None,
) -> list[tuple[str, bytes]]:
    """The checked ``(name, bytes)`` of ``family``'s files, its licence file included, downloaded with ``download``
    (a URL in, its bytes out). ``on_progress(done_bytes, total_bytes)`` is told after each file (git tree) or after
    the archive (release archive).

    :class:`~claudia_fonts.GetRefused` when nothing may be used: ``"too-large"`` before anything is downloaded when
    the family is over ``max_bytes``, or one of its downloads over ``max_file_bytes``; ``"unreachable"`` when a download
    fails, ``"not-expected"`` when the bytes are not the ones the list names."""
    if not family.fits(max_bytes=max_bytes, max_file_bytes=max_file_bytes):
        raise GetRefused(
            GetRefused.TOO_LARGE,
            f"{family.family}: {family.download_size} bytes, the largest download {family.largest_download}",
        )
    return family.source.delivery.get(family, download, on_progress or (lambda _done, _total: None))
