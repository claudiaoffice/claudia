"""Where a document's own process comes from on a server (E3.15, D1880): a forkserver that has loaded the server and
the apps once.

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

import multiprocessing
from collections.abc import Iterable
from multiprocessing.context import ForkServerContext

#: What every document process needs whatever its app: the hub with the protocol, and every app's method table.
SERVER_MODULES = ("claudia_server.hub", "claudia_server.apps")

#: The module the forkserver loads last, which freezes the garbage collector (see the module's docstring).
FREEZE = "claudia_server._frozen_forkserver"


def preload_for(models: Iterable[str]) -> list[str]:
    """The modules the forkserver loads, in order: the server's, then the module of each document model in ``models``
    (``module:Class``, as the values of ``suite.APP_MODELS``), then :data:`FREEZE`, which has to come last."""
    modules = (model.partition(":")[0] for model in models)
    return [*SERVER_MODULES, *dict.fromkeys(modules), FREEZE]


def document_processes(models: Iterable[str]) -> ForkServerContext:
    """The context that starts document processes for documents of ``models`` (see :func:`preload_for`): its
    ``Process`` is a fork of the forkserver, which is started by the first one."""
    context = multiprocessing.get_context("forkserver")
    context.set_forkserver_preload(preload_for(models))
    return context
