"""How much memory one import may take (SEC-19, D2017), and one document process (D1886).

``check_package`` bounds what a file unpacks to, not the model that is built of it: an xlsx takes some 45 times the
size of its worksheet. So the worker that reads a file runs it under a limit of its own (:func:`within_memory`). Only
Linux holds a process to an address space (macOS takes the limit and ignores it, Windows has none); elsewhere a file
may unpack to less instead (:func:`package_limits`).
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import ParamSpec, TypeVar

from claudia_opc_io import DEFAULT_LIMITS, PackageLimits

P = ParamSpec("P")
R = TypeVar("R")

_MIB = 1024 * 1024
_LIBXML_NO_MEMORY = 2  # XML_ERR_NO_MEMORY: libxml2 has no MemoryError
DEFAULT_IMPORT_MEMORY = 2048 * _MIB
"""What reading one file may take on top of what the worker has already: a workbook of about a million cells."""

UNCAPPED_LIMITS = PackageLimits(max_part_bytes=64 * _MIB, max_total_bytes=256 * _MIB)
"""What a file may unpack to where the memory cannot be capped."""


class TooMuchMemory(ValueError):
    """Reading the file needed more memory than one file may take."""


def can_cap(platform: str = sys.platform) -> bool:
    """Does this platform hold a process to an address space?"""
    return platform.startswith("linux")


def package_limits(platform: str = sys.platform) -> PackageLimits:
    """What a package may unpack to, for an import on this platform."""
    return DEFAULT_LIMITS if can_cap(platform) else UNCAPPED_LIMITS


def within_memory(extra: int, fn: Callable[P, R], /, *args: P.args, **kwargs: P.kwargs) -> R:
    """Run ``fn`` with at most ``extra`` bytes more than this process has now; :class:`TooMuchMemory` if it needs more.

    For a worker process, which does one thing at a time: the limit is the process's, and it is put back afterwards, so
    the worker serves the next task as before. A platform that cannot cap runs ``fn`` as it is."""
    if sys.platform.startswith("linux"):  # (not can_cap(): this is the form mypy knows a platform by)
        import resource  # noqa: PLC0415 - not available on Windows

        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        pages = int(Path("/proc/self/statm").read_text(encoding="ascii").split()[0])
        inherited = [one for one in (soft, hard) if one != resource.RLIM_INFINITY]
        resource.setrlimit(resource.RLIMIT_AS, (min([pages * resource.getpagesize() + extra, *inherited]), hard))
        try:
            return fn(*args, **kwargs)
        except Exception as error:
            if not _ran_out(error):
                raise
        finally:
            resource.setrlimit(resource.RLIMIT_AS, (soft, hard))
        raise TooMuchMemory("reading the file needs more memory than one file may take")
    return fn(*args, **kwargs)


def cap_process(most: int) -> bool:
    """Hold this process, and the processes it starts, to at most ``most`` bytes of address space (a document process,
    D1886): past it an allocation fails (``MemoryError``; a C library may end the process, which the supervisor
    counts as a death). A limit it already has that is lower stays. Whether it holds: only Linux holds a process to an
    address space (see the module docstring)."""
    if not sys.platform.startswith("linux"):
        return False
    import resource  # noqa: PLC0415 - not available on Windows

    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    held = min(one for one in (most, soft, hard) if one != resource.RLIM_INFINITY)
    resource.setrlimit(resource.RLIMIT_AS, (held, held))
    return True


def _ran_out(error: BaseException | None) -> bool:
    """Does this exception, or one it came of, say that there was no memory left?"""
    while error is not None:
        if isinstance(error, MemoryError):
            return True
        if type(error).__module__ == "lxml.etree" and getattr(error, "code", None) == _LIBXML_NO_MEMORY:
            return True
        error = error.__cause__ or error.__context__
    return False
