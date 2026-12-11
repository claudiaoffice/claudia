"""A stand-in for a document process (E3.15, D1880), for the guard that measures what one costs: it hosts one new
document of an app in a hub of its own, runs a full garbage collection (the worst case for pages shared with the
forkserver), says it is ready, and waits to be told to stop.

It lives in a module of its own so that the forkserver can find it by name; the real document process is S3 (#707).
"""

import asyncio
import gc
import importlib
from multiprocessing.connection import Connection

from claudia_server.apps.registry import methods_for
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.suite import APP_MODELS


def host_one_document(app: str, ready: Connection, stop: Connection) -> None:
    """Open a new document of ``app``, collect, send ``True`` on ``ready``, and return once ``stop`` says so."""
    asyncio.run(_host(app, ready, stop))


async def _host(app: str, ready: Connection, stop: Connection) -> None:
    module, _, name = APP_MODELS[app].partition(":")
    model = getattr(importlib.import_module(module), name)
    hub = Hub(MemoryProvider(model), methods=methods_for(model))
    await hub.open("measured", create=True)
    gc.collect()
    ready.send(True)
    await asyncio.to_thread(stop.recv)
    await hub.stop()
