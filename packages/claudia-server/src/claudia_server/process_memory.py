"""How much memory a document's processes hold now, for the Documents page of the server settings (E3.15 S8).

The memory a process really holds is its resident set: the pages in RAM, not the address space it reserved (which the
cap of ``memory_cap`` limits, and which is far larger). Linux tells it in ``/proc/<pid>/statm``. Where there is no
``/proc`` (macOS, Windows) the page says the memory is not known rather than guess; reading it there would need a
dependency (psutil), which this one figure does not yet justify.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Iterable
from pathlib import Path

_PROC: Path | None = Path("/proc") if Path("/proc/self/statm").exists() else None
_PAGE = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 4096


def resident_bytes(pids: Iterable[int]) -> int | None:
    """The bytes the processes ``pids`` hold in RAM together; ``None`` where the system does not say. A process that
    is gone holds none."""
    if _PROC is None:
        return None
    total = 0
    for pid in pids:
        with contextlib.suppress(OSError, ValueError, IndexError):
            total += int((_PROC / str(pid) / "statm").read_text().split()[1]) * _PAGE
    return total
