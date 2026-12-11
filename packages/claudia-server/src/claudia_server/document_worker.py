"""A document's worker, started by the main process from the server's forkserver (E3.15 S6, #744, D1966).

Where document processes are forked from the server's forkserver (Linux, macOS), a document's heavy jobs run in a
worker forked from it too, which has the hub and every app loaded already: it starts in about 10 ms with a few MB of its
own, where a worker of a forkserver of the document's own took about 0.3 s and 30 MB more (D1964). The forkserver's key
stays in the main process, so the main process starts every worker and knows it:

1. The document process listens on a socket of its own (:class:`LinkedWorkerPool`) and asks the main process for a
   worker over its link (``worker``, with the socket's address and a key it made for that worker).
2. The main process forks the worker (``document_host``), with the document's memory cap (D1886), and answers its pid.
3. The worker (:func:`run`) sets the cap, connects to the socket with the key, and runs the jobs it is sent, one at a
   time. The jobs and their answers go between the document process and its worker only, pickled as a
   ``ProcessPoolExecutor``'s are; the main process carries none, and still reads only JSON from a document process.

A worker ends itself as soon as its connection to its document closes, even in the middle of a job: a document process
that dies takes its worker with it, and no job runs on that nobody would stop at its time limit. The main process also
ends a document's workers when the document process ends or dies, or asks it to (``worker_end``: an idle end, a job
past its time limit, a view whose inputs changed).

On Windows, which has no forkserver, a document process keeps the ``WorkerPool`` it spawns its worker from (D1964).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import queue
import secrets
import socket
import tempfile
import threading
from collections.abc import Callable
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
from multiprocessing.connection import Client, Connection, answer_challenge, deliver_challenge
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .workers import travelling

if TYPE_CHECKING:
    from .document_link import Link

log = logging.getLogger("claudia_server")

#: How long a document process waits for a worker it asked for to connect, and how often it looks whether it still runs.
CONNECT_TIMEOUT = 30.0
_LOOK = 0.1


# -- in the worker ----------------------------------------------------------------------------------------------------
def run(address: str, key: bytes, memory: int) -> None:
    """The worker: hold itself to ``memory`` bytes (D1886; ``0``: none), connect to its document process at
    ``address`` with ``key``, and run what it is sent until the connection closes. A job is ``(fn, args, kwargs)``;
    its answer is ``(True, result)`` or ``(False, exception)``."""
    if memory:
        from .memory_cap import cap_process  # noqa: PLC0415

        cap_process(memory)
    connection = Client(address, family="AF_UNIX", authkey=key)
    jobs: queue.SimpleQueue[tuple[Callable[..., Any], tuple, dict]] = queue.SimpleQueue()
    threading.Thread(target=_work, args=(connection, jobs), name="claudia-worker-jobs", daemon=True).start()
    while True:  # this thread only listens, so that the connection's end is seen while a job runs
        try:
            job = connection.recv()
        except (EOFError, OSError):
            os._exit(0)  # the document is gone, or let go of its worker: whatever runs ends with it
        jobs.put(job)


def _work(connection: Connection, jobs: queue.SimpleQueue[tuple[Callable[..., Any], tuple, dict]]) -> None:
    while True:
        fn, args, kwargs = jobs.get()
        try:
            answer: tuple[bool, Any] = (True, fn(*args, **kwargs))
        except BaseException as error:  # noqa: BLE001 - every failure is the job's answer, as in a process pool
            answer = (False, travelling(error))  # one that cannot be pickled goes back by its name (CODE-159)
        try:
            connection.send(answer)
        except (EOFError, OSError):
            os._exit(0)
        except Exception as error:  # a result that cannot be pickled: say so instead
            connection.send((False, RuntimeError(f"the worker's answer could not be sent: {error!r}")))


# -- in the document process ------------------------------------------------------------------------------------------
@dataclass(eq=False)
class _Worker:
    pid: int
    sock: socket.socket
    connection: Connection

    def close(self) -> None:
        """Close the connection: a thread waiting for an answer on it wakes, and the worker ends."""
        with contextlib.suppress(OSError):
            self.sock.shutdown(socket.SHUT_RDWR)
        self.connection.close()
        self.sock.close()


class LinkedWorkerPool:
    """A document's workers, started by the main process from the server's forkserver (see the module docstring):
    what ``DocumentExecutor`` asks of a ``WorkerPool``. No worker is started until the first :meth:`submit`; one that
    died or was let go of is started again by the next."""

    def __init__(self, link: Link, *, max_workers: int = 1):
        self._link = link
        self.max_workers = max_workers
        self._idle: list[_Worker] = []
        self._busy: set[_Worker] = set()
        self._folder = Path(tempfile.mkdtemp(prefix="claudia-worker-"))  # only this user may reach its sockets
        self._numbers = iter(range(1, 1 << 62))

    async def submit(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        """Run ``fn(*args, **kwargs)`` in a worker and return what it returns, or raise what it raised;
        ``BrokenProcessPool`` if the worker died or was let go of meanwhile. ``fn`` and its arguments are pickled, as
        for a process pool."""
        worker = self._idle.pop() if self._idle else await self._start()
        self._busy.add(worker)
        try:
            ok, answer = await asyncio.to_thread(_ask, worker.connection, (fn, args, kwargs))
        except (EOFError, OSError) as error:
            self._busy.discard(worker)
            self._end(worker)
            raise BrokenProcessPool("the document's worker ended during its job") from error
        except BaseException:
            self._busy.discard(worker)  # cancelled while it runs: the worker is let go of with its job
            self._end(worker)
            raise
        self._busy.discard(worker)
        self._idle.append(worker)
        if ok:
            return answer
        raise answer

    async def _start(self) -> _Worker:
        key = secrets.token_bytes(32)
        address = str(self._folder / f"w{next(self._numbers)}")
        listener = socket.socket(socket.AF_UNIX)  # type: ignore[attr-defined, unused-ignore]  # not on Windows: unused there
        try:
            listener.bind(address)
            listener.listen(1)
            listener.settimeout(_LOOK)
            pid = int(await self._link.call("worker", address=address, key=key.hex()))
            try:
                sock = await asyncio.to_thread(_accept, listener, key, pid)
            except (OSError, EOFError) as error:
                with contextlib.suppress(Exception):
                    self._link.send("worker_end", pid=pid)
                raise BrokenProcessPool("the document's worker did not connect") from error
        finally:
            listener.close()
            with contextlib.suppress(OSError):
                os.unlink(address)
        return _Worker(pid, sock, Connection(os.dup(sock.fileno())))

    def _end(self, worker: _Worker) -> None:
        worker.close()
        with contextlib.suppress(Exception):
            self._link.send("worker_end", pid=worker.pid)

    def kill(self) -> None:
        """End every worker now, whatever it does: what runs fails with ``BrokenProcessPool``."""
        for worker in [*self._busy, *self._idle]:
            self._end(worker)
        self._idle.clear()

    def pids(self) -> list[int]:
        """The workers running now."""
        return sorted(worker.pid for worker in [*self._busy, *self._idle])

    async def stop(self) -> None:
        """Let every worker go. Safe to call when none was started, and twice."""
        self.kill()


def _ask(connection: Connection, job: tuple) -> tuple[bool, Any]:
    connection.send(job)
    return connection.recv()


def _accept(listener: socket.socket, key: bytes, pid: int) -> socket.socket:
    """The connection of the worker ``pid``, once it proved it holds ``key`` and was shown that this end does too (as
    ``multiprocessing.connection.Listener`` does). ``TimeoutError`` past ``CONNECT_TIMEOUT``, and
    ``ProcessLookupError`` at once if the worker ended before it connected (killed, or out of memory)."""
    waited = 0.0
    while True:
        try:
            sock, _ = listener.accept()  # blocking, whatever the listener's timeout
            break
        except TimeoutError:
            waited += _LOOK
            if waited >= CONNECT_TIMEOUT:
                raise
            os.kill(pid, 0)  # ProcessLookupError once it is gone (the forkserver reaps it)
    connection = Connection(os.dup(sock.fileno()))
    try:
        deliver_challenge(connection, key)
        answer_challenge(connection, key)
    except BaseException:
        sock.close()
        raise
    finally:
        connection.close()  # a copy of the socket's descriptor: the socket stays open
    return sock
