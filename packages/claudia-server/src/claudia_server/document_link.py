"""The link between the main process and one document process (E3.15 S3, D1887): one socket pair, length-prefixed
messages.

A window's frames pass through unread: the main process puts each frame it gets from a socket on the link with the
number of the window it came from, and the document process puts each frame for a window on it the same way
(:class:`Frame`). Everything else is a small message, a ``dict`` with an ``"op"``.

The two directions are not alike, on purpose. What the main process sends may be any object Python can pickle (the
plan a document process starts from, a person's hello with the file they bring, the server's font catalogue). What a
document process sends is JSON only, and the main process never unpickles anything that came over a link: a document
process reads people's files with C libraries, and if one of them is ever made to run foreign code, that code must
not reach the main process by way of a pickle (D1887).

Each end reads in a thread of its own, which hands every message to the end's event loop. Both kinds of pipe
``multiprocessing.Pipe`` makes (a socket pair on Linux and macOS, a named pipe on Windows) work that way, which
``asyncio``'s readers alone do not (D1890).

A document process writes from its event loop: the main process reads its end in a thread that nothing holds up. The
main process writes from a thread of its own instead, through a queue of at most ``most_queued`` bytes (S5, #709): a
document stuck in C code that holds the GIL, or a stopped one, reads nothing, and a write that waited for room in the
full pipe would stop the main loop, every other document and the watchdog with it. Sending never waits; a link whose
queue is full refuses with :class:`LinkFull`, and the window that sent is closed like one whose document is gone.
"""

from __future__ import annotations

import asyncio
import contextlib
import itertools
import json
import logging
import os
import pickle
import queue
import socket
import threading
from collections.abc import Callable
from dataclasses import dataclass
from multiprocessing.connection import Connection
from typing import Any

log = logging.getLogger("claudia_server")

_TEXT, _BYTES, _JSON, _PICKLE = b"T", b"B", b"J", b"P"

MOST_QUEUED = 32 << 20
"""The most bytes the main process queues for one document process that does not read (S5, #709): about a minute of
several people typing and pasting, far more than a document that reads at all ever has waiting."""
_SID = 4  # bytes of a window's number


@dataclass(frozen=True)
class Frame:
    """One frame of window ``sid``, as the socket carried it (text, or bytes for a binary frame)."""

    sid: int
    data: str | bytes


class LinkClosed(ConnectionError):
    """The other end of the link is gone: its process ended, or the link was closed."""


class LinkFull(LinkClosed):
    """The other end has not read what was queued for it (``Link.most_queued`` bytes): nothing more is taken for it
    until it reads again. A kind of :class:`LinkClosed`, so that whoever handles a link that is gone handles this the
    same way."""


class CallFailed(Exception):
    """The other end answered a call with an error: ``kind`` says which (``"hub"``, ``"auth"``, ``"value"``,
    ``"internal"``, or the call's own), ``code`` and ``message`` what it said (``message`` as ``encode_text``
    made it)."""

    def __init__(self, kind: str, code: str, message: dict):
        super().__init__(f"{kind}/{code}")
        self.kind = kind
        self.code = code
        self.message = message


def encode_text(text: str) -> dict:
    """A message for a person as JSON: an ``i18n.Message`` keeps its template and parameters, so that the other end
    says it in the person's language as this one would have."""
    template = getattr(text, "template", None)
    if template is not None:
        return {"template": template, "params": {k: _plain(v) for k, v in text.params.items()}}  # type: ignore[attr-defined]
    return {"text": str(text)}


def decode_text(data: dict) -> str:
    """What :func:`encode_text` made, again as an ``i18n.Message`` if it was one."""
    from .i18n import Message  # noqa: PLC0415 - the link itself needs no translations

    if "template" in data:
        return Message(str(data["template"]), dict(data.get("params") or {}))
    return str(data.get("text", ""))


def _plain(value: object) -> object:
    return value if isinstance(value, str | int | float | bool) or value is None else str(value)


def _encode(message: Frame | dict, may_pickle: bool) -> bytes:
    if isinstance(message, Frame):
        head = message.sid.to_bytes(_SID, "big")
        if isinstance(message.data, str):
            return _TEXT + head + message.data.encode("utf-8", errors="surrogatepass")
        return _BYTES + head + bytes(message.data)
    if may_pickle:
        return _PICKLE + pickle.dumps(message, protocol=pickle.HIGHEST_PROTOCOL)
    return _JSON + json.dumps(message, separators=(",", ":")).encode()


def _decode(data: bytes, may_unpickle: bool) -> Frame | dict:
    kind, body = data[:1], data[1:]
    if kind == _TEXT:
        return Frame(int.from_bytes(body[:_SID], "big"), body[_SID:].decode("utf-8", errors="surrogatepass"))
    if kind == _BYTES:
        return Frame(int.from_bytes(body[:_SID], "big"), body[_SID:])
    if kind == _JSON:
        found = json.loads(body)
    elif kind == _PICKLE and may_unpickle:
        found = pickle.loads(body)  # noqa: S301 - only a document process unpickles, and only what its parent sent
    else:
        raise ValueError(f"a message of kind {kind!r} cannot come this way over the link")
    if not isinstance(found, dict):
        raise ValueError("a message over the link is a frame or a dict")
    return found


Handler = Callable[[str, dict], Any]
"""What answers a call: given its name and its arguments, the answer (or an awaitable of it)."""


class Link:
    """One end of the link. ``trusted_peer`` says what the other end is: ``True`` in a document process (the main
    process may send it pickles, and this end sends JSON), ``False`` in the main process (the other way round).

    ``on_frame`` gets every :class:`Frame`, ``on_message`` every message that is not a call or an answer, ``answer``
    answers the calls of the other end, ``on_closed`` is called once when the other end is gone. All of them run on the
    event loop the link was started on.

    ``cancellable`` names the calls of the other end whose answering is stopped when the other end gives them up (its
    :meth:`call` was cancelled) or goes away (D1972): a question to the model, not answered on for nobody. Any other
    call runs to its end, and its answer is dropped."""

    def __init__(
        self,
        connection: Connection,
        *,
        trusted_peer: bool,
        on_frame: Callable[[Frame], None] = lambda _frame: None,
        on_message: Callable[[dict], None] = lambda _message: None,
        answer: Handler | None = None,
        on_closed: Callable[[], None] = lambda: None,
        most_queued: int = MOST_QUEUED,
        cancellable: frozenset[str] = frozenset(),
    ):
        self._connection = connection
        self._pickles = not trusted_peer  # this end sends pickles only to a document process
        self._unpickles = trusted_peer
        self.on_frame = on_frame
        self.on_message = on_message
        self.answer = answer
        self.on_closed = on_closed
        self._calls: dict[int, asyncio.Future] = {}
        self.cancellable = cancellable
        self._answering: dict[int, asyncio.Task] = {}  # the other end's cancellable calls, while they are answered
        self._waiting: dict[int, _Waiting] = {}  # the calls waited for without the event loop (:meth:`call_blocking`)
        self._numbers = itertools.count(1)
        self._write = threading.Lock()
        # the main process's end writes from a thread of its own (see the module docstring); a document's from its loop
        self._queue: queue.SimpleQueue[bytes | None] | None = None if trusted_peer else queue.SimpleQueue()
        self._queued = 0  # bytes in the queue, not yet written
        self.most_queued = most_queued
        self._writer: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._reader: threading.Thread | None = None
        self.closed = False

    # -- starting and ending ------------------------------------------------------------------------------------------
    def start(self) -> None:
        """Start reading, on the running event loop."""
        self._loop = asyncio.get_running_loop()
        self._reader = threading.Thread(target=self._read, name="document-link", daemon=True)
        self._reader.start()

    def _read(self) -> None:
        loop = self._loop
        assert loop is not None
        while True:
            try:
                data = self._connection.recv_bytes()
            except (EOFError, OSError):
                break
            try:
                message = _decode(data, self._unpickles)
            except Exception:
                log.exception("a message over the link could not be read; the link is closed")
                break
            if isinstance(message, dict) and message.get("op") == "answer" and message.get("call") in self._waiting:
                self._waiting.pop(message["call"]).settle(message)  # the event loop waits for it: not through it
                continue
            try:
                loop.call_soon_threadsafe(self._take, message)
            except RuntimeError:  # the loop is closed: nobody is left to tell
                return
        for waiting in list(self._waiting.values()):
            waiting.settle(None)
        try:
            loop.call_soon_threadsafe(self._gone)
        except RuntimeError:
            return

    def close(self) -> None:
        """Close this end; the other end sees the link closed. Calls still waiting fail with :class:`LinkClosed`."""
        if not self.closed:
            if self._queue is not None:
                self._queue.put(None)  # the writer stops; what it had not written is dropped with the link
            _shut_down(self._connection)
            self._connection.close()
        self._gone()

    def _gone(self) -> None:
        first = not self.closed or self._calls
        self.closed = True
        for future in self._calls.values():
            if not future.done():
                future.set_exception(LinkClosed("the document process is gone"))
        self._calls.clear()
        for answering in self._answering.values():
            answering.cancel()  # nobody is left to answer (D1972)
        self._answering.clear()
        if first:
            self.on_closed()
            self.on_closed = lambda: None

    # -- sending ------------------------------------------------------------------------------------------------------
    def _put(self, message: Frame | dict) -> None:
        if self.closed:
            raise LinkClosed("the link is closed")
        data = _encode(message, self._pickles)
        if self._queue is not None:
            self._enqueue(data)
            return
        try:
            with self._write:
                self._connection.send_bytes(data)
        except (OSError, ValueError) as exc:
            raise LinkClosed("the link is closed") from exc

    def _enqueue(self, data: bytes) -> None:
        assert self._queue is not None
        with self._write:
            if self._queued and self._queued + len(data) > self.most_queued:
                raise LinkFull(f"the other end has not read {self._queued} bytes")
            self._queued += len(data)
            self._queue.put(data)
            if self._writer is None:
                self._writer = threading.Thread(target=self._write_queued, name="document-link-writer", daemon=True)
                self._writer.start()

    def _write_queued(self) -> None:
        assert self._queue is not None
        while (data := self._queue.get()) is not None:
            try:
                self._connection.send_bytes(data)
            except (OSError, ValueError):
                return  # the link closed: the reader sees it too, and says so on the loop
            finally:
                with self._write:
                    self._queued -= len(data)

    def send_frame(self, sid: int, data: str | bytes) -> None:
        """Send one frame of window ``sid``, as it is."""
        self._put(Frame(sid, data))

    def send(self, op: str, **data: object) -> None:
        """Send the message ``op`` with ``data``; no answer is waited for."""
        self._put({"op": op, **data})

    async def call(self, name: str, **args: object) -> Any:  # noqa: ANN401 - whatever the call answers
        """Ask the other end, and wait for its answer: :class:`CallFailed` if it answered with an error,
        :class:`LinkClosed` if it went away first."""
        number = next(self._numbers)
        future = asyncio.get_running_loop().create_future()
        self._calls[number] = future
        try:
            self._put({"op": "call", "call": number, "name": name, "args": args})
            return await future
        except asyncio.CancelledError:
            with contextlib.suppress(LinkClosed):
                self._put({"op": "cancel", "call": number})  # the other end stops it, if it may (``cancellable``)
            raise
        finally:
            self._calls.pop(number, None)

    def call_blocking(self, name: str, timeout: float, **args: object) -> Any:  # noqa: ANN401 - whatever it answers
        """:meth:`call`, for code that runs on the event loop and cannot wait for it (a method of the document that
        is not ``late``): the loop stops until the answer comes, as it stopped for the same work in one process.
        :class:`CallFailed`, :class:`LinkClosed`, or ``TimeoutError`` after ``timeout`` seconds."""
        number = next(self._numbers)
        waiting = _Waiting()
        self._waiting[number] = waiting
        try:
            self._put({"op": "call", "call": number, "name": name, "args": args})
            if not waiting.done.wait(timeout):
                raise TimeoutError(f"no answer to {name} in {timeout:g} s")
        finally:
            self._waiting.pop(number, None)
        if waiting.answer is None:
            raise LinkClosed("the other end is gone")
        return _result_of(waiting.answer)

    # -- receiving ----------------------------------------------------------------------------------------------------
    def _take(self, message: Frame | dict) -> None:
        if isinstance(message, Frame):
            self.on_frame(message)
            return
        op = message.get("op")
        if op == "answer":
            self._answered(message)
        elif op == "call":
            answering = asyncio.get_running_loop().create_task(self._answer(message))
            if message.get("name") in self.cancellable and isinstance(number := message.get("call"), int):
                self._answering[number] = answering
                answering.add_done_callback(lambda _task: self._answering.pop(number, None))
        elif op == "cancel":
            given_up = self._answering.get(message.get("call"))  # type: ignore[arg-type]
            if given_up is not None:
                given_up.cancel()
        else:
            self.on_message(message)

    def _answered(self, message: dict) -> None:
        future = self._calls.get(message.get("call"))  # type: ignore[arg-type]
        if future is None or future.done():
            return
        try:
            future.set_result(_result_of(message))
        except CallFailed as failed:
            future.set_exception(failed)

    async def _answer(self, message: dict) -> None:
        number = message.get("call")
        try:
            if self.answer is None:
                raise CallRefused("internal", "nothing answers calls here")
            value = self.answer(str(message.get("name")), dict(message.get("args") or {}))
            if asyncio.iscoroutine(value) or isinstance(value, asyncio.Future):
                value = await value
            reply = {"op": "answer", "call": number, "ok": True, "value": value}
        except CallRefused as refused:
            reply = {"op": "answer", "call": number, "ok": False, "error": refused.to_data()}
        except Exception:
            log.exception("a call over the link failed: %s", message.get("name"))
            failed = CallRefused("internal", "internal")
            reply = {"op": "answer", "call": number, "ok": False, "error": failed.to_data()}
        try:
            self._put(reply)
        except LinkClosed:
            return


class _Waiting:
    """A call waited for in a thread (:meth:`Link.call_blocking`): its answer, once it came (``None``: the link
    closed first)."""

    def __init__(self) -> None:
        self.done = threading.Event()
        self.answer: dict | None = None

    def settle(self, answer: dict | None) -> None:
        """The answer came (or the link closed)."""
        self.answer = answer
        self.done.set()


def _result_of(answer: dict) -> Any:  # noqa: ANN401 - whatever the call answers
    """The value of an answer, or its error as :class:`CallFailed`."""
    if answer.get("ok"):
        return answer.get("value")
    error = answer.get("error") or {}
    raise CallFailed(str(error.get("kind")), str(error.get("code")), error.get("message") or {})


def _shut_down(connection: Connection) -> None:
    """Shut a socket pair's end down before it is closed: closing alone does not end a read that another thread of
    this process is blocked in, and the other end would then never see the link closed. A named pipe (Windows) has
    nothing to shut down."""
    try:
        fileno = connection.fileno()
    except OSError:
        return
    try:
        with socket.socket(fileno=os.dup(fileno)) as end:
            end.shutdown(socket.SHUT_RDWR)
    except OSError:
        return


class CallRefused(Exception):
    """Raised by an answering end to answer a call with an error (the caller gets :class:`CallFailed`)."""

    def __init__(self, kind: str, code: str, message: str = ""):
        super().__init__(f"{kind}/{code}")
        self.kind = kind
        self.code = code
        self.message = message

    def to_data(self) -> dict:
        """As it travels."""
        return {"kind": self.kind, "code": self.code, "message": encode_text(self.message)}
