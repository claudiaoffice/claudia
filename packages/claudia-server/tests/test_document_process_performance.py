"""Performance guard: what one document process costs on a server (E3.15, D1880; S1, #705).

A process per open document is only affordable if each one adds little memory of its own and starts quickly. Both
come from the forkserver (``document_process.document_processes``): it imports the server and every app once, and each
document process is a fork of it that shares those pages instead of loading its own copy. Measured on 2026-12-04:
about 8 MB of a process's own memory and 10-25 ms to open, against 92 MB and 1.5 s for a process started from nothing.

The memory is counted in pages (``/proc/<pid>/smaps_rollup``), the same on any Linux machine; the time to open is a
clock, with room for a busy runner. Linux only: other systems have no ``/proc``, and Windows no forkserver.
"""

import sys
import time
from contextlib import contextmanager

import pytest

from claudia_server.suite import APP_MODELS

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="counts pages in /proc, and needs a forkserver")

OWN_MEMORY_TRIPWIRE_MB = 25
"""The most memory an idle document process may hold for itself, pages it shares with the forkserver not counted.

The budget agreed for it is 60 MB (D1880). The guard is stricter, at about three times what was measured, because
losing the shared pages is the failure it is for and that costs less than the budget: 56 MB for a text document."""
OPEN_BUDGET_S = 0.150
"""The longest a new document process may take to start and open its document, once the forkserver runs."""


def own_memory_mb(pid: int) -> float:
    """The memory only this process holds (its private pages: what ending it gives back), in MB."""
    fields = {}
    with open(f"/proc/{pid}/smaps_rollup") as rollup:
        for line in rollup:
            name, _, rest = line.partition(":")
            value = rest.split()
            if value and value[0].isdigit():
                fields[name] = int(value[0])
    return (fields["Private_Clean"] + fields["Private_Dirty"]) / 1024


@contextmanager
def document_process(context, app: str):
    """A running stand-in document process of ``app`` (``document_child``), and the seconds it took to be ready."""
    from document_child import host_one_document  # noqa: PLC0415 - the tests folder is on the path only under pytest

    ready_in, ready_out = context.Pipe(duplex=False)
    stop_in, stop_out = context.Pipe(duplex=False)
    started = time.perf_counter()
    process = context.Process(target=host_one_document, args=(app, ready_out, stop_in))
    process.start()
    try:
        ready_in.recv()
        yield process, time.perf_counter() - started
    finally:
        stop_out.send(True)
        process.join()


@pytest.fixture(scope="module")
def context():
    """The forkserver of every app, started once for the module (it takes about as long as a server's start)."""
    from claudia_server.document_process import document_processes  # noqa: PLC0415 - so that a red run says why

    context = document_processes(APP_MODELS.values())
    with document_process(context, "composes"):
        pass
    return context


@pytest.mark.parametrize("app", sorted(APP_MODELS))
def test_a_document_process_holds_little_memory_of_its_own(context, app):
    """Even after a full garbage collection, which writes to every object it looks at: without ``gc.freeze`` in the
    forkserver that made 48 MB of shared pages a child's own."""
    with document_process(context, app) as (process, _):
        own = own_memory_mb(process.pid)
    assert own <= OWN_MEMORY_TRIPWIRE_MB, f"a {app} document process holds {own:.1f} MB of its own"


@pytest.mark.parametrize("app", sorted(APP_MODELS))
def test_a_document_process_opens_quickly(context, app):
    took = []
    for _ in range(3):
        with document_process(context, app) as (_, seconds):
            took.append(seconds)
    assert min(took) <= OPEN_BUDGET_S, f"a {app} document process took {min(took) * 1000:.0f} ms to open"
