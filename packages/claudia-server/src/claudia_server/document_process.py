"""Where a document's own process comes from on a server (E3.15, D1880): on Linux and macOS a forkserver that has
loaded the server and the apps once, on Windows a process started from nothing (D1890).

**The one place the systems part ways (D1894).** Whether this server can start document processes from a forkserver
is asked of Python, not of the name of the system: :func:`start_method` is ``"forkserver"`` where ``multiprocessing``
offers one (Linux, macOS) and ``"spawn"`` where it does not (Windows, which has no ``fork()``). Everything that differs
follows from that one answer and from nothing else: the start is :func:`document_processes` or a spawn context, and
only a spawning server keeps a warm spare (``document_host``, D1890). The server says which way it runs in its
start-up report (:func:`describe`).

A process started from nothing imports the server and its apps itself: 1.5 s and about 90 MB of its own, for every
open document. A fork of a process that has already imported them shares those pages with it instead, and is ready to
open its document in 10-25 ms with about 8 MB of its own (measured 2026-12-04; guarded by
``tests/test_document_process_performance.py``). The forkserver is that process: it is started once, by the first
document process, and forks every later one.

Sharing lasts only while nobody writes to the shared pages, and Python's garbage collector writes to every object it
examines. So the forkserver's last step is to freeze what it has loaded (:data:`FREEZE`): a collection in a document
process then leaves those objects, and their pages, alone. Without it one full collection made 48 MB of shared pages a
document process's own.

Python keeps one forkserver per process, and on Linux it is also what a ``ProcessPoolExecutor`` starts its workers
from (the worker pool's too). So the preload set here holds for every forkserver context of this process, and it only
counts if it is set before anything has started a process: a server sets it at its start.
"""

from __future__ import annotations

import atexit
import multiprocessing
import os
import weakref
from collections.abc import Iterable
from multiprocessing.connection import Connection
from multiprocessing.context import BaseContext
from multiprocessing.process import BaseProcess
from pathlib import Path

#: What every document process needs whatever its app: the hub with the protocol, and every app's method table.
SERVER_MODULES = ("claudia_server.hub", "claudia_server.apps.registry")

#: The module the forkserver loads last, which freezes the garbage collector (see the module's docstring).
FREEZE = "claudia_server._frozen_forkserver"

#: The module that reads the language packages in the forkserver (``_shared_languages``), and the variable of the
#: environment that names their folder to it: a module name is the only thing a forkserver can be asked to load.
SHARED_LANGUAGES = "claudia_server._shared_languages"
SHARED_LANGUAGES_DIR = "CLAUDIA_SHARED_LANGUAGES_DIR"


def preload_for(models: Iterable[str]) -> list[str]:
    """The modules the forkserver loads, in order: the server's, then the module of each document model in ``models``
    (``module:Class``, as the values of ``suite.APP_MODELS``), then ``FREEZE``, which has to come last."""
    modules = (model.partition(":")[0] for model in models)
    return [*SERVER_MODULES, *dict.fromkeys(modules), FREEZE]


def share_languages_in_forkserver(context: BaseContext, models: Iterable[str], folder: Path) -> bool:
    """Have the forkserver of ``context`` read the language packages in ``folder`` too, before it freezes what it
    loaded (E17.6 merged into E3.15): every text forked from it shares them. ``False`` when the forkserver runs
    already, for then it loads nothing more."""
    from multiprocessing import forkserver  # noqa: PLC0415 - only where there is a forkserver

    running = getattr(forkserver._forkserver, "_forkserver_pid", None)  # noqa: B009, SLF001 - no public way to ask
    if running is not None:
        return False
    os.environ[SHARED_LANGUAGES_DIR] = str(folder)  # the forkserver is started with this process's environment
    modules = [name for name in preload_for(models) if name != FREEZE]
    context.set_forkserver_preload([*modules, SHARED_LANGUAGES, FREEZE])  # type: ignore[attr-defined, unused-ignore]
    return True


def document_processes(models: Iterable[str]) -> BaseContext:
    """The context that starts document processes for documents of ``models`` (see :func:`preload_for`): its
    ``Process`` is a fork of the forkserver, which is started by the first one. Only where Python offers a forkserver
    (:func:`start_method`); the type says ``BaseContext`` because Windows has no ``ForkServerContext`` at all, and this
    module is imported there too (#746)."""
    context = multiprocessing.get_context("forkserver")
    context.set_forkserver_preload(preload_for(models))
    return context


#: Document processes are forked from a forkserver that has loaded the apps (Linux, macOS).
FORKSERVER = "forkserver"
#: Document processes start from nothing and load what they need; a spare is kept started ahead (Windows, D1890).
SPAWN = "spawn"


def start_method(offered: Iterable[str] | None = None) -> str:
    """How this server starts a document process: :data:`FORKSERVER` where Python offers one (``offered``, by default
    ``multiprocessing.get_all_start_methods()``), else :data:`SPAWN` (Windows). See the module docstring (D1894)."""
    methods = multiprocessing.get_all_start_methods() if offered is None else list(offered)
    return FORKSERVER if FORKSERVER in methods else SPAWN


def context_for(method: str, models: Iterable[str]) -> BaseContext:
    """The context that starts document processes by ``method`` (see :func:`start_method`) for documents of
    ``models``."""
    if method == FORKSERVER:
        return document_processes(models)
    return multiprocessing.get_context(SPAWN)


def describe(method: str) -> str:
    """The line of the start-up report that says how document processes start."""
    if method == FORKSERVER:
        return "document processes: one per open document, forked from a forkserver that has loaded the apps"
    return (
        "document processes: one per open document, each started from nothing (this system has no forkserver),"
        " one kept started ahead"
    )


def modules_of(models: Iterable[str]) -> tuple[str, ...]:
    """What a spawned document process loads before it is needed (``document_side.run``): what the forkserver would
    have loaded for it."""
    return tuple(name for name in preload_for(models) if name != FREEZE)


def start(
    context: BaseContext, preload: tuple[str, ...] = (), name: str = "claudia-document"
) -> tuple[BaseProcess, Connection]:
    """Start a document process from ``context``: the process, and the main process's end of its link. It loads
    ``preload`` and then waits to be told its document (``document_side``)."""
    from .document_side import run  # noqa: PLC0415 - only a server with document processes needs it

    ours, theirs = context.Pipe()
    process = context.Process(target=run, args=(theirs, preload), name=name)  # type: ignore[attr-defined]
    process.start()
    theirs.close()
    _end_at_exit(process)
    # on Windows a PipeConnection, which reads and writes the same way; mypy knows its type only on Windows
    return process, ours  # type: ignore[return-value, unused-ignore]


def start_worker(context: BaseContext, address: str, key: bytes, memory: int, name: str) -> BaseProcess:
    """Fork a document's worker from the server's forkserver (``context``, D1966): it connects to its document
    process at ``address`` with ``key``, held to ``memory`` bytes (``document_worker.run``)."""
    from .document_worker import run  # noqa: PLC0415 - only a server with document processes needs it

    process = context.Process(target=run, args=(address, key, memory), name=name, daemon=False)  # type: ignore[attr-defined]
    process.start()
    _end_at_exit(process)
    return process


#: The document processes this process started that may still run when it ends (see :func:`_end_at_exit`).
_started: weakref.WeakSet[BaseProcess] = weakref.WeakSet()


def _end_at_exit(process: BaseProcess) -> None:
    """End ``process`` when this process ends, should it still run then (#746, D1963). A server ends its document
    processes when it stops; one that ends without stopping (its lifespan never ran) would otherwise not end at all:
    ``multiprocessing`` waits at exit for every process it started, and a document process waits for its link to
    close, which happens only once the waiting is over. Registered after the first start, the end runs before that
    waiting (``atexit`` runs the last registered first)."""
    if not _started:
        atexit.unregister(_end_started)
        atexit.register(_end_started)
    _started.add(process)


def _end_started() -> None:
    for process in list(_started):
        if process.is_alive():
            process.kill()
