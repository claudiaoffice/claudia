"""How much memory a document's processes hold now, for the Documents page of the server settings (E3.15 S8).

The memory a process really holds is its resident set: the pages in RAM, not the address space it reserved (which the
cap of ``memory_cap`` limits, and which is far larger). psutil reads it on every system the server runs on: the
resident set on Linux and macOS, the working set on Windows.
"""

from __future__ import annotations

from collections.abc import Iterable

import psutil


def resident_bytes(pids: Iterable[int]) -> int:
    """The bytes the processes ``pids`` hold in RAM together. A process that is gone, or that the system does not let
    this one look at, holds none."""
    total = 0
    for pid in pids:
        try:
            total += psutil.Process(pid).memory_info().rss
        except psutil.Error:
            continue  # it ended meanwhile, or is not ours to read
    return total
