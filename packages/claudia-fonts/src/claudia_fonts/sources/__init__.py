"""The font sources Claudia ships a list of, and getting a family from one (E3.13 slice d, D1807).

:class:`~claudia_fonts.FontSources` reads the list (``sources.lock.json``) and finds a family in it;
:func:`~claudia_fonts.get_family` downloads a
family's files with the download function it is given and checks them the way its source provides them (its delivery
kind: a git tree or a release archive). This package does no network of its own; a server passes its download.
"""

from __future__ import annotations

from .family import TOO_LARGE, Download, FontSource, GetRefused, Progress, SourceFamily, SourceFile
from .lock import FontSources

#: The most a Get of one family may download (D1803).
MAX_FAMILY_BYTES = 64 * 1024 * 1024

__all__ = ["FontSource", "FontSources", "GetRefused", "SourceFamily", "SourceFile", "get_family"]


def get_family(
    family: SourceFamily,
    download: Download,
    *,
    max_bytes: int = MAX_FAMILY_BYTES,
    on_progress: Progress | None = None,
) -> list[tuple[str, bytes]]:
    """The checked ``(name, bytes)`` of ``family``'s files, its licence file included, downloaded with ``download``
    (a URL in, its bytes out). ``on_progress(done_bytes, total_bytes)`` is told after each file (git tree) or after
    the archive (release archive).

    :class:`~claudia_fonts.GetRefused` when nothing may be used: ``"too-large"`` before anything is downloaded when
    the family is over ``max_bytes``, ``"unreachable"`` when a download fails, ``"not-expected"`` when the bytes are
    not the ones the list names."""
    if family.download_size > max_bytes:
        raise GetRefused(TOO_LARGE, f"{family.family}: {family.download_size} bytes, more than {max_bytes}")
    return family.source.delivery.get(family, download, on_progress or (lambda _done, _total: None))
