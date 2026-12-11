"""One server for several apps: the apps as modules, and which of them a request is for (D430, D431, D432).

A ``Module`` is one app on the server: its ``Hub`` (its open documents, its methods, its ai) and its
``UserDirectory`` (who may open its documents). A ``Suite`` is the modules of one server, in the order they were
given. It is what the HTTP and WebSocket routes (``app.py``) and the settings pages (``admin_api.py``) see: they ask it
for the module of an app, for the module that holds a document, and for the list of every app's documents.

Each module keeps its own hub, so everything a hub promises — one thread, one document served from it (D16) — holds
as it always did. What the modules share is decided here: one :class:`~claudia_server.hub.Room` counts the documents
of all of them against ``max_documents`` (D432).

Ids are unique per app, not per server (D431): ``notes`` can be a workbook and a text at once. An address that names
the app (``/api/<app>/docs/<id>/ws``) is never ambiguous; the old one without it uses ``Suite.locate`` and
``Suite.for_new``.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .app_host import Entered, Guards, Hello, admit_here, enter_here
from .auth import Account, Credentials, UserDirectory
from .hub import Hub, HubError, Room, StoredInfo
from .i18n import msg
from .protocol import Limits  # loaded with the hub anyway; here so that the reference can name it
from .server_settings import JobSettings, ProcessSettings
from .supervisor import Supervisor

if TYPE_CHECKING:
    from .admin_fonts import ServerFonts
    from .ai import Ai
    from .font_getting import FontGetter
    from .languages import LanguageService

#: The apps of the suite and the document model of each (``module:Class``), in the order a server hosts them by
#: default. The first is where the old address makes a document when nobody says which app (D431).
APP_MODELS: dict[str, str] = {
    "computes": "claudia_computes.model:WorkbookModel",
    "composes": "claudia_composes:TextModel",
    "creates": "claudia_creates:SlideModel",
}


@dataclass(frozen=True)
class Module:
    """One app on a server: the hub of its documents and the people of each of them. It is the ``app_host.AppHost``
    of an app whose documents are hosted in this process: what the gateway and the settings pages ask of the app,
    they ask of it (E3.15 S2, D1887)."""

    hub: Hub
    directory: UserDirectory

    #: Whether the app's documents are hosted in this process (``document_host.ProcessHost`` says not).
    in_this_process = True

    @property
    def app(self) -> str:
        """The app's name, ``DocumentModel.app`` of its documents, such as ``"computes"``."""
        return self.hub.app

    def exists(self, doc_id: str) -> bool:
        """Whether a document with this id is here, open or stored."""
        return self.hub.exists(doc_id)

    async def find(self, uid: str) -> StoredInfo | None:
        """The stored document with exactly this uid (D533), or ``None``."""
        return await self.hub.find(uid)

    def listing(self) -> list[dict]:
        """The app's documents (``Hub.listing``)."""
        return self.hub.listing()

    def describe_methods(self, limits: Limits) -> dict:
        """The app's protocol: its methods and events."""
        return self.hub.methods.describe(limits)

    async def place(self, doc_id: str, data: bytes) -> None:
        """Take a Claudia file in as the document ``doc_id``, as it is (D442)."""
        await self.hub.place(doc_id, data)

    async def enter(
        self, hello: Hello, guards: Guards, on_admitted: Callable[[], object] = lambda: None
    ) -> Entered | None:
        """Let the person of ``hello`` into the document (``app_host.AppHost.enter``)."""
        return await enter_here(self.hub, self.directory, hello, guards, on_admitted)

    async def admit(
        self, doc_id: str, credentials: Credentials, create: bool, may_create: bool, guards: Guards
    ) -> tuple[Account | None, bool]:
        """The account of a person, making the document for them if allowed (``app_host.AppHost.admit``)."""
        return await admit_here(self.hub, self.directory, doc_id, credentials, create, may_create, guards)

    def tell_open_documents(self, kind: str, data: dict) -> None:
        """Send the event ``kind`` to every window of every open document of this app."""
        self.hub.tell_open_documents(kind, data)

    def use_ai(self, factory: Callable[[], Ai] | None) -> None:
        """Who answers ``@ai`` in documents opened from now on."""
        self.hub.ai_factory = factory

    def use_server_fonts(self, server_fonts: ServerFonts | None, getter: FontGetter | None) -> None:
        """Where a document adds fonts to this server (D1057) and gets them from font sources (D1802)."""
        self.hub.server_fonts = server_fonts
        self.hub.font_getter = getter

    def use_languages(self, languages: LanguageService) -> None:
        """What the glasses of this app's texts read with (E17.6): the server's language service."""
        self.hub.languages = languages

    async def open_documents_asking_for(self, families: Collection[str]) -> int:
        """How many open documents have a style that asks for one of ``families`` (D1805)."""
        return self.hub.open_documents_asking_for(families)

    async def start(self) -> None:
        """Start the app's housekeeping."""
        await self.hub.start()

    async def stop(self) -> None:
        """Let go of the app's documents (a sealed store packs them) and of its worker pool."""
        await self.hub.stop()


class Suite:
    """The modules of one server, at least one, each app at most once.

    ``max_documents`` (default: the first hub's) bounds the documents of all modules together; the hubs are made to
    share one :class:`Room` for it, and the first hub's tokens of heavy jobs (D1882)."""

    def __init__(self, modules: Iterable[Module], *, max_documents: int | None = None):
        self._modules: dict[str, Module] = {}
        for module in modules:
            if module.app in self._modules:
                raise ValueError(f"a server hosts each app once, and {module.app} was given twice")
            self._modules[module.app] = module
        if not self._modules:
            raise ValueError("a server hosts at least one app")
        room = Room(max_documents if max_documents is not None else self.first.hub.max_documents)
        tokens = self.first.hub.tokens
        for module in self._modules.values():
            module.hub.share_room(room)
            module.hub.tokens = tokens  # one bound on heavy jobs per server, whatever the number of apps (D430)
            if module.hub.directory is None:
                module.hub.directory = module.directory  # owners add people to their documents through it
        self._room = room
        self.font_getter: FontGetter | None = None  # the server's one getter of fonts from font sources (D1802)
        self.languages: LanguageService | None = None  # what the glasses of its texts read with (E17.6)

    @classmethod
    def single(cls, hub: Hub, directory: UserDirectory) -> Suite:
        """The suite of a server with one app: what every server was before D430."""
        return cls([Module(hub, directory)])

    # -- the modules ------------------------------------------------------------------------------------------------
    def __iter__(self) -> Iterator[Module]:
        return iter(self._modules.values())

    @property
    def apps(self) -> tuple[str, ...]:
        """The apps this server hosts, in order."""
        return tuple(self._modules)

    @property
    def first(self) -> Module:
        """The first module, the one that answers when nobody says which app."""
        return next(iter(self._modules.values()))

    def module(self, app: str) -> Module | None:
        """The module of ``app``, or ``None`` if this server does not host it."""
        return self._modules.get(app)

    def locate(self, doc_id: str) -> Module | None:
        """The first module, in order, that holds a document with this id (open or stored); ``None`` if none does."""
        for module in self._modules.values():
            if module.exists(doc_id):
                return module
        return None

    async def find(self, uid: str) -> tuple[Module, StoredInfo] | None:
        """The module and the stored document with exactly this uid, looking in every module in order (D533);
        ``None`` if this server has none."""
        for module in self._modules.values():
            info = await module.find(uid)
            if info is not None:
                return module, info
        return None

    def for_new(self, app: str | None) -> Module:
        """The module a new document goes to when the address does not say: ``app`` if given, else the first.
        ``HubError('bad_request')`` for an app this server does not host."""
        if app is None:
            return self.first
        module = self._modules.get(app) if isinstance(app, str) else None
        if module is None:
            raise HubError("bad_request", msg("this server does not host {app}", app=str(app)))
        return module

    @property
    def in_this_process(self) -> bool:
        """Whether the documents of this server are hosted in its own process (``False``: each in a process of its
        own, ``--document-processes``, E3.15 S3)."""
        return self.first.in_this_process

    @property
    def hub_in_this_process(self) -> Hub:
        """The first app's hub, for callers that run in the server's own process and know one app (tests, tools).
        The gateway and the settings pages never use it: they ask a module (``app_host.AppHost``). A server whose
        documents run in processes of their own has no such hub: ``RuntimeError`` (Q8 of #707)."""
        if not self.in_this_process:
            raise RuntimeError(
                "this server runs each document in a process of its own (--document-processes): no document is "
                "hosted in the main process, so there is no hub of it to reach; ask the suite's modules instead"
            )
        return self.first.hub

    # -- what they share --------------------------------------------------------------------------------------------
    @property
    def limits(self) -> Limits:
        """The limits of a request, its size and its parts, which are the same for every app (the first app's)."""
        return self.first.hub.limits

    def share_settings(self) -> None:
        """The server's settings changed: a module whose documents run in processes of their own sends each of them
        what it holds of the server's own again (``document_host.ProcessHost.share``); one in this process reads them
        where they are anyway."""
        for module in self._modules.values():
            share = getattr(module, "share", None)
            if share is not None:
                share()

    def use_server_fonts(self, server_fonts: ServerFonts | None, getter: FontGetter | None) -> None:
        """Every app's documents add fonts to this server through ``server_fonts`` and get them through ``getter``,
        the server's one (D1802), which the settings pages ask too."""
        self.font_getter = getter
        for module in self._modules.values():
            module.use_server_fonts(server_fonts, getter)

    def use_languages(self, languages: LanguageService) -> None:
        """Every app's texts read with ``languages`` (E17.6): in this process, or in a process of their own, which
        reads the same packages (shared through the forkserver where processes are forked; D1965)."""
        self.languages = languages
        for module in self._modules.values():
            module.use_languages(languages)

    @property
    def max_documents(self) -> int:
        """The most documents the server holds, all apps together."""
        return self._room.max_documents

    @max_documents.setter
    def max_documents(self, value: int) -> None:
        self._room.max_documents = value

    @property
    def most_open_documents(self) -> int | None:
        """The most documents open at once (D1888), on a server whose documents run in processes of their own;
        ``None`` on one whose documents are in its own process, which has no such limit."""
        processes = getattr(self.first, "processes", None)
        return None if processes is None else processes.most_open

    @most_open_documents.setter
    def most_open_documents(self, value: int) -> None:
        processes = getattr(self.first, "processes", None)
        if processes is not None:
            processes.most_open = value

    def watch(self, settings: ProcessSettings) -> None:
        """How the supervisor watches the document processes from now on (D1886); nothing on a server whose documents
        are in its own process."""
        processes = getattr(self.first, "processes", None)
        if processes is not None:
            processes.watch = settings

    def use_jobs(self, jobs: JobSettings) -> None:
        """How the heavy jobs of the server's documents run from now on (D1882): how many at once, their limits. A
        server of document processes holds the tokens for all of them and sends each process the rest
        (:meth:`share_settings`)."""
        for module in self._modules.values():
            module.hub.use_jobs(jobs)
        processes = getattr(self.first, "processes", None)
        if processes is not None:
            processes.jobs = jobs
            processes.tokens.count = jobs.heavy_jobs
            self.share_settings()

    @property
    def supervisor(self) -> Supervisor | None:
        """The supervisor of the server's document processes (D1886); ``None`` on a server whose documents are in its
        own process."""
        processes = getattr(self.first, "processes", None)
        return None if processes is None else processes.supervisor

    def listing(self) -> list[dict]:
        """The documents of every app (``Hub.listing``), the most recently changed first."""
        found = [entry for module in self._modules.values() for entry in module.listing()]
        return sorted(found, key=lambda entry: (entry["modified"], entry["app"], entry["id"]), reverse=True)

    async def start(self) -> None:
        """Start every module's housekeeping."""
        for module in self._modules.values():
            await module.start()

    async def stop(self) -> None:
        """Stop every module: each lets go of its documents (a sealed store packs them) and of its worker pool."""
        for module in self._modules.values():
            await module.stop()
