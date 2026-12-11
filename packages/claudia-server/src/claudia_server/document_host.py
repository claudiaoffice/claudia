"""The main process's side of document processes (E3.15 S3, D1880, D1887): an app whose every open document runs in a
process of its own.

:class:`ProcessHost` is the ``app_host.AppHost`` of such an app, as ``suite.Module`` is the one of an app whose
documents are hosted in this process: the gateway and the settings pages ask it the same questions. It answers what
the store knows from the store, in this process (whether a document exists, the list, a lookup by uid, a file placed
as it is: Q5 of #707), and hands everything about an open document to the document's process: entering it (the login
and the document's key stay there, D1881), its windows' frames, a word to its windows.

:class:`DocumentProcesses` are the document processes of one server, every app's: it starts the process of a document
when the first person enters it, knows which are running, and lets one end before the next of the same document
starts (a sealed document is packed into its file first).
"""

from __future__ import annotations

import asyncio
import contextlib
import itertools
import json
import logging
import signal
import time
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass, field, replace
from multiprocessing.connection import Connection
from multiprocessing.process import BaseProcess
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import document_calls
from .app_host import Entered, Guards, Hello, Session
from .auth import Account, AuthRefused, Credentials
from .document_executor import HeldTokens, LocalTokens
from .document_link import CallFailed, CallRefused, Frame, Link, LinkClosed, decode_text
from .document_plan import DocumentPlan, Shared
from .document_process import (
    FORKSERVER,
    SPAWN,
    context_for,
    modules_of,
    share_languages_in_forkserver,
    start,
    start_method,
    start_worker,
)
from .hub import SERVER_FONTS_CHANGED, HubError
from .i18n import DEFAULT_LOCALE, localized, msg
from .protocol import RESTARTED_CLOSE
from .server_settings import DEFAULT_MOST_OPEN_DOCUMENTS, JobSettings, ProcessSettings
from .suite import Module
from .supervisor import Supervisor

if TYPE_CHECKING:
    from claudia_document_file import KdfParams

    from .admin_fonts import ServerFonts
    from .ai import Ai
    from .ai_desk import ProviderDesk
    from .font_getting import FontGetter
    from .languages import LanguageService

log = logging.getLogger("claudia_server")

#: How long a document process may take to let go of its document before it is stopped by force.
ENDING_TIMEOUT = 60.0
#: How often the watchdog asks every document process whether its loop answers (D1886), in seconds.
BEAT = 1.0
#: How long making room waits for an idle document to end (it packs a sealed one into its file) before it is stopped
#: (S5, #709): a stuck one must not hold up every document that wants to open.
END_WAIT = 10.0
#: The close code a window gets when the process of its document ended while it was open, unless it died (then
#: ``protocol.RESTARTED_CLOSE``, D1886): the server is stopping.
GONE_CLOSE = 1011


class RemoteSession:
    """A window on a document in another process (``app_host.Session``): its frames go over the link, what the
    document sends it comes back over the link."""

    def __init__(
        self,
        running: RunningDocument,
        sid: int,
        ticket: int,
        user: str,
        locale: str,
        send: Callable[[str], None],
        hang_up: Callable[[int], None],
    ):
        self._running = running
        self.sid = sid
        self._ticket = ticket
        self.user = user
        self._locale = locale
        self._send = send
        self._hang_up = hang_up
        self.broken = False
        self._greeted = False

    def greet(self, request_id: object, extra: dict) -> None:
        """See ``app_host.Session.greet``: the document's process opens the window and greets it in one step, with
        what it knows of entering (``extra`` is the same there)."""
        self._greeted = True
        self._running.tell("connect", ticket=self._ticket, sid=self.sid, request=request_id)

    async def handle(self, frame: str | bytes) -> None:
        """Pass the frame on, unread; the document's process answers it."""
        self._running.touch()
        try:
            self._running.link.send_frame(self.sid, frame)
        except LinkClosed:
            self.broken = True

    def close(self) -> None:
        """The window is gone: its process is told, and sends it nothing more."""
        self._running.drop(self.sid)
        if self._greeted:
            self._running.tell("close", sid=self.sid)
        else:  # the window was never opened: the process forgets the person it let in for it
            self._running.tell("forget", ticket=self._ticket)

    # -- from the document's process ----------------------------------------------------------------------------------
    def take(self, data: str | bytes) -> None:
        """A frame for the window."""
        if self.broken:
            return
        try:
            self._send(data if isinstance(data, str) else data.decode())
        except Exception:
            self.broken = True  # too slow: the socket is being closed (``app._Live.send``)

    def hang_up(self, code: int) -> None:
        """The document's process ends the window with ``code``."""
        self._hang_up(code)

    def refuse(self, request_id: object, code: str, message: str, close: int) -> None:
        """The window could not be opened (``hub.HubError`` of ``connect``): its hello is answered with the refusal in
        the person's language, as the gateway would have, and the socket closed with ``close``."""
        error = {"code": code, "message": localized(message, self._locale)}
        self.take(json.dumps({"id": request_id, "ok": False, "error": error}))
        self._hang_up(close)


class RunningDocument:
    """The main process's handle on one document process: its link, its windows, and whether it is ending."""

    def __init__(
        self,
        processes: DocumentProcesses,
        app: str,
        doc_id: str,
        process: BaseProcess,
        connection: Connection,
    ):
        self._processes = processes
        self.app = app
        self.doc_id = doc_id
        self.process = process
        self.sessions: dict[int, RemoteSession] = {}
        self.entering = 0
        self.last_used = processes.clock()
        self.ending = False
        self.let_go = False  # whether it said it let go of its document: an end it was asked for, or chose
        self.died = False  # whether it ended unasked (D1886)
        self.killed_for = ""  # why the main process killed it, if it did
        self.answered = processes.clock()  # when its loop last answered the watchdog
        self.stalled = False  # whether the watchdog logged it as stalled
        self.ended: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        self._admitted: dict[int, Callable[[], object]] = {}
        self._hashing = 0  # the hashing slots of the server this process holds now
        self.tokens = HeldTokens(processes.tokens)  # the heavy jobs it runs now (D1882)
        self.workers: dict[int, BaseProcess] = {}  # its workers, started here from the forkserver (D1966)
        self.memory = 0  # the most address space it and its workers may take (D1886)
        self.link = Link(
            connection,
            trusted_peer=False,
            on_frame=self._frame,
            on_message=self._message,
            answer=self._answer,
            on_closed=self._gone,
            cancellable=frozenset({"ai_answer"}),  # a question the document gave up stops the model (D1972)
        )

    def start(self, plan: DocumentPlan) -> None:
        """Start reading the link and tell the process its document."""
        self.memory = plan.memory
        self.link.start()
        self.link.send("start", plan=plan, doc=self.doc_id)

    def touch(self) -> None:
        """The document was used now (the open-document limit unloads the one unused longest first)."""
        self.last_used = self._processes.clock()

    def tell(self, op: str, **data: object) -> None:
        """Send the process a message; nothing if it is gone."""
        with contextlib.suppress(LinkClosed):
            self.link.send(op, **data)

    @property
    def idle(self) -> bool:
        """Whether nobody is in the document or coming in, so that it may be unloaded to make room (D1888)."""
        return not (self.ending or self.sessions or self.entering)

    @property
    def people(self) -> set[str]:
        """The people with a window on the document now (``Hub.listing``'s ``online``)."""
        return {session.user.casefold() for session in self.sessions.values()}

    # -- entering -----------------------------------------------------------------------------------------------------
    async def enter(self, hello: Hello, on_admitted: Callable[[], object]) -> dict | None:
        """Ask the process to let the person of ``hello`` in (``document_side.DocumentSide``)."""
        number = next(self._processes.numbers)
        self._admitted[number] = on_admitted
        self.entering += 1
        try:
            return await self.link.call("enter", hello=hello, enter=number)
        finally:
            self.entering -= 1
            self._admitted.pop(number, None)
            self.touch()

    def connect(self, ticket: int, user: str, locale: str) -> Callable[..., Session]:
        """What ``Entered.connect`` does for a person the process let in with ``ticket``."""

        def connect(send: Callable[[str], None], hang_up: Callable[[int], None]) -> Session:
            if self.link.closed:
                raise HubError("unavailable", msg("the document is not open any more: connect again"))
            sid = next(self._processes.numbers)
            session = RemoteSession(self, sid, ticket, user, locale, send, hang_up)
            self.sessions[sid] = session
            return session

        return connect

    def drop(self, sid: int) -> None:
        """Forget the window ``sid``."""
        self.sessions.pop(sid, None)
        self.touch()

    # -- from the process ---------------------------------------------------------------------------------------------
    def _frame(self, frame: Frame) -> None:
        session = self.sessions.get(frame.sid)
        if session is not None:
            session.take(frame.data)

    def _message(self, message: dict) -> None:
        op = message.get("op")
        if op == "admitted":
            self._admitted.get(message.get("enter"), lambda: None)()  # type: ignore[arg-type]
        elif op == "hang_up":
            session = self.sessions.get(message.get("sid"))  # type: ignore[arg-type]
            if session is not None:
                session.hang_up(int(message.get("code", GONE_CLOSE)))
        elif op == "refused":
            session = self.sessions.pop(message.get("sid"), None)  # type: ignore[arg-type]
            if session is not None:
                text = decode_text(message.get("message") or {})
                session.refuse(message.get("request"), str(message.get("code")), text, int(message["close"]))
        elif op in self._notes:
            self._notes[op](message)
        else:
            log.warning("a document process sent %r, which the main process does not know", op)

    @property
    def _notes(self) -> dict[str, Callable[[dict], object]]:
        """What the process tells and nothing is answered, by its ``op``."""
        return {
            "hashed": lambda _: self._release_hashing(),
            "token_back": lambda _: self.tokens.give_back(),
            "worker_end": lambda message: self.end_worker(message.get("pid")),
            "letting_go": lambda _: self._letting_go(),
            "ending": lambda _: self._ending(),
            "beat": lambda _: self._beat(),
            "ai_health": lambda message: document_calls.note_ai_health(self._processes.hosts[self.app], message),
        }

    def _ending(self) -> None:
        self.ending = self.let_go = True

    def _beat(self) -> None:
        self.answered = self._processes.clock()

    async def _answer(self, name: str, args: dict) -> object:
        if name == "hash":
            await self._processes.hashing.acquire()
            if self.link.closed:
                self._processes.hashing.release()
                return False
            self._hashing += 1
            return True
        if name == "token":
            return self.tokens.take()
        if name == "worker":
            return await self._start_worker(args)
        return await self._processes.answer(self, name, args)

    async def _start_worker(self, args: dict) -> int:
        """Fork a worker for the process from the server's forkserver (D1966), held to the document's memory cap; it
        connects to the process itself. Its pid."""
        address, key = args.get("address"), args.get("key")
        if not isinstance(address, str) or not isinstance(key, str) or self.link.closed:
            raise CallRefused("internal", "worker", "no worker without an address and a key")
        if self._processes.method != FORKSERVER:
            raise CallRefused("internal", "worker", "this server has no forkserver to start a worker from")
        name = f"claudia-{self.app}-{self.doc_id}-worker"
        process = await asyncio.to_thread(
            start_worker, self._processes.context, address, bytes.fromhex(key), self.memory, name
        )
        if process.pid is None:
            raise CallRefused("internal", "worker", "the worker did not start")
        self.workers[process.pid] = process
        if self.link.closed:  # the process went while its worker started
            self.end_worker(process.pid)
        return process.pid

    def end_worker(self, pid: object) -> None:
        """End one of the process's workers (it asked, or the process is gone), and wait for it off the loop."""
        process = self.workers.pop(pid, None) if isinstance(pid, int) else None
        if process is None:
            return
        with contextlib.suppress(OSError, ValueError):
            process.kill()
        asyncio.get_running_loop().create_task(asyncio.to_thread(process.join, ENDING_TIMEOUT))

    def worker_pids(self) -> list[int]:
        """The process's workers (D1966): each from its start until the process lets go of it (``worker_end``, also
        sent once it found the worker dead) or is gone itself."""
        return sorted(self.workers)

    def _release_hashing(self) -> None:
        if self._hashing > 0:
            self._hashing -= 1
            self._processes.hashing.release()

    def _gone(self) -> None:
        """The link closed: the process ended, or died. Its windows are closed (with ``RESTARTED_CLOSE`` if it died:
        they connect again, and their hello starts the next process once this one is gone); what it held is let go
        of."""
        self.ending = True
        self.died = not (self.let_go or self._processes.stopping)
        while self._hashing:
            self._release_hashing()
        self.tokens.give_all()
        for pid in list(self.workers):
            self.end_worker(pid)
        for session in list(self.sessions.values()):
            session.hang_up(RESTARTED_CLOSE if self.died else GONE_CLOSE)
        self.sessions.clear()
        asyncio.get_running_loop().create_task(self._reap())

    def _letting_go(self) -> None:
        """The process lets go of its document (a sealed one is packed into its file): nobody new comes in, the next
        process waits for it, and it has ``ENDING_TIMEOUT`` for it instead of the watchdog's limits."""
        self.ending = True

        def too_long() -> None:
            if not self.let_go and not self.link.closed:
                self.kill(f"it took longer than {int(ENDING_TIMEOUT)} s to let go of its document")

        asyncio.get_running_loop().call_later(ENDING_TIMEOUT, too_long)

    def watch(self, settings: ProcessSettings, now: float) -> None:
        """The watchdog's look at the process (D1886): it is asked to answer from its loop again; one that has not for
        ``stall_log_seconds`` is logged (the process writes where its loop is stuck to the log itself), one that has
        not for ``stall_kill_seconds`` is killed. A process that is ending is left to ``ENDING_TIMEOUT``."""
        if self.ending:
            return
        quiet = now - self.answered
        if quiet >= settings.stall_kill_seconds:
            self.kill(f"the watchdog: its loop did not answer for {int(quiet)} s")
            return
        if quiet >= settings.stall_log_seconds and not self.stalled:
            self.stalled = True
            log.warning("the loop of %s/%s has not answered for %d s", self.app, self.doc_id, int(quiet))
        elif quiet < settings.stall_log_seconds and self.stalled:
            self.stalled = False
            log.warning("the loop of %s/%s answers again", self.app, self.doc_id)
        self.tell("beat", log_after=settings.stall_log_seconds)

    def kill(self, why: str) -> None:
        """End the process by force (the watchdog, D1886): a death."""
        self.killed_for = why
        with contextlib.suppress(OSError, ValueError):
            self.process.kill()

    async def _reap(self) -> None:
        """Wait for the process to be gone, count it with the supervisor if it died, and only then let the next
        process of the document start (``DocumentProcesses.process_for`` waits for :attr:`ended`)."""
        try:
            await asyncio.to_thread(self.process.join, ENDING_TIMEOUT)
            if self.process.is_alive():
                log.warning("the process of %s/%s did not end; it is stopped", self.app, self.doc_id)
                self.process.kill()
                await asyncio.to_thread(self.process.join)
            if self.died:
                self._processes.supervisor.died(self.app, self.doc_id, self.how())
            elif self.process.exitcode not in (0, None):
                log.warning("the process of %s/%s ended with %s", self.app, self.doc_id, self.process.exitcode)
        finally:
            self._processes.forget(self)
            if not self.ended.done():
                self.ended.set_result(None)

    def how(self) -> str:
        """How the process ended, for the log."""
        if self.killed_for:
            return self.killed_for
        code = self.process.exitcode
        if code is not None and code < 0:
            with contextlib.suppress(ValueError):
                return f"signal {signal.Signals(-code).name}"
        return f"exit code {code}" if code else "its link closed"


class DocumentProcesses:
    """The document processes of one server (see the module docstring). ``method`` is how they start
    (``document_process.start_method``), ``models`` the document models of the server's apps (``module:Class``).

    **The warm spare (D1890).** Where a document process is started from nothing (Windows: no forkserver, about half
    a second to import what it needs), the server keeps one started ahead, idle, with no document: the next document
    takes it over, and the next spare starts behind it. Where processes are forked from the forkserver (Linux, macOS:
    10-40 ms) there is none: it would hold its memory for nothing. ``spare`` says otherwise, for a test."""

    def __init__(
        self,
        models: Iterable[str],
        *,
        method: str | None = None,
        most_open: int = DEFAULT_MOST_OPEN_DOCUMENTS,
        clock: Callable[[], float] = time.monotonic,
        spare: bool | None = None,
        supervisor: Supervisor | None = None,
        watch: ProcessSettings | None = None,
        jobs: JobSettings | None = None,
    ):
        models = tuple(models)
        self.method = method or start_method()
        self.context = context_for(self.method, models)  # before anything starts a process (document_process)
        self._preload = () if self.method == FORKSERVER else modules_of(models)
        self.clock = clock
        self.supervisor = supervisor or Supervisor(None)
        self.watch = watch or ProcessSettings()  # changed on the settings pages; read at every beat
        self._watchdog: asyncio.Task[None] | None = None
        self.most_open = most_open  # the most documents open at once (D1888)
        self._room = asyncio.Lock()  # one start at a time past the check of the limit
        self.numbers = itertools.count(1)
        self.hashing = asyncio.Semaphore(2)  # the gateway's, once a person entered (``Guards.hashing``, SEC-03)
        self.jobs = jobs or JobSettings()  # how the heavy jobs of every document run (D1882)
        self.tokens = LocalTokens(self.jobs.heavy_jobs)  # how many run at once on the server: held here
        self._running: dict[tuple[str, str], RunningDocument] = {}
        self._locks: dict[tuple[str, str], asyncio.Lock] = {}
        self.hosts: dict[str, ProcessHost] = {}  # by app: each answers its documents' calls (``document_calls``)
        self.stopping = False
        self.keeps_spare = self.method == SPAWN if spare is None else spare
        self._models = models
        #: whether the forkserver reads the language packages once for every text (``share_languages``)
        self.shares_languages = False
        self._spare: asyncio.Task[tuple[BaseProcess, Connection]] | None = None

    def share_languages(self, folder: Path) -> None:
        """Have the forkserver read the language packages in ``folder`` before it forks the first document process,
        so every text shares them instead of reading 140 MB of its own (the owner, 2026-12-06). Only where processes
        are forked, and only before the first one starts: the forkserver loads what it was asked to when it starts.
        Elsewhere (Windows) a text's process reads them itself when its glasses first read."""
        if self.method != FORKSERVER or self.shares_languages:
            return
        if not share_languages_in_forkserver(self.context, self._models, folder):
            log.warning("the forkserver runs already: each text reads the language packages itself")
            return
        self.shares_languages = True

    async def answer(self, running: RunningDocument, name: str, args: dict) -> object:
        """The answer to a call of the process ``running``: the AI's model, the server's fonts and its templates
        (``document_calls``), each as the host of its app has them."""
        host = self.hosts[running.app]
        if name == "ai_answer":
            return await document_calls.answer_ai(host, args, document=f"{running.app}/{running.doc_id}")
        if name == "font_admin":
            return document_calls.answer_font_admin(host, args)
        if name == "font_add":
            return await document_calls.answer_font_add(host, args)
        if name == "font_get":
            return await document_calls.answer_font_get(host, running, args)
        if name == "template":
            return document_calls.answer_template(host, args)
        raise CallRefused("internal", "unknown", f"no call {name!r}")

    # -- which are running --------------------------------------------------------------------------------------------
    def running(self, app: str, doc_id: str) -> RunningDocument | None:
        """The process of the document, if it runs and is not ending."""
        found = self._running.get((app, doc_id))
        return found if found is not None and not found.ending else None

    def of(self, app: str) -> list[RunningDocument]:
        """The processes of ``app``'s documents that run and are not ending."""
        return [r for (a, _), r in self._running.items() if a == app and not r.ending]

    def all(self) -> list[RunningDocument]:
        """The processes of every app's documents that run and are not ending."""
        return [r for r in self._running.values() if not r.ending]

    @property
    def count(self) -> int:
        """How many document processes run now, ending ones too (they hold their memory until they are gone)."""
        return len(self._running)

    def forget(self, running: RunningDocument) -> None:
        """``running`` is gone."""
        key = (running.app, running.doc_id)
        if self._running.get(key) is running:
            del self._running[key]

    # -- starting and ending ------------------------------------------------------------------------------------------
    async def process_for(self, app: str, doc_id: str, plan: Callable[[], DocumentPlan]) -> RunningDocument:
        """The process of the document, started with ``plan()`` if none runs. One that is ending is waited for
        first: the next process opens the document only once the last one has let go of it."""
        if self.stopping:
            raise HubError("unavailable", msg("the server is stopping"))
        key = (app, doc_id)
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            current = self._running.get(key)
            if current is not None and not current.ending:
                return current
            if current is not None:
                await current.ended
            self.refuse_if_held(app, doc_id)
            async with self._room:
                await self._make_room()
                running = await self._start(app, doc_id, plan())
                self._running[key] = running
            return running

    def refuse_if_held(self, app: str, doc_id: str) -> None:
        """``HubError('held')`` (``protocol.HELD_CLOSE``) for a document the supervisor holds closed (D1886)."""
        if self.supervisor.is_held(app, doc_id):
            raise HubError(
                "held",
                msg("this document cannot be opened right now; the administrator has been told"),
            )

    async def _make_room(self) -> None:
        """Below the most documents open at once (D1888): the idle document unused longest is unloaded first, its
        process ends (a sealed document is packed); ``HubError('unavailable')`` (1013) if none is idle."""
        refused: set[int] = set()
        while self.count >= self.most_open:
            idle = sorted(
                (r for r in self._running.values() if r.idle and id(r) not in refused),
                key=lambda running: running.last_used,
            )
            if not idle:
                raise HubError(
                    "unavailable",
                    msg("this server has {limit} documents open, the most it may at once", limit=self.most_open),
                )
            unused = idle[0]
            try:
                ended = bool(await asyncio.wait_for(unused.link.call("end"), END_WAIT))
            except (LinkClosed, CallFailed):
                ended = True  # it is gone already
            except TimeoutError:  # stuck: it must not hold up every document that wants to open (S5, #709)
                unused.kill(f"it did not end within {END_WAIT:g} s to make room for another document")
                ended = True
            if ended:
                log.info("unloaded %s/%s to make room for another document", unused.app, unused.doc_id)
                await unused.ended
            else:
                refused.add(id(unused))  # somebody came in after all

    async def _start(self, app: str, doc_id: str, plan: DocumentPlan) -> RunningDocument:
        taken = await self._take_spare()
        if taken is None:
            taken = await asyncio.to_thread(start, self.context, self._preload, f"claudia-{app}-{doc_id}")
        self._start_spare()
        running = RunningDocument(self, app, doc_id, *taken)
        running.start(plan)
        return running

    # -- the watchdog (D1886) -----------------------------------------------------------------------------------------
    def start(self) -> None:
        """What runs while the server does: the watchdog, and the spare where the server keeps one (the first person
        need not wait). Every app's host calls it; it starts once."""
        self._start_spare()
        if self._watchdog is None:
            self._watchdog = asyncio.get_running_loop().create_task(self._watch())

    async def _watch(self) -> None:
        while not self.stopping:
            now = self.clock()
            for running in list(self._running.values()):
                if not running.link.closed and not running.process.is_alive():
                    # Its link did not say so: a copy of its end of the pipe outlived it (seen on Windows, #746). It
                    # has ended all the same, and closing the link makes it the death it is.
                    log.warning("the process of %s/%s has ended without its link closing", running.app, running.doc_id)
                    running.link.close()
                    continue
                running.watch(self.watch, now)
            await asyncio.sleep(BEAT)

    # -- the warm spare (D1890) ---------------------------------------------------------------------------------------

    def _start_spare(self) -> None:
        if self.keeps_spare and self._spare is None and not self.stopping:
            self._spare = asyncio.get_running_loop().create_task(
                asyncio.to_thread(start, self.context, self._preload, "claudia-spare")
            )

    async def _take_spare(self) -> tuple[BaseProcess, Connection] | None:
        """The spare, if there is one and it is alive (one still loading what it needs is taken too: it is ahead of a
        new one); ``None`` otherwise."""
        waiting, self._spare = self._spare, None
        if waiting is None:
            return None
        try:
            process, connection = await waiting
        except Exception:
            log.exception("the spare document process could not be started")
            return None
        if not process.is_alive():
            connection.close()
            return None
        return process, connection

    async def _end_spare(self) -> None:
        taken = await self._take_spare()
        if taken is None:
            return
        process, connection = taken
        connection.close()  # it sees the main process gone, and ends: it holds no document
        await asyncio.to_thread(process.join, ENDING_TIMEOUT)
        if process.is_alive():
            process.kill()

    async def stop(self) -> None:
        """End every document process: each lets go of its document (a sealed one is packed into its file); and the
        spare."""
        self.stopping = True
        if self._watchdog is not None:
            self._watchdog.cancel()
        await self._end_spare()
        everyone = list(self._running.values())
        for running in everyone:
            running.link.close()  # the process sees the main process gone, and ends
        for running in everyone:
            await running.ended


@dataclass
class _HostState:
    """What a :class:`ProcessHost` is told while the server runs: whether its app has an ai, and how documents add
    fonts to the server and get them from font sources."""

    ai_on: bool = False
    server_fonts: ServerFonts | None = None
    getter: FontGetter | None = None
    languages: LanguageService | None = None


@dataclass(frozen=True)
class ProcessHost(Module):
    """An app whose open documents each run in a process of their own (see the module docstring). ``hub`` is the
    app's store, as the main process needs it: what is stored, never what is open (it opens no document).
    ``plan`` is what a document process of the app starts from, ``kdf`` the cost of hashing for a document made
    now, ``desk`` the server's AI providers and ``tools`` the tools registered for containers now."""

    processes: DocumentProcesses = field(kw_only=True)
    plan: DocumentPlan = field(kw_only=True)
    kdf: Callable[[], KdfParams | None] = field(default=lambda: None, kw_only=True)
    desk: ProviderDesk | None = field(default=None, kw_only=True)
    tools: Callable[[], dict[str, object]] = field(default=dict, kw_only=True)
    state: _HostState = field(default_factory=_HostState, kw_only=True)

    in_this_process = False

    def __post_init__(self) -> None:
        self.processes.hosts[self.app] = self

    # -- what the store knows (Q5 of #707) ----------------------------------------------------------------------------
    def exists(self, doc_id: str) -> bool:
        """Whether the document is stored, or open in its process (one just made may not be in a file yet)."""
        return self.processes.running(self.app, doc_id) is not None or self.hub.exists(doc_id)

    def listing(self) -> list[dict]:
        """The app's documents, as the store has them; who is online, from the windows of each one's process."""
        found = self.hub.listing()
        for entry in found:
            running = self.processes.running(self.app, entry["id"])
            entry["online"] = len(running.people) if running is not None else 0
        return found

    async def place(self, doc_id: str, data: bytes) -> None:
        """Take a Claudia file in as the document ``doc_id``, as it is (D442); not over a document open now."""
        if self.processes.running(self.app, doc_id) is not None:
            raise HubError("bad_request", msg("{id} is here already", id=doc_id))
        await self.hub.place(doc_id, data)

    # -- what is open: in the document's process ----------------------------------------------------------------------
    def shared(self) -> Shared:
        """What a document process holds of the server's own now (``document_plan.Shared``)."""
        server_fonts, getter = self.state.server_fonts, self.state.getter
        return Shared(
            catalogue=self.hub.font_catalogue(),
            takes_fonts=server_fonts is not None,
            server_name=server_fonts.name() if server_fonts is not None else None,
            getting={"on": getter.on, "limit": getter.limit} if getter is not None else None,
            ai=desk_state(self.desk) if self.state.ai_on and self.desk is not None else None,
            tools=self.tools(),
            jobs=self.processes.jobs,
            **_languages_of(self.state.languages),
        )

    def _plan_now(self) -> DocumentPlan:
        memory = self.processes.watch.memory_mib * 1024 * 1024
        forked = self.processes.method == FORKSERVER  # its workers come from the server's forkserver too (D1966)
        return replace(self.plan, kdf=self.kdf(), shared=self.shared(), memory=memory, workers_from_server=forked)

    async def enter(
        self, hello: Hello, guards: Guards, on_admitted: Callable[[], object] = lambda: None
    ) -> Entered | None:
        """Let the person of ``hello`` into the document, in its process (``app_host.AppHost.enter``). What the
        server's logins share stays here: one new document at a time, and the room for it (``max_documents``, over
        every app), checked before the process is asked; the cap on hashing, which the process asks for
        (``hash``)."""
        self.processes.hashing = guards.hashing
        doc_id = self.hub.check_id(hello.doc_id)
        making = hello.params.get("create") is True and hello.may_create and not self.exists(doc_id)
        async with guards.creating if making else contextlib.nullcontext():
            if making and not self.exists(doc_id) and self.hub.allow_create:
                await self.hub.ensure_room()  # before any hashing or disk: a refused document costs nothing
            answer, running = await self._enter(hello, on_admitted)
        if answer is None:
            return None
        if answer["created"]:
            self.hub.note_made(doc_id)
            if hello.upload is not None:
                guards.take_upload(hello.upload.token)
        account = Account(answer["user"], answer["role"])
        connect = running.connect(answer["ticket"], account.user, hello.locale)
        return Entered(account, bool(answer["created"]), answer.get("imported"), connect)

    async def _enter(self, hello: Hello, on_admitted: Callable[[], object]) -> tuple[dict | None, RunningDocument]:
        for _ in range(3):  # a process that was ending when it was asked: the next one is asked
            running = await self.processes.process_for(self.app, hello.doc_id, self._plan_now)
            try:
                return await running.enter(hello, on_admitted), running
            except CallFailed as failed:
                if failed.kind != "ending":
                    raise _refusal(failed) from failed
            except LinkClosed as exc:
                log.warning("the process of %s/%s ended while a person entered", self.app, hello.doc_id)
                await running.ended  # counted with the supervisor
                self.processes.refuse_if_held(self.app, hello.doc_id)
                raise HubError(
                    "restarted", msg("{id} had to be started again: connect again", id=hello.doc_id)
                ) from exc
        raise HubError("unavailable", msg("{id} is being closed: try again in a moment", id=hello.doc_id))

    async def admit(
        self, doc_id: str, credentials: Credentials, create: bool, may_create: bool, guards: Guards
    ) -> tuple[Account | None, bool]:
        """The account of a person, making the document for them if allowed (``app_host.AppHost.admit``): they
        enter it without a window, and the process forgets the window it kept ready for them."""
        params = {"user": credentials.user, "password": credentials.password, "create": create}
        entered = await self.enter(Hello(doc_id, params, DEFAULT_LOCALE, may_create), guards)
        if entered is None:
            return None, False
        entered.connect(lambda _text: None, lambda _code: None).close()
        return entered.account, entered.created

    def tell_open_documents(self, kind: str, data: dict) -> None:
        """Send the event ``kind`` to every window of every open document of this app, each in its process. When the
        server's fonts changed, each process gets the new catalogue first, so that what the windows then ask finds
        it."""
        if kind == SERVER_FONTS_CHANGED:
            self.share()
        for running in self.processes.of(self.app):
            running.tell("tell", kind=kind, data=data)

    def use_ai(self, factory: Callable[[], Ai] | None) -> None:
        """Who answers ``@ai``: the processes running now are told at once (in one process every document asks the
        same desk), the ones started later get it with their plan."""
        self.state.ai_on = factory is not None
        self.share()

    def use_server_fonts(self, server_fonts: ServerFonts | None, getter: FontGetter | None) -> None:
        """Where a document adds fonts to this server (D1057) and gets them from font sources (D1802): here, in the
        main process; a document process asks for both (``document_calls``)."""
        self.state.server_fonts, self.state.getter = server_fonts, getter
        self.share()

    def use_languages(self, languages: LanguageService) -> None:
        """What the glasses of this app's texts read with (E17.6): a text's process reads the same packages, which
        the forkserver reads once for all of them where processes are forked (the owner, 2026-12-06)."""
        self.state.languages = languages
        if languages.languages.packages:  # nothing to share without packages: the glasses read nothing then
            self.processes.share_languages(languages.folder)
        self.share()

    async def open_documents_asking_for(self, families: Collection[str]) -> int:
        """How many open documents of this app have a style that asks for one of ``families`` (D1805), each asked in
        its process."""
        counted = 0
        for running in self.processes.of(self.app):
            with contextlib.suppress(LinkClosed, CallFailed):
                counted += int(await running.link.call("asking_for", families=sorted(families)))
        return counted

    def share(self) -> None:
        """Send every running process of this app what it holds of the server's own now (:meth:`shared`)."""
        shared = self.shared()
        for running in self.processes.of(self.app):
            running.tell("shared", shared=shared)

    async def start(self) -> None:
        """Start the store's housekeeping, and the spare document process where the server keeps one (D1890)."""
        self.processes.start()
        await self.hub.start()

    async def stop(self) -> None:
        """End the processes of the server's documents, then the store's housekeeping."""
        await self.processes.stop()
        await self.hub.stop()


def _languages_of(languages: LanguageService | None) -> dict:
    """What ``Shared`` says of the server's language service (none: no glasses read)."""
    if languages is None:
        return {}
    detectors = languages.detectors_folder
    return {
        "languages": str(languages.folder),
        "detectors": None if detectors is None else str(detectors),
        "writing": languages.writing(),
    }


def _refusal(failed: CallFailed) -> Exception:
    """What the gateway answers for a refusal of the document's process, as it would have in one process."""
    message = decode_text(failed.message)
    if failed.kind == "auth":
        return AuthRefused(message)
    if failed.kind == "value":
        return ValueError(message)
    if failed.kind == "hub":
        return HubError(failed.code, message)
    return HubError("internal", msg("internal server error"))


def desk_state(desk: ProviderDesk) -> dict:
    """What a document process needs of the server's ``ProviderDesk`` to decide who answers a question
    (``document_calls.LinkedDesk``): the provider, whether Claude is approved, and of each runner its name and whether
    what it is asked leaves this computer."""

    def runner(found: Any) -> dict | None:  # noqa: ANN401 - a ModelRunner
        return None if found is None else {"name": found.name, "remote": bool(found.remote), "key": id(found)}

    return {
        "provider": desk.provider,
        "approved": desk.approved,
        "local": runner(desk.local),
        "claude": runner(desk.claude),
    }
