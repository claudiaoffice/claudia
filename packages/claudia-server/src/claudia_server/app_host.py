"""The seam between the main process and an app's documents (E3.15 S2, D1887).

The main process keeps the sockets, the web app, the settings pages and the rules for letting a connection in (the
origin, the queue, the throttle of failed logins, the access secret). Everything about a document happens behind
this seam: a person enters a document with their first frame (``AppHost.enter``: the login, a recovery key, making
the document, an import), and the socket then talks to the :class:`Session` that entering gave. Besides that the main
process asks an app only what :class:`AppHost` lists: whether a document exists, the list, a lookup, a file placed as
it is, a word to every open window, the ai and the server's fonts to use.

Today ``suite.Module`` answers all of it in the same process (the functions at the end of this module). With S3 a
process of its own stands behind it (D1880), and the password, and with it the document's key, is checked there, never
in the main process (D1881).
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

from claudia_core import Import, LanguageError, Setup, normalize_language

from .auth import Account, Credentials, RecoverableDirectory
from .formats import CLAUDIA_EXPORT, Imported, import_within
from .hub import HubError
from .i18n import msg, translate
from .memory_cap import TooMuchMemory
from .original_history import original_lines
from .protocol import Limits  # loaded with the hub anyway; here so that the reference can name it
from .thing_names import naming_steps
from .workers import PoolBusy

if TYPE_CHECKING:
    from .admin_fonts import ServerFonts
    from .ai import Ai
    from .auth import UserDirectory
    from .font_getting import FontGetter
    from .hub import Connection, HostedDocument, Hub, StoredInfo
    from .uploads import Upload

log = logging.getLogger("claudia_server")


@dataclass(frozen=True)
class Hello:
    """A person's first frame, as the gateway read and checked it: the document, the frame's ``params`` (the name and
    password, a recovery key, ``create``, ``keep_original``), the language of the person, whether this server makes a
    document for them (it makes documents, and they gave its access secret if it has one), and the file they bring,
    with the description and tags they gave it, already tidied."""

    doc_id: str
    params: dict
    locale: str
    may_create: bool = False
    upload: Upload | None = None
    details: tuple[str, tuple[str, ...]] = ("", ())


@dataclass
class Guards:
    """What the logins of every app on one server share: at most ``hashing`` checks of a password at once, in threads
    (SEC-03); one new document at a time, so that the first to ask becomes its owner; and the gateway's desk of
    uploads, which lets go of a file once the document it became exists."""

    hashing: asyncio.Semaphore = field(default_factory=lambda: asyncio.Semaphore(2))
    creating: asyncio.Lock = field(default_factory=asyncio.Lock)
    take_upload: Callable[[str], object] = lambda _token: None


class Session(Protocol):
    """One window on one document, as the socket sees it: its welcome, the frames it sends (answered through the
    ``send`` it was connected with), and its end."""

    @property
    def broken(self) -> bool:
        """Whether the window can take no more frames (it was too slow, or it was let go)."""
        ...

    def greet(self, request_id: object, extra: dict) -> None:
        """Answer the window's hello (request ``request_id``) with its welcome, what it needs to start (who it is,
        where the document is, who else is here) together with ``extra``, before anything else it is sent. One step,
        so that a document in another process sends nothing to the window between its welcome and its answer."""
        ...

    async def handle(self, frame: str | bytes) -> None:
        """Process one request frame; exactly one answer is sent for it."""
        ...

    def close(self) -> None:
        """The window is gone."""
        ...


@dataclass(frozen=True)
class Entered:
    """A person let into a document: who they are, whether the document was just made for them, what their import
    made (for the welcome), and how to open a window on it: ``connect(send, hang_up)`` gives the :class:`Session`
    (``HubError('unavailable')`` if the document has as many windows as it may)."""

    account: Account
    created: bool
    imported: dict | None
    connect: Callable[[Callable[[str], None], Callable[[int], None]], Session]


@runtime_checkable
class AppHost(Protocol):
    """Everything the main process may ask of one app (D1887)."""

    @property
    def app(self) -> str:
        """The app's name, such as ``"computes"``."""
        ...

    def exists(self, doc_id: str) -> bool:
        """Whether a document with this id is here, open or stored."""
        ...

    async def find(self, uid: str) -> StoredInfo | None:
        """The stored document with exactly this uid (D533), or ``None``."""
        ...

    def listing(self) -> list[dict]:
        """The app's documents, as ``GET /api/docs`` lists them."""
        ...

    def describe_methods(self, limits: Limits) -> dict:
        """The app's protocol: its methods and events (``/api/<app>/protocol``)."""
        ...

    async def place(self, doc_id: str, data: bytes) -> None:
        """Take a Claudia file in as the document ``doc_id``, as it is (D442)."""
        ...

    async def enter(
        self, hello: Hello, guards: Guards, on_admitted: Callable[[], object] = lambda: None
    ) -> Entered | None:
        """Let the person of ``hello`` into the document, or ``None`` for missing or wrong credentials.
        ``on_admitted`` is called as soon as the credentials are found good, before the document is opened (the
        gateway's throttle of failed logins forgets the address then)."""
        ...

    async def admit(
        self, doc_id: str, credentials: Credentials, create: bool, may_create: bool, guards: Guards
    ) -> tuple[Account | None, bool]:
        """The account of a person with ``credentials``, making the document for them if ``create`` and
        ``may_create``, and whether it was just made."""
        ...

    def tell_open_documents(self, kind: str, data: dict) -> None:
        """Send the event ``kind`` to every window of every open document of this app."""
        ...

    def use_ai(self, factory: Callable[[], Ai] | None) -> None:
        """Who answers ``@ai`` from now on: documents opened later get theirs from ``factory``."""
        ...

    def use_server_fonts(self, server_fonts: ServerFonts | None, getter: FontGetter | None) -> None:
        """Where a document adds fonts to this server (D1057) and gets them from font sources (D1802)."""
        ...

    async def open_documents_asking_for(self, families: Collection[str]) -> int:
        """How many open documents have a style that asks for one of ``families`` (D1805)."""
        ...


def greeting(entered: Entered) -> dict:
    """What the answer to a hello says besides the welcome: whether the document was just made, and what the import
    that made it brought."""
    extra: dict = {"created": entered.created}
    if entered.imported is not None:
        extra["imported"] = entered.imported
    return extra


# -- in the same process: what ``suite.Module`` does ------------------------------------------------------------------
class LocalSession:
    """A :class:`Session` on a window of a document hosted in this process: a ``hub.Connection``. Before a frame is
    handled, the slow hashing it needs is done in a thread, behind the same cap as the logins (SEC-21, SEC-03), so
    that the event loop, and every other window with it, goes on."""

    def __init__(self, connection: Connection, hashing: asyncio.Semaphore):
        self._connection = connection
        self._hashing = hashing

    @property
    def broken(self) -> bool:
        """Whether the window can take no more frames."""
        return self._connection.broken

    def welcome(self) -> dict:
        """What the window needs to start (``hub.Connection.welcome``)."""
        return self._connection.welcome()

    def deliver(self, message: dict) -> None:
        """Send ``message`` to the window, in order with everything else it is sent."""
        self._connection.deliver(message)

    def greet(self, request_id: object, extra: dict) -> None:
        """See :meth:`Session.greet`: the welcome is gated like every answer that tells a revision (D2012)."""
        self.deliver({"id": request_id, "ok": True, "result": {**self.welcome(), **extra}})

    async def handle(self, frame: str | bytes) -> None:
        """Hash ahead what ``frame`` needs, then handle it. Whatever goes wrong while hashing ahead is left to the
        handling, which hashes for itself and says what is wrong."""
        work = self._connection.hashing_for(frame)
        if work is not None:
            try:
                async with self._hashing:
                    await asyncio.to_thread(work)
            except Exception:
                log.debug("could not hash ahead", exc_info=True)
        self._connection.handle(frame)

    def close(self) -> None:
        """See :meth:`Session.close`."""
        self._connection.close()


async def enter_here(
    hub: Hub,
    directory: UserDirectory,
    hello: Hello,
    guards: Guards,
    on_admitted: Callable[[], object] = lambda: None,
) -> Entered | None:
    """:meth:`AppHost.enter` for an app whose documents are hosted in this process."""
    if hello.upload is not None and hub.exists(hello.doc_id):
        await _file_for_a_taken_name(directory, hello, guards)
        return None  # not a person of that document: refused as a wrong password is
    imported = None if hello.upload is None else await _read_upload(hub, hello.doc_id, hello.upload, hello.locale)
    params = hello.params
    if params.get("recovery_key") is not None:
        account, created = await _recover(directory, hello.doc_id, params, guards), False
    else:
        credentials = Credentials(params.get("user"), params.get("password"))
        account, created = await admit_here(
            hub, directory, hello.doc_id, credentials, params.get("create") is True, hello.may_create, guards
        )
    if account is None:
        return None
    on_admitted()
    hosted = await hub.open(hello.doc_id)
    answer = None
    if created and imported is not None:
        answer = await _import(hub, hello, hosted, account.user, imported, guards)
    elif created:
        set_up(hosted.document, account.user, hello.locale)

    def connect(send: Callable[[str], None], hang_up: Callable[[int], None]) -> Session:
        connection = hosted.connect(account, send, locale=hello.locale, hang_up=hang_up)
        return LocalSession(connection, guards.hashing)

    return Entered(account, created, answer, connect)


async def _verify(directory: UserDirectory, doc_id: str, credentials: Credentials, guards: Guards) -> Account | None:
    async with guards.hashing:
        return await asyncio.to_thread(directory.verify, doc_id, credentials)


async def admit_here(
    hub: Hub,
    directory: UserDirectory,
    doc_id: str,
    credentials: Credentials,
    create: bool,
    may_create: bool,
    guards: Guards,
) -> tuple[Account | None, bool]:
    """:meth:`AppHost.admit` for an app whose documents are hosted in this process."""
    if hub.exists(doc_id):
        return await _verify(directory, doc_id, credentials, guards), False
    if not (create and hub.allow_create and may_create):
        await _verify(directory, doc_id, credentials, guards)  # the same work as for one that exists (SEC-04) ...
        return None, False  # ... and the same answer
    async with guards.creating:
        if hub.exists(doc_id):  # somebody was faster
            return await _verify(directory, doc_id, credentials, guards), False
        if not (isinstance(credentials.user, str) and isinstance(credentials.password, str)):
            return None, False
        await hub.ensure_room()  # before any hashing or disk: a refused document costs nothing
        # The same work as for a document that exists (SEC-04). It usually finds nobody, but not always: the user
        # directory is kept apart from the documents, so a creation that died between the two can leave this
        # person's account behind without a document. They then get that account back, not a second owner.
        if (reserved := await _verify(directory, doc_id, credentials, guards)) is not None:
            return reserved, False
        async with guards.hashing:
            account = await asyncio.to_thread(
                directory.add_user, doc_id, credentials.user, credentials.password, "owner"
            )
        try:
            await hub.open(doc_id, create=True)
        except BaseException:
            directory.remove_user(doc_id, credentials.user)
            raise
        return account, True


async def _recover(directory: UserDirectory, doc_id: str, params: dict, guards: Guards) -> Account | None:
    """The account of a person who came in with a recovery key and chose a new password (they are logged in)."""
    key, user, password = params.get("recovery_key"), params.get("user"), params.get("password")
    if not (isinstance(key, str) and isinstance(user, str) and isinstance(password, str)):
        raise HubError("bad_request", msg("a recovery key, a name and a new password are needed"))
    if not isinstance(directory, RecoverableDirectory):
        raise HubError("unavailable", msg("this server does not keep recovery keys"))
    async with guards.hashing:
        return await asyncio.to_thread(directory.recover, doc_id, key, user, password)


async def _file_for_a_taken_name(directory: UserDirectory, hello: Hello, guards: Guards) -> None:
    """A file brought to make a document whose name is taken: ``HubError`` for a person of that document, who is told
    so. Anyone else is let return, to be refused as a wrong password is and counted as one, so that a server that does
    not list its documents does not tell them whether the name is in use (SEC-40, as SEC-04 for a hello without a
    file)."""
    credentials = Credentials(hello.params.get("user"), hello.params.get("password"))
    if await _verify(directory, hello.doc_id, credentials, guards) is None:
        return
    message = msg("{id} is here already: give the new document another name", id=hello.doc_id)
    raise HubError("bad_request", message)


async def _read_upload(hub: Hub, doc_id: str, upload: Upload, locale: str) -> tuple[Upload, Imported]:
    """What the import makes, read in the worker pool before anything is created (D436): a file that cannot be read
    costs nobody a half-made document. Its things are named in ``locale``, the language of the importer."""
    if hub.app != upload.app:
        raise HubError("bad_request", msg("{name} cannot become a document of {app}", name=upload.name, app=hub.app))
    executor = hub.executor_for(doc_id)  # the document's own worker, before the document exists (D1882)
    try:
        imported = await executor.snapshot(
            "import",
            import_within,
            hub.import_memory,
            upload.fmt,
            upload.data,
            locale,
            state_schema=hub.state_schema,
        )
    except PoolBusy as exc:
        hub.forget_executor(doc_id)
        raise HubError("unavailable", msg("The server is busy, try again in a moment.")) from exc
    except TooMuchMemory as exc:
        hub.forget_executor(doc_id)
        log.info("cannot import %s: %s", upload.name, exc)
        message = msg("{name} needs more memory to read than one file may take on this server", name=upload.name)
        raise HubError("bad_request", message) from exc
    except Exception as exc:  # noqa: BLE001 - whatever a reader raises, the file is not one it can read
        hub.forget_executor(doc_id)
        log.info("cannot import %s: %s", upload.name, exc)
        raise HubError("bad_request", msg("{name} cannot be read", name=upload.name)) from exc
    return upload, imported


async def _import(
    hub: Hub, hello: Hello, hosted: HostedDocument, author: str, imported: tuple[Upload, Imported], guards: Guards
) -> dict:
    """Make the new document what the file holds: one ``core.Import`` entry, the file itself kept in the document
    unless the person said not to (D439), and the description and tags the person chose in its plain manifest. An
    owner's export brings the history of the original as the import's note (D2005). The fonts the file carries are
    kept before the import runs, so that it pins them as kept (D1043, D1048). Answers what the welcome says about
    it."""
    upload, made = imported
    guards.take_upload(upload.token)
    keep = hello.params.get("keep_original") is not False and upload.fmt != CLAUDIA_EXPORT  # an export is no original
    digest = hashlib.sha256(upload.data).hexdigest()
    kept = keep and await asyncio.to_thread(hub.keep_original, hello.doc_id, upload.data)
    registry = type(hosted.document.model).registry
    original = await asyncio.to_thread(original_lines, made.history, made.chat, registry)
    fonts = hosted.document_fonts()
    await asyncio.to_thread(fonts.keep, made.kept_fonts)  # an export's: kept by the document it was made of
    state = await asyncio.to_thread(fonts.keep_carried, made.state, made.carried)
    step = Import(upload.name, upload.fmt, state, sha256=digest, kept=kept, original=original)
    hosted.document.execute(step, author=author)
    details = hello.details
    described = details != ("", ()) and await asyncio.to_thread(hub.describe, hello.doc_id, *details)
    return {"name": upload.name, "format": upload.fmt, "kept": kept, "losses": made.losses, "described": described}


def set_up(document: Any, author: str, locale: str) -> None:  # noqa: ANN401 - a claudia_core.Document
    """What a new document starts with (``DocumentModel.setup_commands``: a workbook's first sheet, a text's language,
    D915), as one ``Setup`` entry by its maker that is nobody's undo step (UX-33). Before, her client did this as her
    own first steps, and her first Ctrl+Z took them back. A thing the empty document already holds (a presentation's
    first slide) is named in the same entry, in her language: every thing has a name (D550). What the app names itself
    is said in her language too (a workbook's first sheet, UX-87)."""
    try:
        language: str | None = normalize_language(locale)
    except LanguageError:
        language = None
    setup = type(document.model).setup_commands(language, translate=lambda word: translate(word, locale))
    commands = [*setup, *naming_steps(document.model, locale)]
    if commands:
        document.execute(Setup(tuple(commands)), author=author)
