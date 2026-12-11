"""A document process: one open document of a server, in a process of its own (E3.15 S3, D1880).

The main process starts it (``document_host``) and talks to it over one link (``document_link``, D1887). What it does
is what the main process did for the document before: the login and the document's key stay here (D1881), so do the
document's hub, its windows, its journal and its ai; the main process only passes the windows' frames through.

Its life:

1. It starts with nothing but the link, loads what it is told to (on Windows, where it is started from nothing, that
   is where its time goes, D1890), and waits for ``start``: the plan of its app (``document_plan.DocumentPlan``) and
   the id of its document.
2. It answers ``enter`` (a person's hello: the login, making the document, an import) with the account let in and a
   ticket, and ``connect`` with the window of that ticket: from then on frames with the window's number go to it.
3. It ends when its document is unloaded (nobody used it for the hub's ``idle_unload``, or the main process asked it
   to make room, ``end``), when nobody came in after it started, or when the main process is gone. Before it ends it
   lets go of the document (a sealed store packs it into its file) and says ``ending``, so that the main process starts
   the next process for the document only after that.
"""

from __future__ import annotations

import asyncio
import contextlib
import faulthandler
import importlib
import logging
import signal
from multiprocessing.connection import Connection
from pathlib import Path
from typing import TYPE_CHECKING

from .app_host import Entered, Guards, Session, enter_here, greeting
from .apps import spec_of
from .auth import AuthRefused
from .document_calls import LinkedDesk, LinkedFontGetter, LinkedServerFonts, LinkedTemplates, LinkedTokens
from .document_link import CallRefused, Frame, Link
from .document_plan import NO_ROOM_CHECK, DocumentPlan, Shared, load_model_spec
from .hub import Hub, HubError
from .memory_cap import cap_process

if TYPE_CHECKING:
    from .auth import UserDirectory

log = logging.getLogger("claudia_server")

#: The close codes of a refusal when a window cannot be opened (as ``app._CLOSE``, which this process does not load).
_CLOSE = {"not_found": 4404, "bad_request": 4400, "unavailable": 1013, "internal": 1011, "sealed": 4423}


def run(connection: Connection, preload: tuple[str, ...] = ()) -> None:
    """The document process's ``target``: load ``preload`` (the modules of the apps), then serve until the end.

    Ctrl+C in the server's terminal reaches every process of it; a document process leaves it to the main process,
    which ends its documents' processes in order as it stops (each packs its document first). A crash writes where
    each thread was to the server's log (its standard error) before the process dies (D1886)."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    faulthandler.enable()
    for name in preload:
        importlib.import_module(name)
    asyncio.run(DocumentSide(connection).serve())


class _Window:
    """A window of the document: its session, and its frames in the order they came, handled one after another as the
    main process's socket loop does (``app._Live``)."""

    def __init__(self, session: Session):
        self.session = session
        self.inbox: asyncio.Queue[str | bytes | None] = asyncio.Queue()
        self.task = asyncio.get_running_loop().create_task(self._serve())

    async def _serve(self) -> None:
        try:
            while (frame := await self.inbox.get()) is not None:
                await self.session.handle(frame)
        finally:
            self.session.close()


class DocumentSide:
    """The document process's end (see the module docstring)."""

    def __init__(self, connection: Connection):
        self.link = Link(
            connection,
            trusted_peer=True,
            on_frame=self._frame,
            on_message=self._message,
            answer=self._answer,
            on_closed=self._main_gone,
        )
        self.plan: DocumentPlan | None = None
        self.doc_id = ""
        self.hub: Hub | None = None
        self.directory: UserDirectory | None = None
        self.shared = Shared()
        self._started = asyncio.Event()
        self._done = asyncio.Event()
        self._ending = False
        self._entering = 0
        self._asked = False  # whether anybody came in yet: until then the process waits for its first person
        self._tickets: dict[int, Entered] = {}
        self._next_ticket = 1
        self._windows: dict[int, _Window] = {}
        # the server's cap on hashing (SEC-03) is the main process's, over every document process: asked for here
        self._guards = Guards(hashing=_LinkedHashing(self.link))  # type: ignore[arg-type]
        self._desk: LinkedDesk | None = None
        self._getter: LinkedFontGetter | None = None
        self.log_after = 5.0  # the watchdog's: how long the loop may be stuck before it says where (D1886)

    # -- the life of the process --------------------------------------------------------------------------------------
    async def serve(self) -> None:
        """Serve the document until the process ends (see the module docstring)."""
        self.link.start()
        alarm = asyncio.get_running_loop().create_task(self._alarm())
        try:
            await self._started.wait()
            if self.hub is not None:
                await self.hub.start()
                watching = asyncio.get_running_loop().create_task(self._watch())
                await self._done.wait()
                watching.cancel()
        finally:
            await self._end()
            alarm.cancel()
            faulthandler.cancel_dump_traceback_later()

    async def _alarm(self) -> None:
        """Say where the loop is stuck if it is (D1886): a timer outside the loop writes every thread's stack to the
        log once the loop has not put it off for ``log_after`` seconds, as the main process's watchdog logs the stall.
        """
        while True:
            faulthandler.dump_traceback_later(self.log_after, repeat=False)
            await asyncio.sleep(1.0)

    async def _watch(self) -> None:
        """End once the document is not open any more and nobody is coming in (see the module docstring)."""
        assert self.plan is not None and self.hub is not None
        while not self._done.is_set():
            await asyncio.sleep(self.plan.sweep_interval)
            if self._asked and not (
                self._entering or self._windows or self._tickets or self.hub.is_loaded(self.doc_id)
            ):
                self._done.set()

    async def _end(self) -> None:
        self._ending = True
        for window in list(self._windows.values()):
            window.inbox.put_nowait(None)
        for window in list(self._windows.values()):
            with contextlib.suppress(Exception):
                await window.task
        self._windows.clear()
        if self.hub is not None:
            with contextlib.suppress(Exception):
                self.link.send("letting_go", doc=self.doc_id)  # the watchdog leaves it to the time it has for this
            try:
                await self.hub.stop()  # lets go of the document: a sealed store packs it into its file
            except Exception:
                log.exception("the document process could not let go of %s", self.doc_id)
        with contextlib.suppress(Exception):
            self.link.send("ending", doc=self.doc_id)
        self.link.close()

    def _main_gone(self) -> None:
        self._started.set()
        self._done.set()

    # -- from the main process ----------------------------------------------------------------------------------------
    def _start(self, plan: DocumentPlan, doc_id: str) -> None:
        self.plan, self.doc_id, self.shared = plan, doc_id, plan.shared
        if plan.memory:
            cap_process(plan.memory)  # before the document is opened (D1886); a worker of the server's sets its own
        provider, directory = plan.storage()
        model = load_model_spec(plan.model)
        from .apps.registry import methods_for  # noqa: PLC0415 - loaded by the forkserver already

        options: dict = {} if plan.import_memory is None else {"import_memory": plan.import_memory}
        templates = LinkedTemplates(self.link)
        hub = Hub(
            provider,
            methods=methods_for(model, shapes=plan.shapes),
            limits=plan.limits,
            allow_create=plan.allow_create,
            max_documents=NO_ROOM_CHECK,
            idle_unload=plan.idle_unload,
            edit_timeout=plan.edit_timeout,
            max_connections=plan.max_connections,
            sweep_interval=plan.sweep_interval,
            tokens=LinkedTokens(self.link),  # the server's, held by the main process (D1882)
            jobs=plan.shared.jobs,
            renderings=plan.renderings(self.shared),
            font_catalogue=lambda: self.shared.catalogue,
            template_library=lambda: templates,  # the server's, kept by the main process (#746)
            directory=directory,
            **options,
        )
        if plan.workers_from_server:  # the main process starts them from the server's forkserver (D1966)
            from .document_worker import LinkedWorkerPool  # noqa: PLC0415

            hub.make_pool = lambda: LinkedWorkerPool(self.link)  # type: ignore[assignment, return-value]
        self.hub, self.directory = hub, directory
        self._serve_ai(model)
        self._serve_languages(plan.app)
        if self.shared.takes_fonts:
            hub.server_fonts = LinkedServerFonts(self.link, self.shared)  # type: ignore[assignment]
        if self.shared.getting is not None:
            self._getter = LinkedFontGetter(self.link, self.shared)
            hub.font_getter = self._getter  # type: ignore[assignment]
        self._started.set()

    def _serve_languages(self, app: str) -> None:
        """What the glasses of a text read with (E17.6): the server's language packages. Where the process was forked
        the forkserver has read them already, and it takes them as they are (``_shared_languages``); otherwise (Windows,
        or a forkserver started before the server knew its packages) it reads them itself when its glasses first read.
        Only an app whose spec says so wears glasses."""
        folder = self.shared.languages
        spec = spec_of(app)
        if spec is None or not spec.wears_glasses or folder is None or self.hub is None:
            return
        from claudia_language import load_detectors  # noqa: PLC0415 - a text's process loads it, no other

        from . import _shared_languages as preloaded  # noqa: PLC0415 - what the forkserver read, if it did
        from .languages import LanguageService  # noqa: PLC0415

        shared = self.shared
        detectors, left_out = load_detectors(shared.detectors)  # the built-in ones and the server's own (D1856)
        if preloaded.LANGUAGES is not None and Path(folder) == preloaded.FOLDER:
            detectors.update(preloaded.DETECTORS or {})  # the built-in ones the forkserver warmed: shared too
            languages = preloaded.LANGUAGES
            service = LanguageService(
                languages, Path(folder), detectors=detectors, left_out=left_out, settings=lambda: shared.writing
            )
        else:
            service = LanguageService.from_folder(
                folder, detectors=detectors, left_out=left_out, settings=lambda: shared.writing
            )
        self.hub.languages = service

    def _serve_ai(self, model: type) -> None:
        """The document's ai, if its app has one now: its engine here, its model's answers from the main process
        (``document_calls``)."""
        if self.shared.ai is None or self.hub is None:
            return
        from .apps.registry import routed_ai_for  # noqa: PLC0415 - loaded by the forkserver already

        self._desk = LinkedDesk(self.link, self.shared.ai)
        self.hub.ai_factory = routed_ai_for(model, self._desk)

    def _message(self, message: dict) -> None:
        op = message.get("op")
        if op == "start":
            self._start(message["plan"], message["doc"])
        elif op == "connect":
            self._connect(message["ticket"], message["sid"], message["request"])
        elif op == "close":
            window = self._windows.pop(message["sid"], None)
            if window is not None:
                window.inbox.put_nowait(None)
        elif op == "forget":
            self._tickets.pop(message["ticket"], None)
        elif op == "tell":
            if self.hub is not None:
                self.hub.tell_open_documents(message["kind"], message["data"])
        elif op == "shared":
            self._share(message["shared"])
        elif op == "beat":  # the watchdog's (D1886): answered from this loop, so only while it runs
            self.log_after = float(message.get("log_after", self.log_after))
            self.link.send("beat")
        elif op == "font_progress":
            if self._getter is not None:
                self._getter.heard(message)
        else:
            log.warning("a document process was sent %r, which it does not know", op)

    def _share(self, shared: Shared) -> None:
        """Take what the server holds now (``document_plan.Shared``); what reads it reads it through this process's
        own object, so it is changed in place."""
        for name, value in vars(shared).items():
            setattr(self.shared, name, value)
        if self.hub is not None:
            self.hub.use_jobs(shared.jobs)  # its tokens are the main process's: only how its jobs run changes
        if self._desk is not None and shared.ai is not None:
            self._desk.take(
                shared.ai
            )  # who answers changed for the document open here, as for every one in one process

    def _frame(self, frame: Frame) -> None:
        window = self._windows.get(frame.sid)
        if window is not None:
            window.inbox.put_nowait(frame.data)

    async def _answer(self, name: str, args: dict) -> object:
        if name == "enter":
            return await self._enter(args["hello"], args["enter"])
        if name == "end":
            return self._end_if_idle()
        if name == "asking_for":
            return 0 if self.hub is None else self.hub.open_documents_asking_for(args["families"])
        raise CallRefused("internal", "unknown", f"no call {name!r}")

    # -- entering and the windows -------------------------------------------------------------------------------------
    async def _enter(self, hello, enter: int) -> dict | None:  # noqa: ANN001 - app_host.Hello
        """Let the person of ``hello`` in: ``{"ticket", "user", "role", "created", "imported"}``, ``None`` for wrong
        credentials; a refusal is a :class:`CallRefused` of the kind the gateway answers it as."""
        if self._ending or self.hub is None or self.directory is None or hello.doc_id != self.doc_id:
            raise CallRefused("ending", "ending", "this document process is ending")
        self._asked = True
        self._entering += 1
        try:
            entered = await enter_here(
                self.hub,
                self.directory,
                hello,
                self._guards,
                lambda: self.link.send("admitted", enter=enter),
            )
        except HubError as exc:
            raise CallRefused("hub", exc.code, exc.message) from exc
        except AuthRefused as exc:
            raise CallRefused("auth", "unauthorized", str(exc.args[0]) if exc.args else "") from exc
        except ValueError as exc:
            from .i18n import message_of  # noqa: PLC0415

            raise CallRefused("value", "bad_request", message_of(exc)) from exc
        finally:
            self._entering -= 1
        if entered is None:
            return None
        ticket, self._next_ticket = self._next_ticket, self._next_ticket + 1
        self._tickets[ticket] = entered
        account = entered.account
        return {
            "ticket": ticket,
            "user": account.user,
            "role": account.role,
            "created": entered.created,
            "imported": entered.imported,
        }

    def _connect(self, ticket: int, sid: int, request_id: object) -> None:
        """Open the window ``sid`` on what entering gave ``ticket`` and greet it, in one step (``Session.greet``)."""
        entered = self._tickets.pop(ticket, None)
        if entered is None:
            self.link.send("hang_up", sid=sid, code=1011)
            return

        def send(text: str) -> None:
            self.link.send_frame(sid, text)

        def hang_up(code: int) -> None:
            self.link.send("hang_up", sid=sid, code=code)

        try:
            session = entered.connect(send, hang_up)
        except HubError as exc:
            self.link.send(
                "refused",
                sid=sid,
                request=request_id,
                code=exc.code,
                message=_text(exc.message),
                close=_CLOSE.get(exc.code, 1013),
            )
            return
        self._windows[sid] = _Window(session)
        session.greet(request_id, greeting(entered))

    def _end_if_idle(self) -> bool:
        """End the process now if nobody has a window on the document (the main process makes room, D1888)."""
        if self._windows or self._entering or self._tickets:
            return False
        self._done.set()
        return True


class _LinkedHashing:
    """The server's cap on hashing passwords at once (``Guards.hashing``, SEC-03), held by the main process: a slot
    is asked for before a password is hashed here and given back after, so that every document process together
    hashes no more than one process did."""

    def __init__(self, link: Link):
        self._link = link

    async def __aenter__(self) -> None:
        if not await self._link.call("hash"):
            raise HubError("unavailable", "the server is stopping")

    async def __aexit__(self, *_exc: object) -> None:
        self._link.send("hashed")


def _text(message: str) -> dict:
    from .document_link import encode_text  # noqa: PLC0415

    return encode_text(message)
