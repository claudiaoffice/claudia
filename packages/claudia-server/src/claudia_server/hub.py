"""Hosting documents: which documents are open, who is connected, what each of them receives (E3.1).

No web framework in here. A ``Connection`` is given a ``send(text)`` callable by whatever transport carries it (the
WebSocket endpoint, or a list in a test) and is fed incoming frames with ``handle(text)``. Everything is synchronous and
runs on one thread (the event loop), which is exactly the threading rule of the kernel (D16): a ``Document`` is only
ever touched from one thread, so no locks are needed around edits.

The kernel does the work; this module only carries it to people:

* a ``HostedDocument`` is a kernel ``Document`` plus its connections. It listens to the document's events and delivers
  each of them to the connections that may see it;
* a ``Connection`` is one person's window: the account, a colour, and the protocol (``protocol.py``) bound to the
document;
* the ``Hub`` is the set of open documents, loaded and created through a ``DocumentProvider`` (storage is E2).

Because undo steps and checkpoints come from the log, they survive a person leaving, a server restart and a document
being unloaded; presence and locks are per *name*, not per window, and end with the last window of that name.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import re
import shutil
import time
from collections import deque
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Protocol, cast

from claudia_core import (
    AssetsChanged,
    ChatPosted,
    CommandLog,
    Document,
    DocumentModel,
    EphemeralPublished,
    HistoryChanged,
    MemoryStore,
    ObjectModel,
    Revision,
)
from claudia_core.asset_store import CONTAINER
from claudia_core.clock import utc_now
from claudia_core.events import BranchSwitched, CommandApplied, Rebuilt, Redacted
from claudia_document_file import Part
from claudia_document_file.slots import PrivateNotesKey

from .ai_consent import ConsentBook
from .apps import spec_of
from .apps.spec import load
from .audience import Reader, may_read, shape_for
from .auth import AI_COLOR, ROLES, Account, UserDirectory
from .document_executor import DocumentExecutor, LocalTokens, Tokens
from .document_fonts import DocumentFonts
from .glasses import GlassesDesk
from .i18n import message_of, msg
from .journal_queue import JournalQueue, NotSaved, journal_threads
from .memory_cap import DEFAULT_IMPORT_MEMORY
from .office_export import Exports
from .private_notes import PrivateNotesStore
from .protocol import (
    DEFAULT_LOCALE,
    DELETED_CLOSE,
    NOT_SAVED_CLOSE,
    PROTOCOL_VERSION,
    Context,
    Later,
    Limits,
    MethodTable,
    RequestError,
    core_methods,
    leaving_of,
    normalize_locale,
    parse_request,
    refusal_of,
)
from .restore import Resolution, RestoreCoordinator
from .server_settings import JobSettings, default_heavy_jobs
from .what_if import drop_person
from .workers import WorkerPool

if TYPE_CHECKING:
    from claudia_core import ContainerDefinition

    from .admin_fonts import ServerFonts
    from .ai import Ai
    from .containers import RenderDesk
    from .font_getting import FontGetter
    from .heavy_dispatch import HeavyDispatcher
    from .languages import LanguageService

log = logging.getLogger("claudia_server")

#: The ephemeral event every window of every open document is sent when the server's fonts or the getting of fonts
#: change (``FontService.changed``): what Fonts… and the notice on opening say may have changed.
SERVER_FONTS_CHANGED = "server_fonts_changed"

# Colours that show who is where; a new connection gets the first one nobody else in the document uses. Rose and
# apricot are colours of the suite; teal (the table's own selection) and Iris (the ai) are kept out.
PALETTE = ("#d6477a", "#f2a057", "#3d7dd8", "#8d6e63", "#7cb342", "#b0408f", "#607d8b", "#c9a400")

_DOC_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
#: How long a container's text must stay as it is before its picture is made, so that typing makes one.
RENDER_DELAY = 0.4
#: Who a picture's edit is by when nobody can be said to have asked for it.
RENDER_AUTHOR = "claudia-render"
DEFAULT_MAX_DOCUMENTS = 1000  # room for a team for years, but not for anybody who can reach the server (SEC-02)


class HubError(Exception):
    """Opening a document failed; ``code`` is one of ``protocol.ERROR_CODES``; ``message`` is English or a
    ``claudia_server.i18n.Message`` that the connection says in its own language."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class StoredInfo:
    """What a provider knows about a stored document without opening it."""

    id: str
    app: str
    modified: str  # ISO 8601 UTC, when the document last changed
    description: str = ""  # Markdown, plain in the file: anybody who may list the server may read it
    tags: tuple[str, ...] = ()
    uid: str = ""  # the random id of the document (D533); a capability, so never part of a listing


def same_document_message(existing: str) -> str:
    """The sentence for a file that is a document this server has already (D533): the person sees its name, never
    its uid."""
    return msg("This document is on this server already, as “{id}”. It cannot be added a second time.", id=existing)


class DocumentProvider(Protocol):
    """Where documents come from and go to. E2 implements it with the document file; ``MemoryProvider`` is the
    stand-in."""

    @property
    def app(self) -> str:
        """The kind of documents this provider holds (``DocumentModel.app``): a server hosts one kind."""

    @property
    def state_schema(self) -> int:
        """The ``DocumentModel.state_schema`` of those documents: the shape of the state an import must have."""

    def exists(self, doc_id: str) -> bool:
        """Is there a document with this id?"""

    def create(self, doc_id: str) -> Document:
        """Make an empty document. Everything that happens to it must reach storage through the kernel's store."""

    def open(self, doc_id: str) -> Document:
        """Load a document from its log. Raises (``ValueError`` for a document that cannot be opened) with a message fit
        for the person."""

    def release(self, doc_id: str) -> None:
        """The hub unloaded the document from memory (nobody uses it any more). A store that holds files or keys for
        an open document lets go of them here; the document stays stored."""

    def documents(self) -> list[StoredInfo]:
        """Every stored document, the most recently changed first."""


class DuplicateDocument(ValueError):
    """A file was offered whose uid belongs to a document that is here already (D533). ``existing`` is that
    document's name."""

    def __init__(self, existing: str):
        super().__init__(existing)
        self.existing = existing


class DocumentSealed(ValueError):
    """The document is stored, but nobody who holds all its keys has opened it since the server started."""


class MemoryProvider:
    """Documents kept in memory (tests, a development server). Unloading a document loses nothing: the log stays
    here."""

    def __init__(self, model_cls: type[DocumentModel], **options):
        self._model_cls = model_cls
        self._options = options  # clock, lock_clock
        self._stored: dict[str, tuple[CommandLog, MemoryStore]] = {}
        self._created: dict[str, str] = {}
        self._originals: dict[str, bytes] = {}
        self._fonts: dict[str, dict[str, bytes]] = {}

    @property
    def app(self) -> str:
        """The kind of documents kept here."""
        return self._model_cls.app

    @property
    def state_schema(self) -> int:
        """The shape of the state of those documents."""
        return self._model_cls.state_schema

    def exists(self, doc_id: str) -> bool:
        """Is there a document with this id?"""
        return doc_id in self._stored

    def create(self, doc_id: str) -> Document:
        """Make an empty document."""
        log_, store = CommandLog(), MemoryStore()
        self._stored[doc_id] = (log_, store)
        self._created[doc_id] = self._options.get("clock", utc_now)()
        return Document(self._model_cls.empty(), log=log_, store=store, **self._options)

    def open(self, doc_id: str) -> Document:
        """Rebuild a document from its log."""
        log_, store = self._stored[doc_id]
        return Document.open(self._model_cls, log_, store=store, chat=store.chat, **self._options)

    def release(self, doc_id: str) -> None:
        """Nothing is held for an open document."""

    def keep_original(self, doc_id: str, data: bytes) -> None:
        """Keep the file the document was imported from (D439)."""
        self._originals[doc_id] = data

    def original(self, doc_id: str) -> bytes | None:
        """The file the document was imported from, if it is kept."""
        return self._originals.get(doc_id)

    def keep_fonts(self, doc_id: str, files: Iterable[bytes]) -> tuple[str, ...]:
        """Keep font files in the document (D1044) and return their hashes."""
        kept = self._fonts.setdefault(doc_id, {})
        hashes = []
        for data in files:
            digest = hashlib.sha256(data).hexdigest()
            kept.setdefault(digest, data)
            hashes.append(digest)
        return tuple(hashes)

    def kept_fonts(self, doc_id: str) -> dict[str, bytes]:
        """The fonts the document keeps, by hash."""
        return dict(self._fonts.get(doc_id, {}))

    def documents(self) -> list[StoredInfo]:
        """Every stored document, the most recently changed first."""
        found = []
        for doc_id, (log_, _store) in self._stored.items():
            head = log_.head(log_.active)
            modified = log_.get(head).time if head is not None and log_.has(head) else self._created[doc_id]
            found.append(StoredInfo(doc_id, self._model_cls.app, modified))
        return sorted(found, key=lambda info: (info.modified, info.id), reverse=True)


_EPHEMERAL_EVENTS = frozenset({"joined", "left"})
_EPHEMERAL_KINDS = frozenset({"presence", "typing"})


def is_ephemeral(message: dict) -> bool:
    """Does this frame carry nothing of an edit (D2010)? Then it passes the gate: who is here, where they are, who is
    typing. Every answer waits, a ``ping`` too, because it tells the revision."""
    event = message.get("event")
    if event == "ephemeral":
        return message["data"].get("kind") in _EPHEMERAL_KINDS
    return event in _EPHEMERAL_EVENTS


@dataclass(frozen=True)
class _HeldFrame:
    """A frame the gate holds: the journal position it waits for, its text (already shaped for the person), and the
    id of the request it answers (``None`` for an event; a request sent without an id gets no refusal either)."""

    stamp: int
    text: str
    answers: int | str | None = None


_NOT_SAVED = msg("your edit was not saved: the server could not write it to its disk")


def _as_text(frame: dict) -> str:
    """A frame as it goes on the wire; ``ValueError`` for a value JSON cannot carry (NaN, infinity)."""
    return json.dumps(frame, allow_nan=False, separators=(",", ":"))


def journal_of(document: Document) -> JournalQueue | None:
    """The queue a document's store writes its journal through, if it has one (a store in memory has none)."""
    queue = getattr(document.store, "queue", None)
    return queue if isinstance(queue, JournalQueue) else None


class Connection:
    """One window of one person on one document."""

    def __init__(
        self,
        hosted: HostedDocument,
        account: Account,
        send: Callable[[str], None],
        *,
        locale: str = DEFAULT_LOCALE,
        hang_up: Callable[[int], None] = lambda _code: None,
    ):
        self.hosted = hosted
        self.account = account
        self._send = send
        self._hang_up = hang_up  # close the transport with a code (the WebSocket endpoint's; nothing in a test)
        self.id = hosted.new_connection_id()
        self.color = AI_COLOR if account.is_ai else hosted.pick_color()
        self.closed = False
        self.broken = False  # sending failed (client gone or too slow): the transport should drop it
        self.removed = False  # the person was taken out of the document: nothing more is answered (D1263)
        self.locale = normalize_locale(locale)  # the window's own locale (E5.7); re-normalized, never trusted raw
        self._held: deque[_HeldFrame] = deque()  # frames waiting for their edits to be durable (the gate, D2012)
        self._late: set[asyncio.Task] = set()  # the answers still to come (E3.17, D1823), held so they are not lost
        # The key to this person's private notes, held by this window alone while it is open (D2122).
        self.private: PrivateNotesKey | None = None

    # -- outgoing -----------------------------------------------------------------------
    def deliver(self, message: dict) -> None:
        """Send one frame. A dead or slow client never breaks the edit that is being broadcast.

        A pushed event is shaped for this person's role first (D1261): a viewer gets the content, the names and presence
        and nothing from the history or the chat. Then the gate (D2010, D2012): a frame that may carry an edit's content
        waits, in order, until every edit queued before it is on disk; an ephemeral one goes at once."""
        if "event" in message:
            if self.removed:
                return  # nothing of the document reaches a person who was taken out of it
            shaped = shape_for(self.account.role, message["event"], message["data"])
            if shaped is None:
                return
            message = {**message, "data": shaped}
        try:
            text = _as_text(message)
        except Exception:
            self.broken = True
            return
        self._deliver_text(message, text)

    def _deliver_text(self, message: dict, text: str) -> None:
        """Send ``message``, shaped and written as ``text``: at once if it is ephemeral, else through the gate."""
        if is_ephemeral(message):
            self._send_now(text)
            return
        answers = None if "event" in message else message.get("id")
        self._held.append(_HeldFrame(self.hosted.journal_position(), text, answers))
        self.release(self.hosted.durable_mark)

    def release(self, mark: int) -> None:
        """Send the held frames whose edits are all durable now (``mark``), in the order they were made."""
        while self._held and self._held[0].stamp <= mark:
            self._send_now(self._held.popleft().text)

    def not_saved(self) -> None:
        """The journal could not be written (D2013): every held answer becomes "your edit was not saved", held events
        are dropped (what they tell did not happen), and the window is closed with the code the apps connect again
        on."""
        for held in self._held:
            if held.answers is not None:
                self._send_now(_as_text(self._refusal(held.answers, RequestError("not_saved", _NOT_SAVED))))
        self._held.clear()
        self._hang_up(NOT_SAVED_CLOSE)

    def gone(self) -> None:
        """The document was deleted (CODE-177): the window answers nothing more, takes no edit, and is closed with the
        code the apps take as final."""
        self.removed = True
        for held in self._held:  # the answers still go out (the owner's delete is one); the events of a document that
            if held.answers is not None:  # is no more do not
                self._send_now(held.text)
        self._held.clear()
        self._hang_up(DELETED_CLOSE)

    def _refusal(self, request_id: int | str | None, error: RequestError) -> dict:
        """The answer that refuses a request, in this window's language."""
        return {"id": request_id, "ok": False, "error": error.to_dict(self.locale)}

    def _send_now(self, text: str) -> None:
        try:
            self._send(text)
        except Exception:
            self.broken = True

    def welcome(self) -> dict:
        """What a client needs to start: who it is, where the document is, who else is here."""
        doc = self.hosted.document
        revision = doc.revision
        history = may_read(self.account.role, Part.HISTORY)  # a viewer's welcome carries none of it (D1261)
        return {
            "protocol": PROTOCOL_VERSION,
            "user": self.account.user,
            "role": self.account.role,
            "doc": self.hosted.id,
            "uid": self.hosted.uid(),
            "app": doc.model.app,
            "state_schema": doc.model.state_schema,
            "branch": doc.branch,
            "revision": None if revision is None else revision.to_data(),
            "limits": self.hosted.limits.to_dict(),
            "id": self.id,
            "color": self.color,
            "locale": self.locale,
            "people": [c.person() for c in self.hosted.connections if c is not self],
            "presence": [
                {"user": hold.owner, "regions": [r.to_data() for r in hold.regions], "locked": hold.expires is not None}
                for hold in doc.presence.holds()
                if hold.owner != self.account.user
            ],
            "checkpoints": (
                [{"number": c.number, "label": c.label, "author": c.author} for c in doc.checkpoints] if history else []
            ),
            "branches": (
                [
                    {"name": x.name, "head": None if x.head is None else x.head.to_data(), "active": x.active}
                    for x in doc.branches()
                ]
                if history
                else []
            ),
            "proposal": None if not history or (p := self.hosted.restore.open_proposal) is None else p.to_data(),
            "returned": (
                None
                if self.account.is_ai or not history
                else self.hosted.restore.notice_for(self.account.user, doc.branch)
            ),
        }

    def person(self) -> dict:
        """This window as the others see it."""
        return {"id": self.id, "user": self.account.user, "color": self.color}

    # -- incoming -----------------------------------------------------------------------
    def hashing_for(self, raw: str | bytes) -> Callable[[], None] | None:
        """The slow work of this request frame, ready to run in a thread, or ``None`` if it has none (SEC-21).

        A request that confirms a password hashes it, which takes a good fraction of a second; done inside ``handle``
        that would stop every other window of the server. The transport runs what this returns first, in a worker
        thread behind its hashing cap, and ``handle`` then finds the hashes done. A directory that cannot hash ahead
        (``WarmableDirectory``) has nothing to run, and ``handle`` hashes as it always did."""
        hosted = self.hosted
        warm = getattr(hosted.directory, "warm", None)
        if warm is None:
            return None
        pairs = hosted.methods.hashes_of(raw, self.account.user)
        if not pairs:
            return None
        doc_id = hosted.id

        def work() -> None:
            for name, password in pairs:
                warm(doc_id, name, password)

        return work

    def context(self, account: Account | None = None) -> Context:
        """What a method of this window's document works with, for ``account`` (this window's person by default; the
        ai acts in its own window for the person who asked it)."""
        hosted = self.hosted
        return Context(
            document=hosted.document,
            account=account or self.account,
            limits=hosted.limits,
            users=hosted.users,
            lock_seconds=hosted.edit_timeout,
            directory=hosted.directory,
            doc_id=hosted.id,
            locale=self.locale,
            editors=hosted.editors,
            restore=hosted.restore,
            broadcast=hosted.broadcast,
            note_ai_mode=hosted.note_ai_mode,
            set_locale=self.set_locale,
            renderings=hosted.renderings,
            original=hosted.original,
            render_outcomes=hosted.render_outcomes,
            font_catalogue=hosted.font_catalogue,
            template_library=hosted.template_library,
            consent=hosted.consent,
            answering=hosted.answering,
            offers_claude=hosted.offers_claude,
            document_fonts=hosted.document_fonts,
            server_fonts=hosted.server_fonts,
            executor=hosted.executor,
            exports=hosted.exports,
            font_getter=hosted.font_getter,
            private=self.private,
            glasses=hosted.glasses,
            window=self,
        )

    def run(self, name: Any, params: Any, *, account: Account | None = None) -> Any:  # noqa: ANN401 - a method's answer
        """Run request ``name`` against this window's document, for ``account`` (this window's person by default): the
        one way every request goes, a person's from her window and the ai's on behalf of whoever asked it (AR-28). A
        request whose effect writes the journal (D2026) is refused while the document's journal is over its bound,
        before anything is done (D2014). Returns the method's answer, a ``Later`` for a late one; raises
        ``RequestError`` and ``NotSaved`` as the method does."""
        hosted = self.hosted
        asking = account or self.account
        if hosted.methods.journaled(name) and hosted.journal_full():
            raise RequestError("busy", msg("the disk is busy, try again in a moment"))  # before anything (D2014)
        hosted.acting_user = asking.user
        try:
            return hosted.methods.dispatch(self.context(asking), name, params)
        finally:
            hosted.acting_user = None

    def handle(self, raw: str | bytes) -> None:
        """Process one request frame; exactly one response frame is sent for it."""
        hosted = self.hosted
        request_id = None
        try:
            request_id, name, params = parse_request(raw, hosted.limits)
            if self.removed:
                raise RequestError("forbidden", msg("you are no longer a person of this document"))
            result = self.run(name, params)
            if isinstance(result, Later):
                self._answer_later(request_id, result)
                return
            frame = {"id": request_id, "ok": True, "result": result}
            _as_text(frame)  # make sure it can be sent before claiming success
        except RequestError as error:
            frame = self._refusal(request_id, error)
        except NotSaved:  # a sync failed and the eviction (D2013) has not run yet: this edit did not happen either
            frame = self._refusal(request_id, RequestError("not_saved", _NOT_SAVED))
        except Exception:
            log.exception("request failed in %s", hosted.id)
            frame = self._refusal(request_id, RequestError("internal", msg("internal server error")))
        hosted.touch()
        self.deliver(frame)

    def _answer_later(self, request_id: int | str | None, later: Later) -> None:
        """Answer ``later`` when its work is done (E3.17, D1823), meanwhile answering this window's other requests.
        Without a running event loop (a test that drives the hub by hand) the work is done here and now."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            asyncio.run(self._finish_late(request_id, later))
            return
        task = loop.create_task(self._finish_late(request_id, later))
        self._late.add(task)
        task.add_done_callback(self._late.discard)

    async def _finish_late(self, request_id: int | str | None, later: Later) -> None:
        result: dict | None = None
        try:
            result = await later.work
            frame = {"id": request_id, "ok": True, "result": result}
            text = _as_text(frame)  # it can be sent before success is claimed; the text is the one sent (PERF-31)
        except Exception as exc:  # noqa: BLE001 - refused as a request that raised it would be
            refused = refusal_of(exc)
            if isinstance(refused, RequestError):
                frame = self._refusal(request_id, refused)
            else:
                log.error("late answer failed in %s", self.hosted.id, exc_info=exc)
                frame = self._refusal(request_id, RequestError("internal", msg("internal server error")))
                result = None
            text = _as_text(frame)  # a refusal is words and codes: it can always be sent
        finally:
            later.settle()
        if self.closed or self.removed:
            return  # the window is gone: nothing reaches it, so nothing left the document
        self._deliver_text(frame, text)
        if result is not None and frame["ok"] and later.leaves is not None:
            self.context().record_leaving(later.leaves, *leaving_of(result, later.method))
        self.hosted.touch()

    def set_locale(self, locale: str) -> None:
        """The person chose another interface language in this window (D323): later answers are in it."""
        self.locale = normalize_locale(locale)

    def close(self) -> None:
        """The window is gone. What its person shows or holds goes with their last window."""
        if self.closed:
            return
        self.closed = True
        self.private = None  # the window's copy of the key goes with it (D2122)
        hosted = self.hosted
        hosted.connections.discard(self)
        if hosted.glasses is not None:
            hosted.glasses.leave(self)
        if not any(c.account.user == self.account.user for c in hosted.connections):
            hosted.document.presence.release(self.account.user)
            drop_person(hosted.document, self.account.user)
            hosted.document.publish("presence", self.account.user, {"regions": [], "gone": True})
            if not self.account.is_ai:
                outcome = hosted.restore.left(self.account.user, hosted.document.branch)
                if outcome is not None:
                    hosted.broadcast({"event": "restore_resolved", "data": {"outcome": outcome}})
        hosted.broadcast({"event": "left", "data": {"id": self.id, "user": self.account.user}})
        hosted.touch()


def _heavy_dispatch_for(document: Document, executor: DocumentExecutor | None) -> HeavyDispatcher | None:
    """Who runs a document's heavy formulas in its worker: the app's spec names it for an app that has any (D37,
    D1314, D1884). It is loaded for such a document only: a text's process does not load computes (#705)."""
    spec = spec_of(document.model.app)
    if executor is None or spec is None or spec.heavy_dispatch is None:
        return None
    return load(spec.heavy_dispatch)(document, executor)


def _glasses_for(model: Any, languages: Callable[[], LanguageService | None]) -> GlassesDesk | None:
    """Who wears which glasses on a document (E17.6, D1841), and the reading after an edit pauses: for an app whose
    spec says its words are read through glasses."""
    spec = spec_of(model.app)
    if spec is None or not spec.wears_glasses:
        return None
    return GlassesDesk(lambda: model.paragraphs, lambda: model.language, languages)


class HostedDocument:
    """A kernel ``Document`` with the people connected to it."""

    def __init__(
        self,
        doc_id: str,
        document: Document,
        *,
        limits: Limits,
        methods: MethodTable,
        max_connections: int,
        edit_timeout: float,
        clock: Callable[[], float],
        directory: UserDirectory | None = None,
        renderings: RenderDesk | None = None,
        original: Callable[[], bytes | None] = lambda: None,
        uid: Callable[[], str | None] = lambda: None,
        executor: DocumentExecutor | None = None,
        font_catalogue: Callable[[], Any] = lambda: None,
        template_library: Callable[[], Any] = lambda: None,
        kept_fonts: Callable[[], Mapping[str, bytes]] = dict,
        keep_fonts: Callable[[list[bytes]], object] = lambda _files: None,
        server_fonts: Callable[[], ServerFonts | None] = lambda: None,
        font_getter: Callable[[], FontGetter | None] = lambda: None,
        languages: Callable[[], LanguageService | None] = lambda: None,
        on_deleted: Callable[[], None] = lambda: None,
    ):
        self.id = doc_id
        self._on_deleted = on_deleted  # the hub lets go of a document its owner deleted (CODE-177)
        self.server_fonts = server_fonts  # adding fonts to this server from the document (D1057)
        self.font_getter = font_getter  # getting open fonts from font sources (D1800)
        self.font_catalogue = font_catalogue  # the fonts this server has, for the font report (E1.9)
        self.template_library = template_library  # the templates this server offers (E10.4)
        self.document = document
        # The server's fonts and those the document keeps, which also pin the fonts a step first asks for (D1043).
        self._fonts = DocumentFonts(font_catalogue, kept_fonts, keep_fonts)
        self._fonts.attach(document)
        self.renderings = renderings
        self.original = original  # the file the document was imported from, if it is kept (D439)
        self.uid = uid  # the document's random id, for the client to keep in a link (D533); never shown to a person
        self.acting_user: str | None = None  # whose request is being handled right now (see `_schedule_render`)
        self._render_jobs: dict[str, asyncio.Task] = {}
        self._rendered: dict[str, tuple[str, tuple]] = {}  # what a finished job made a picture of, by container
        self._outcomes: dict[str, dict] = {}  # what the last finished try said (the `render_result`), by container
        self.limits = limits
        self.methods = methods
        self.max_connections = max_connections
        self.edit_timeout = edit_timeout
        self.directory = directory
        self.consent = ConsentBook(directory, doc_id)  # what the owners allowed a remote AI provider (E7.11)
        self._clock = clock
        self.connections: set[Connection] = set()
        self.ai: Ai | None = None  # the ai participant, if the hub gives documents one
        self.last_active = clock()
        self._connection_ids = 0
        self._locked: set[str] = set()  # who held a lock at the last look, to tell the others when one lapses
        self.restore = RestoreCoordinator(self._apply_proposal, clock=clock)
        self._ai_modes: dict[str, str] = {}  # the mode of a person's next request to the ai (D262), until it is heard
        self.executor = executor  # its heavy jobs, in a worker of its own (D1882): an export, an import, a formula
        self.exports = Exports()  # who is having a file of this document made now (one at a time each, D1824)
        self.heavy_dispatch = _heavy_dispatch_for(document, executor)
        self.glasses = _glasses_for(document.model, languages)
        self.journal = journal_of(document)
        self.durable_mark = self.journal_position()  # what was queued before the document was hosted is on disk
        if self.journal is not None:
            self.journal.on_durable(self._durable)
        document.subscribe(self._on_event)

    # -- how a person wants the ai to treat her request (D262) --------------------------------
    def note_ai_mode(self, user: str, mode: str | None) -> None:
        """Remember the mode a person sent with the message she is about to post, for the moment the ai hears it;
        ``None`` forgets it again (the ``chat`` method does, right after posting, so a message that was not for the ai
        leaves nothing behind)."""
        if mode is None:
            self._ai_modes.pop(user, None)
        else:
            self._ai_modes[user] = mode

    def ai_mode_of(self, user: str) -> str | None:
        """The mode noted for the message ``user`` is posting now (``None``: none was noted)."""
        return self._ai_modes.get(user)

    def role_of(self, user: str) -> str | None:
        """The role of a person connected now (the strongest of her windows); ``None`` when she is not connected."""
        roles = [c.account.role for c in self.connections if c.account.user == user and not c.account.is_ai]
        if not roles:
            return None
        return min(roles, key=ROLES.index)  # ROLES run from the strongest to the weakest

    # -- the gate (D2010, D2012) -------------------------------------------------------------
    def journal_position(self) -> int:
        """How many journal records were queued so far: the stamp of a frame built now (0 without a journal)."""
        return 0 if self.journal is None else self.journal.position

    def journal_full(self) -> bool:
        """Is the document's journal queue over its soft bound (D2014)?"""
        return self.journal is not None and self.journal.over_bound()

    def _durable(self, mark: int) -> None:
        """On the loop's thread: the durable mark moved. An older mark arriving after a newer one changes nothing."""
        self.durable_mark = max(self.durable_mark, mark)
        for connection in list(self.connections):
            connection.release(self.durable_mark)

    def not_saved(self) -> None:
        """The journal could not be written (D2013): tell every window, close them all, make nothing more."""
        self.stop_rendering()
        for connection in list(self.connections):
            connection.not_saved()

    # -- people ------------------------------------------------------------------------
    def new_connection_id(self) -> int:
        """The next connection number (unique in this document while it is loaded)."""
        self._connection_ids += 1
        return self._connection_ids

    def pick_color(self) -> str:
        """The first colour nobody here has; when everybody is taken, colours are shared."""
        used = {c.color for c in self.connections}
        return next((c for c in PALETTE if c not in used), PALETTE[self._connection_ids % len(PALETTE)])

    def users(self) -> list[str]:
        """The names of the people connected now, once each: the addresses for chat messages."""
        return sorted({c.account.user for c in self.connections}, key=str.casefold)

    def editors(self) -> list[str]:
        """The names of the people connected now who may write (owners and editors, not viewers or the ai):
        who must be asked before a restore or a switch happens (E3.7)."""
        writers = {c.account.user for c in self.connections if c.account.can_write and not c.account.is_ai}
        return sorted(writers, key=str.casefold)

    def humans(self) -> list[Connection]:
        """The connections of people (the ai is not one)."""
        return [c for c in self.connections if not c.account.is_ai]

    def connect(
        self,
        account: Account,
        send: Callable[[str], None],
        *,
        locale: str = DEFAULT_LOCALE,
        hang_up: Callable[[int], None] = lambda _code: None,
    ) -> Connection:
        """Add a window. ``send`` carries a frame to it, ``hang_up(code)`` closes it. ``HubError('unavailable')`` if the
        document is full."""
        if not account.is_ai and len(self.humans()) >= self.max_connections:
            raise HubError(
                "unavailable", msg("{id} already has {limit} connections", id=self.id, limit=self.max_connections)
            )
        connection = Connection(self, account, send, locale=locale, hang_up=hang_up)
        if not account.is_ai and isinstance(self.directory, PrivateNotesStore):
            connection.private = self.directory.take_private(self.id, account.user)
        self.connections.add(connection)
        if not account.is_ai:
            self.restore.joined(account.user, account.can_write)
        self.broadcast({"event": "joined", "data": connection.person()}, skip=connection)
        self.touch()
        return connection

    def broadcast(self, message: dict, skip: Connection | None = None) -> None:
        """Send a frame to every window (except ``skip``)."""
        for connection in list(self.connections):
            if connection is not skip:
                connection.deliver(message)

    def document_fonts(self) -> DocumentFonts:
        """The server's fonts and those this document keeps (D1042)."""
        return self._fonts

    def answering(self) -> dict | None:
        """Who answers ``@ai`` here now (``Via.to_data``), for the windows' badge; ``None`` without an ai."""
        if self.ai is None:
            return None
        via = self.ai.answering(self.consent.state)
        return via.to_data() if via is not None else None

    def offers_claude(self) -> bool:
        """Whether the owner has anything to allow: the server has Claude set up and its ai routes to it."""
        return self.ai is not None and self.ai.offers_claude()

    def touch(self) -> None:
        """Note that something happened (for unloading idle documents)."""
        self.last_active = self._clock()

    # -- what the kernel tells us ------------------------------------------------------------
    def _audience(self, event: object) -> list[Connection]:
        """The windows that may receive this event."""
        everyone = list(self.connections)
        if isinstance(event, HistoryChanged):  # your undo state is yours
            return [c for c in everyone if c.account.user == event.author]
        if isinstance(event, ChatPosted):  # a private message: its sender and its recipient (D2008)
            return [c for c in everyone if Reader(c.account.user, c.account.role).reads(event.record)]
        if isinstance(event, EphemeralPublished):  # presence is not echoed to the one who sent it
            return [c for c in everyone if c.account.user != event.message.sender]
        return everyone

    def _on_event(self, event: object) -> None:
        if self.glasses is not None and isinstance(event, (CommandApplied, Rebuilt, BranchSwitched, Redacted)):
            self.glasses.edited()  # the text may have changed: her glasses read it again once the typing pauses
        if isinstance(event, AssetsChanged) and event.kind is CONTAINER:
            self._schedule_render(event)
        data = event.to_data()  # type: ignore[attr-defined]
        if isinstance(event, EphemeralPublished) and event.message.kind == "presence":
            (self._locked.add if event.message.data.get("locked") else self._locked.discard)(event.message.sender or "")
        if isinstance(event, EphemeralPublished) and event.message.kind == "role_changed":
            self._apply_people_change("role_changed", event.message.data)  # before it is delivered
        event_type = data.get("type", "state")
        for connection in self._audience(event):
            connection.deliver({"event": event_type, "data": data})
        if isinstance(event, EphemeralPublished) and event.message.kind == "person_removed":
            self._apply_people_change("person_removed", event.message.data)  # after: she is told, then cut off
        if isinstance(event, EphemeralPublished) and event.message.kind == "document_deleted":
            self._deleted()  # after: everybody is told, then every window is closed

    def _deleted(self) -> None:
        """Its owner deleted the document (CODE-177): no window takes another request, so that no edit sent after the
        delete is written to disk again, and every window is closed once the owner's answer is out (the delete is
        answered after this event); the hub lets go of the document."""
        for connection in self.connections:
            connection.removed = True
        self.stop_rendering()
        self._on_deleted()
        try:
            asyncio.get_running_loop().call_soon(self._close_windows)
        except RuntimeError:  # not served by an event loop (a test of the model): nothing is waiting for an answer
            self._close_windows()

    def _close_windows(self) -> None:
        for connection in list(self.connections):
            connection.gone()

    def _apply_people_change(self, kind: str, data: dict) -> None:
        """A person's role was changed or she was removed (D1263): her open windows get the new role at once, before the
        event is delivered, so what she may do and what she is shown follow the change on her next event and request. A
        removed person's windows are told (the event is delivered first), then answer nothing more and get no events."""
        user = data.get("user")
        for connection in self.connections:
            if connection.account.user != user:
                continue
            if kind == "role_changed":
                connection.account = replace(connection.account, role=data["role"])
            else:
                connection.removed = True

    # -- pictures follow the text (D395) -------------------------------------------------------
    def _schedule_render(self, event: AssetsChanged) -> None:
        """A container's definition changed: make its picture soon, unless it was made from exactly this text already.

        Typing makes a burst of changes, so a job waits ``RENDER_DELAY`` and a newer change replaces it. The job is
        by the person whose request caused the change, so that undo follows what that person did (D395)."""
        container_id, definition = event.asset_id, cast("ContainerDefinition | None", event.asset)
        previous = self._render_jobs.pop(container_id, None)
        if previous is not None and previous is not asyncio.current_task():
            previous.cancel()
        made = definition is not None and self._made_from(container_id, definition)
        if not made:
            self._outcomes.pop(container_id, None)  # what the last try said was about a text that is gone
        if self.renderings is None or definition is None or not definition.source.strip():
            return
        if made:
            return  # a picture was made of this very text: this event is that picture, or an undo or redo of it
        self._start_render(container_id)

    def _start_render(self, container_id: str) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return  # not served by an event loop (a test of the model): there is nobody to make a picture for
        author = self.acting_user or RENDER_AUTHOR
        self._render_jobs[container_id] = loop.create_task(self._render_job(container_id, author))

    def render_unfinished(self) -> None:
        """The document was just loaded: make the picture of each container that has text and no picture.

        Pictures are only made when a text changes, so a container whose picture was never made (the tool was missing
        or the text refused, the server stopped first) would stay without one for ever, and a window could not tell
        that from "not made yet". A container that has its picture is left alone."""
        model = self.document.model
        if self.renderings is None or not isinstance(model, ObjectModel):
            return
        for container_id, definition in model.containers.items():
            if definition.source.strip() and definition.image is None and container_id not in self._render_jobs:
                self._start_render(container_id)

    def render_outcomes(self) -> dict[str, dict]:
        """What the last try to draw each container said, as sent in `render_result`: a window that joins after the
        try needs it to tell "could not draw it" from "not drawn yet"."""
        return self._outcomes

    def _made_from(self, container_id: str, definition) -> bool:  # noqa: ANN001 - ContainerDefinition
        """Was the last picture of this container made of exactly this text and these settings?

        An undo or a redo of the picture is not a reason to make it again: undoing means going back to what was, and a
        picture that came back would put a new edit on the undo stack in front of the person's own."""
        return self._rendered.get(container_id) == (definition.source, tuple(definition.params.items()))

    async def _render_job(self, container_id: str, author: str) -> None:
        from claudia_render import RenderFailed, ToolUnavailable  # loads every font tool: for a picture only (#705)

        assert self.renderings is not None
        result: dict = {"id": container_id, "ok": False, "diagnostics": [], "message": "", "unavailable": None}
        try:
            await asyncio.sleep(RENDER_DELAY)
            model = self.document.model
            assert isinstance(model, ObjectModel)
            definition = model.containers[container_id]
            if self._made_from(container_id, definition):
                return
            made = await self.renderings.render_into(self.document, author, container_id, self.executor)
            if made is None:
                return  # the text changed while the tool ran: the job of the newer text speaks for it
            self._rendered[container_id] = (definition.source, tuple(definition.params.items()))
            result.update(ok=True, diagnostics=[d.to_data() for d in made.warnings])
        except (KeyError, asyncio.CancelledError):
            return  # the container is gone, or its text changed again
        except RenderFailed as error:
            result.update(message=str(error), diagnostics=[d.to_data() for d in error.diagnostics])
        except ToolUnavailable as error:
            result.update(message=str(error), unavailable=error.tool)
        except TimeoutError:
            result.update(message="the picture took too long to make")  # its worker was stopped (D1968)
        except Exception:
            log.exception("rendering %s failed in %s", container_id, self.id)
            result.update(message="the picture could not be made")
        finally:
            if self._render_jobs.get(container_id) is asyncio.current_task():
                del self._render_jobs[container_id]
        self._outcomes[container_id] = result
        self.broadcast({"event": "render_result", "data": result})

    async def rendered(self) -> None:
        """Return when every picture asked for so far has been made, or given up (as ``Ai.idle`` does for the
        questions): what a test waits for instead of guessing how long rendering takes (PROC-66)."""
        while self._render_jobs:
            await asyncio.gather(*self._render_jobs.values(), return_exceptions=True)

    def stop_rendering(self) -> None:
        """Nothing more is made for this document (it is being unloaded, or the server stops)."""
        for job in self._render_jobs.values():
            job.cancel()
        self._render_jobs.clear()

    def sweep(self) -> None:
        """Tell the others about locks that ran out (the kernel turns them into plain presence on its own), and
        resolve an open restore/switch proposal whose deadline has passed (E3.7)."""
        now_locked = {hold.owner for hold in self.document.presence.holds() if hold.expires is not None}
        for owner in sorted(self._locked - now_locked):
            hold = self.document.presence.of(owner)
            if hold is not None:
                self.document.publish(
                    "presence", owner, {"regions": [r.to_data() for r in hold.regions], "locked": False}
                )
            self._locked.discard(owner)
        outcome = self.restore.sweep()
        if outcome is not None:
            self.broadcast({"event": "restore_resolved", "data": {"outcome": outcome}})

    # -- restoring and switching, with consent (E3.7) -----------------------------------
    def _apply_proposal(self, record: dict) -> None:
        """Carry out an agreed proposal (``RestoreCoordinator``'s ``apply``): call the kernel, and if the line
        actually moved, remember what happened to the one left behind, for whoever was away when it did."""
        old = self.document.branch
        if record["kind"] == "restore" and record["revision"] is not None:
            moved = self.document.restore_revision(Revision.parse(record["revision"]), author=record["by"]) is not None
        elif record["kind"] == "restore":
            moved = self.document.restore_checkpoint(record["checkpoint"], author=record["by"]) is not None
        else:
            moved = self.document.switch_to(record["branch"], author=record["by"]) is not None
        if moved:
            self.restore.record_resolution(
                old, Resolution(by=record["by"], kind=record["kind"], label=record["label"], agreed=record["agreed"])
            )


class Room:
    """How many documents a server may hold, counted over all of its hubs (one per app, D432).

    One :class:`Hub` on its own has a room of its own. A server with several apps lets them share one
    (:meth:`Hub.share_room`), so that ``max_documents`` bounds the server's disk, not each app's share of it (SEC-02).
    """

    def __init__(self, max_documents: int = DEFAULT_MAX_DOCUMENTS):
        self.max_documents = max_documents
        self._hubs: list[Hub] = []

    def join(self, hub: Hub) -> None:
        """Count ``hub``'s documents here too."""
        if hub not in self._hubs:
            self._hubs.append(hub)

    async def ensure(self) -> None:
        """``HubError('unavailable')`` if the hubs of this room already hold ``max_documents`` documents together."""
        held = 0
        for hub in self._hubs:
            held += await hub.count_known()
        if held >= self.max_documents:
            raise HubError(
                "unavailable",
                msg("this server holds {limit} documents, the most it may hold", limit=self.max_documents),
            )


class Hub:
    """The documents of one app on a server.

    ``max_documents`` is the most documents the server holds: past it nobody can make another (``ensure_room``), so that
    whoever can reach the server cannot fill its disk; on a server with several apps it counts them all (``Room``).
    Each document runs its heavy jobs (an export, an import, a heavy formula) in a worker of its own, through its
    :class:`~claudia_server.document_executor.DocumentExecutor` (D1882, E3.15 S5): ``tokens`` bound how many run at
    once on the whole server (every hub of a server shares them), ``jobs`` says how they run. ``import_memory`` is how
    many bytes reading one file may take in a worker (D2017)."""

    def __init__(
        self,
        provider: DocumentProvider,
        *,
        methods: MethodTable = core_methods,
        limits: Limits | None = None,
        allow_create: bool = True,
        max_documents: int = DEFAULT_MAX_DOCUMENTS,
        idle_unload: float = 120.0,
        edit_timeout: float = 300.0,
        max_connections: int = 50,
        sweep_interval: float = 1.0,
        ai_factory: Callable[[], Ai] | None = None,
        directory: UserDirectory | None = None,
        clock: Callable[[], float] = time.monotonic,
        renderings: RenderDesk | None = None,
        tokens: Tokens | None = None,
        jobs: JobSettings | None = None,
        font_catalogue: Callable[[], Any] = lambda: None,
        template_library: Callable[[], Any] = lambda: None,
        import_memory: int = DEFAULT_IMPORT_MEMORY,
    ):
        self.font_catalogue = font_catalogue  # what fonts this server has, for the font report (E1.9)
        self.template_library = template_library  # what templates this server offers (E10.4)
        # Adding fonts to this server from a document (D1057): set by ``create_app`` for a server with its settings.
        self.server_fonts: ServerFonts | None = None
        # Getting open fonts from font sources (D1800): set by ``create_app`` for a server with its settings and fonts.
        self.font_getter: FontGetter | None = None
        # The language packages and detectors, which the glasses read with (E17.6): set by ``create_app``.
        self.languages: LanguageService | None = None
        self.provider = provider
        self.renderings = renderings  # what makes containers (D395); ``None``: this server makes none
        self.methods = methods
        self.limits = limits or Limits()
        self.allow_create = allow_create
        self.import_memory = import_memory
        self.tokens: Tokens = tokens or LocalTokens(default_heavy_jobs())
        self.jobs = jobs or JobSettings()
        self._executors: dict[str, DocumentExecutor] = {}  # by document, from its first heavy job on
        self.make_pool: Callable[[], WorkerPool] = lambda: WorkerPool(max_workers=1, max_waiting=None)  # a test's own
        self.journal_threads = journal_threads()  # write the journals of every document here (PERF-02, D2011)
        self._known: set[str] = (
            set()
        )  # the ids of the stored documents: found when first asked, and every one opened since
        self._counted = False
        self.room = Room(max_documents)
        self.room.join(self)
        self.idle_unload = idle_unload
        self.edit_timeout = edit_timeout
        self.max_connections = max_connections
        self.sweep_interval = sweep_interval
        self.ai_factory = ai_factory
        self.directory = directory  # where people are kept, so that owners can add more (create_app fills it in)
        self._clock = clock
        self._documents: dict[str, HostedDocument] = {}
        self._open_lock = asyncio.Lock()
        self._task: asyncio.Task | None = None

    # -- documents ---------------------------------------------------------------------
    @staticmethod
    def check_id(doc_id: object) -> str:
        """The id if it is a valid document id, else ``HubError('bad_request')``."""
        if not isinstance(doc_id, str) or not _DOC_ID.fullmatch(doc_id):
            raise HubError("bad_request", msg("document ids are 1-64 letters, digits, '-' or '_'"))
        return doc_id

    def exists(self, doc_id: str) -> bool:
        """Is there a document with this id (open or in storage)?"""
        return doc_id in self._documents or self.provider.exists(doc_id)

    @property
    def app(self) -> str:
        """The kind of documents this server hosts (``"computes"``, ``"creates"``, ...)."""
        return self.provider.app

    @property
    def state_schema(self) -> int:
        """The shape of the state of this hub's documents (what an unencrypted export must match to come in)."""
        return self.provider.state_schema

    def listing(self) -> list[dict]:
        """The documents on this server: ``{id, app, modified, online, description, tags}``, most recently changed
        first.

        ``online`` is the number of different people connected now. ``description`` and ``tags`` are what the owner
        chose to say about the document, kept plain in the file so that they can be read (and searched) without a
        password. No names and no content: whoever may reach the server may see that a document exists, and still
        needs its password to open it."""
        found = []
        for info in self.provider.documents():
            hosted = self._documents.get(info.id)
            online = len({c.account.user.casefold() for c in hosted.humans()}) if hosted else 0
            found.append(
                {
                    "id": info.id,
                    "app": info.app,
                    "modified": info.modified,
                    "online": online,
                    "description": info.description,
                    "tags": list(info.tags),
                }
            )
        return found

    def sizes(self) -> dict[str, int]:
        """The bytes each stored document takes on disk, by id (E3.15 S8); none for a store in memory."""
        sizes = getattr(self.provider, "sizes", None)
        return sizes() if sizes is not None else {}

    def disk(self) -> tuple[int, int] | None:
        """The free and the total bytes of the disk the documents are kept on; ``None`` for a store in memory."""
        root = getattr(self.provider, "root", None)
        if root is None:
            return None
        usage = shutil.disk_usage(root)
        return usage.free, usage.total

    def original(self, doc_id: str) -> bytes | None:
        """The file the document was imported from, if its store keeps one (D439)."""
        read = getattr(self.provider, "original", None)
        return read(doc_id) if read is not None else None

    def kept_fonts(self, doc_id: str) -> dict[str, bytes]:
        """The fonts a document keeps itself (D1044), by hash; none if its store keeps no fonts."""
        read = getattr(self.provider, "kept_fonts", None)
        return read(doc_id) if read is not None else {}

    def keep_fonts(self, doc_id: str, files: list[bytes]) -> None:
        """Keep font files in a document (D1044), if its store keeps fonts; the checks are the caller's
        (``DocumentFonts.keep``)."""
        keep = getattr(self.provider, "keep_fonts", None)
        if keep is not None:
            keep(doc_id, files)

    def uid_of(self, doc_id: str) -> str | None:
        """The random id of a stored document (D533), if its store gives documents one."""
        read = getattr(self.provider, "uid_of", None)
        return read(doc_id) if read is not None else None

    async def find(self, uid: str) -> StoredInfo | None:
        """The document with exactly this uid, if its store has one (D533); ``None`` otherwise."""
        look = getattr(self.provider, "find", None)
        return None if look is None else await asyncio.to_thread(look, uid)

    def keep_original(self, doc_id: str, data: bytes) -> bool:
        """Keep the file the document was imported from, if the store can; ``False`` if it cannot."""
        keep = getattr(self.provider, "keep_original", None)
        if keep is None:
            return False
        keep(doc_id, data)
        return True

    def describe(self, doc_id: str, description: str, tags: Sequence[str]) -> bool:
        """Say what a document that was just made is about, if its store can keep that (the plain part of the file,
        D103); ``False`` if it cannot. The owner changes them later with ``set_details``."""
        describe = getattr(self.provider, "describe", None)
        if describe is None:
            return False
        describe(doc_id, description, tags)
        return True

    async def place(self, doc_id: str, data: bytes) -> None:
        """Take a Claudia document file in as it is (D442): ``HubError('not_found')`` if this store cannot hold
        files, ``HubError('bad_request')`` if one of that name is here already or the file is not one of this app's,
        ``HubError('unavailable')`` if the server is full. A file whose uid is a document here already is refused
        in plain words, whatever its name (D533)."""
        place = getattr(self.provider, "place", None)
        if place is None:
            raise HubError("not_found", msg("this server keeps its documents in memory and cannot take in a file"))
        async with self._open_lock:
            if self.exists(doc_id):
                raise HubError("bad_request", msg("{id} is here already", id=doc_id))
            await self.ensure_room()
            try:
                await asyncio.to_thread(place, doc_id, data)
            except FileExistsError as exc:
                raise HubError("bad_request", msg("{id} is here already", id=doc_id)) from exc
            except DuplicateDocument as exc:
                raise HubError("bad_request", same_document_message(exc.existing)) from exc
            except ValueError as exc:
                raise HubError(
                    "bad_request", msg("{id} cannot be taken in: {reason}", id=doc_id, reason=message_of(exc))
                ) from exc
            self._known.add(doc_id)

    def tell_open_documents(self, kind: str, data: dict) -> None:
        """Publish an event of the server itself (no sender) to everybody in every document open now."""
        for hosted in list(self._documents.values()):
            hosted.document.publish(kind, None, data)

    def open_documents_asking_for(self, families: Collection[str]) -> int:
        """How many documents open now (a person has a window on one) have a style that asks for one of ``families``,
        whatever the letters' case: a count for Server settings ▸ Fonts, which never says which documents (D1805,
        D1804)."""
        wanted = {family.casefold() for family in families}
        return sum(
            1
            for hosted in self._documents.values()
            if hosted.humans()
            and any(need.family.casefold() in wanted for need in hosted.document.model.requirements().fonts)
        )

    def is_loaded(self, doc_id: str) -> bool:
        """Is the document open in memory now?"""
        return doc_id in self._documents

    @property
    def max_documents(self) -> int:
        """The most documents the server holds, all of its apps together (D432), as its :class:`Room` counts them."""
        return self.room.max_documents

    @max_documents.setter
    def max_documents(self, value: int) -> None:
        self.room.max_documents = value

    def share_room(self, room: Room) -> None:
        """Count this hub's documents in ``room`` from now on, together with the other hubs of the same server."""
        self.room = room
        room.join(self)

    async def count_known(self) -> int:
        """How many documents this hub holds, stored or open.

        Reading every document of the store is slow, so the store is read once, in a thread; after that every document
        the hub opens is added to what is known. Ids, not a number: a store may make a document's file before the hub
        opens it (the sealed store does, when it adds the first person), and counting the same document twice must not
        matter. (A document put into the folder by hand is only counted after a restart.)"""
        if not self._counted:
            self._known.update(info.id for info in await asyncio.to_thread(self.provider.documents))
            self._counted = True
        return len(self._known)

    def note_made(self, doc_id: str) -> None:
        """A document was made elsewhere (in its own process, E3.15 S3): count it, as one made here is counted."""
        self._known.add(doc_id)

    async def ensure_room(self) -> None:
        """``HubError('unavailable')`` if the server already holds as many documents as it may (see :class:`Room`)."""
        await self.room.ensure()

    async def open(self, doc_id: str, create: bool = False) -> HostedDocument:
        """The open document, loaded from storage (or created, if allowed) first."""
        self.check_id(doc_id)
        async with self._open_lock:
            hosted = self._documents.get(doc_id)
            if hosted is not None:
                hosted.touch()
                return hosted
            if self.provider.exists(doc_id):
                try:
                    document = await asyncio.to_thread(self.provider.open, doc_id)
                except DocumentSealed as exc:
                    raise HubError(
                        "sealed", msg("{id} cannot be opened yet: {reason}", id=doc_id, reason=message_of(exc))
                    ) from exc
                except ValueError as exc:
                    raise HubError(
                        "bad_request", msg("{id} cannot be opened: {reason}", id=doc_id, reason=message_of(exc))
                    ) from exc
                except OSError as exc:
                    log.exception("cannot read %s", doc_id)
                    raise HubError("internal", msg("{id} cannot be read", id=doc_id)) from exc
            elif create and self.allow_create:
                await self.ensure_room()
                document = await asyncio.to_thread(self.provider.create, doc_id)
            else:
                raise HubError("not_found", msg("no document {id!r}", id=doc_id))
            hosted = HostedDocument(
                doc_id,
                document,
                limits=self.limits,
                methods=self.methods,
                max_connections=self.max_connections,
                edit_timeout=self.edit_timeout,
                clock=self._clock,
                directory=self.directory,
                renderings=self.renderings,
                original=lambda: self.original(doc_id),
                uid=lambda: self.uid_of(doc_id),
                executor=self.executor_for(doc_id),
                font_catalogue=self.font_catalogue,
                template_library=self.template_library,
                kept_fonts=lambda: self.kept_fonts(doc_id),
                keep_fonts=lambda files: self.keep_fonts(doc_id, files),
                server_fonts=lambda: self.server_fonts,
                font_getter=lambda: self.font_getter,
                languages=lambda: self.languages,
                on_deleted=lambda: self._forget_deleted(doc_id),
            )
            journal = journal_of(document)
            if journal is not None:
                journal.write_with(self.journal_threads)
                journal.on_failure(lambda: self._lose(doc_id, hosted))
            if self.ai_factory is not None:
                self.ai_factory().attach(hosted)
            self._documents[doc_id] = hosted
            self._known.add(doc_id)
            hosted.render_unfinished()
            return hosted

    def _lose(self, doc_id: str, hosted: HostedDocument) -> None:
        """A sync of the document's journal failed (D2013): the windows are told and closed, and the document is evicted
        without packing, because in memory it is ahead of its disk. The next open rebuilds it from file and journal."""
        hosted.not_saved()
        if self._documents.get(doc_id) is not hosted:
            return  # it was let go of already (its release met the failure); what is open now is another one
        del self._documents[doc_id]
        self.forget_executor(doc_id)
        try:
            self.provider.release(doc_id)  # its barrier finds the failed queue and packs nothing
        except NotSaved:
            log.info("let go of %s without packing: its journal could not be written", doc_id)  # expected (D2013)
        except Exception:
            log.exception("cannot let go of %s after its journal failed", doc_id)

    # -- heavy jobs (D1882) ------------------------------------------------------------------
    def executor_for(self, doc_id: str) -> DocumentExecutor:
        """The executor of the heavy jobs of ``doc_id``: made for its first job (an import's, before the document)."""
        executor = self._executors.get(doc_id)
        if executor is None:
            executor = self._executors[doc_id] = DocumentExecutor(self.tokens, self.jobs, pool=self.make_pool)
        return executor

    def forget_executor(self, doc_id: str) -> None:
        """The document is let go of, or never came to be: its worker ends."""
        executor = self._executors.pop(doc_id, None)
        if executor is not None:
            with contextlib.suppress(RuntimeError):  # no loop running: nothing was ever started on one
                asyncio.get_running_loop().create_task(executor.stop())

    async def _stop_executors(self) -> None:
        executors, self._executors = list(self._executors.values()), {}
        for executor in executors:
            await executor.stop()

    def use_jobs(self, jobs: JobSettings) -> None:
        """New settings for heavy jobs (the settings pages): every executor runs its next job by them."""
        self.jobs = jobs
        for executor in self._executors.values():
            executor.settings = jobs
        if isinstance(self.tokens, LocalTokens):
            self.tokens.count = jobs.heavy_jobs

    def _forget_deleted(self, doc_id: str) -> None:
        """Let go of a document its owner deleted: its name is free again at once, and its worker ends."""
        self._documents.pop(doc_id, None)
        self.forget_executor(doc_id)

    # -- housekeeping ------------------------------------------------------------------------
    def _unload_idle(self) -> list[str]:
        """Tell people about lapsed locks and take documents nobody has used for a while out of memory (not yet
        released from storage). Returns their ids."""
        now = self._clock()
        gone = []
        for doc_id, hosted in list(self._documents.items()):
            hosted.sweep()
            if now - hosted.last_active > self.idle_unload and not hosted.humans():
                hosted.stop_rendering()
                del self._documents[doc_id]  # nothing is lost: its release writes what is queued first (D2015)
                self.forget_executor(doc_id)
                gone.append(doc_id)
        return gone

    def sweep(self) -> None:
        """Tell people about lapsed locks and unload documents nobody has used for a while (all in the caller's
        thread; the running server uses :meth:`housekeeping`, which lets go of storage in a thread)."""
        for doc_id in self._unload_idle():
            self.provider.release(doc_id)  # a sealed store forgets the document's keys

    async def housekeeping(self) -> None:
        """As :meth:`sweep`, but letting go of a document may take time (a sealed store packs it into its file), so
        that runs in a thread, and nobody can open the document again before it is done."""
        async with self._open_lock:
            for doc_id in self._unload_idle():
                try:
                    await asyncio.to_thread(self.provider.release, doc_id)
                except Exception:
                    log.exception("cannot let go of %s", doc_id)

    async def _sweep_loop(self) -> None:
        while True:
            await asyncio.sleep(self.sweep_interval)
            try:
                await self.housekeeping()
            except Exception:
                log.exception("housekeeping failed; will retry")

    async def start(self) -> None:
        """Start the housekeeping."""
        if self._task is None:
            self._task = asyncio.create_task(self._sweep_loop())

    async def stop(self) -> None:
        """Stop the housekeeping, end every document's worker, then let go of every open document (a sealed store
        packs them into their files). The workers end first (CODE-141): a heavy job still running fails, and is
        computed again after the restart, instead of landing its result in a store that is already closed."""
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        async with self._open_lock:
            for hosted in self._documents.values():  # no more heavy work is noticed, nor pictures made
                hosted.stop_rendering()
                if hosted.heavy_dispatch is not None:
                    hosted.heavy_dispatch.close()
            await self._stop_executors()
            for doc_id in list(self._documents):
                del self._documents[doc_id]
                try:
                    await asyncio.to_thread(self.provider.release, doc_id)
                except Exception:
                    log.exception("cannot let go of %s", doc_id)
            await self._stop_executors()  # one a request made while the documents were let go of (an import)
        await asyncio.to_thread(self.journal_threads.shutdown)  # every queue was drained when its document went
