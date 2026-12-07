"""What a document process asks of the main process (E3.15 S3, Q3 and Q6 of #707): the AI's model, the server's fonts,
and its templates.

The two sides are in this one module so that what one sends and the other reads are read together.

**The AI** (Q3; also where S7 cuts, D1889). The engine of a document's ai (``ai.Ai`` with its ``AiRouter``) runs in
the document's process: it reads the whole document and acts while it thinks. What it needs of the server is two
things only: who answers a question, given what the owners allowed (the server's ``ProviderDesk``), and the model's
answer to one request (``ModelRunner.answer``). The first is decided in the document process by a :class:`LinkedDesk`
from the desk's state, which the main process sends again whenever an administrator changes it; the second is a call,
:class:`LinkedRunner`, answered by the main process's runner.

**The fonts** (Q6; D1057, D1802). Adding a document's font to the server and getting one from a font source change
the server's fonts, which are the main process's: :class:`LinkedServerFonts` and :class:`LinkedFontGetter` stand for
``admin_fonts.ServerFonts`` and ``font_getting.FontGetter`` in a document process and ask the main process. Their
answers carry the server's font catalogue as it is after the change, so that the step that pins the font finds it.

**The templates** (E10.4, #746). The templates a presentation changes to are the server's, kept by the main process
(``template_library.TemplateLibrary``), which an administrator adds to and takes from at any time: a document process
asks for the one a person chose (:class:`LinkedTemplates`), and gets its file, as the main process has it now.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import logging
from collections.abc import Callable, Sequence
from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from claudia_ai import FailureReason, ModelError, ModelTimeout, ProviderError, Request, ToolSpec, Turn
from claudia_fonts import AddRefused, GetRefused

from .ai_desk import Failure, ProviderDesk, ProviderHealth
from .document_link import CallFailed, CallRefused, Link, LinkClosed, decode_text

if TYPE_CHECKING:
    from claudia_creates.template import Template
    from claudia_fonts import SourceFamily

    from .document_host import ProcessHost, RunningDocument
    from .document_plan import Shared

log = logging.getLogger("claudia_server")

#: How long a document waits for the main process to add a font to the server (it writes files).
FONT_ADD_TIMEOUT = 120.0
#: How long it waits for the main process to say which administrator a sign-in is.
ADMIN_TIMEOUT = 10.0
#: How long it waits for the main process to answer with a template's file.
TEMPLATE_TIMEOUT = 30.0
LOCAL, CLAUDE = "local", "claude"


# == in a document process ============================================================================================
class LinkedRunner:
    """A runner of the server's language model, as a document process sees it: its name, whether what it is asked
    leaves this computer, and its answers, which the main process's runner gives (``ai_answer``). ``slot`` is the
    desk's (``local`` or ``claude``), ``key`` which runner of the main process it stands for: one that was replaced
    answers no more."""

    def __init__(self, link: Link, slot: str, name: str, remote: bool, key: int):
        self._link = link
        self.slot = slot
        self.name = name
        self.remote = remote
        self.key = key

    async def answer(self, request: Request) -> Turn:
        """The model's answer to ``request``; ``ModelError`` (or one of its kinds) as the main process's runner raised
        it."""
        try:
            answer = await self._link.call("ai_answer", slot=self.slot, key=self.key, request=_request_data(request))
        except CallFailed as failed:
            raise model_error(failed) from failed
        except LinkClosed as exc:
            raise ModelError("the server is stopping") from exc
        if not isinstance(answer, Turn):
            raise ModelError("the model's answer did not come")
        return answer


class _LinkedHealth(ProviderHealth):
    """What went wrong with a provider: told to the main process, whose AI page shows it."""

    def __init__(self, link: Link):
        super().__init__()
        self._link = link

    def failed(self, failure: Failure) -> None:
        """Note it here and in the main process."""
        super().failed(failure)
        self._tell(provider=failure.provider, reason=failure.reason.value, detail=failure.detail, when=failure.when)

    def answered(self, provider: str) -> None:
        """Note it here and in the main process."""
        super().answered(provider)
        self._tell(provider=provider, reason=None)

    def _tell(self, **data: object) -> None:
        try:
            self._link.send("ai_health", **data)
        except LinkClosed:
            return


class LinkedDesk(ProviderDesk):
    """The server's ``ProviderDesk`` as a document process holds it: the same decisions, made from the state the main
    process sends (:func:`document_host.desk_state`), with :class:`LinkedRunner` in the place of its runners."""

    def __init__(self, link: Link, state: dict):
        super().__init__()
        self._link = link
        self.health = _LinkedHealth(link)
        self.take(state)

    def take(self, state: dict) -> None:
        """The desk as the main process has it now. A runner that is still the same one stays the same object, so
        that a question running on it goes on (``ProviderDesk.may_ask_claude`` compares runners)."""
        self.provider = str(state.get("provider"))
        self.approved = bool(state.get("approved"))
        self.local = self._runner(LOCAL, state.get(LOCAL), self.local)  # type: ignore[assignment]
        self.claude = self._runner(CLAUDE, state.get(CLAUDE), self.claude)  # type: ignore[assignment]

    def _runner(self, slot: str, found: dict | None, held: Any) -> LinkedRunner | None:  # noqa: ANN401
        if found is None:
            return None
        if isinstance(held, LinkedRunner) and held.key == found["key"]:
            return held
        return LinkedRunner(self._link, slot, str(found["name"]), bool(found["remote"]), int(found["key"]))

    def close(self) -> None:
        """Nothing to stop here: the runners are the main process's."""


def model_error(failed: CallFailed) -> ModelError:
    """The error of the main process's runner, as it raised it (:func:`refuse_model_error` made the call's error)."""
    sentence = decode_text(failed.message)
    if failed.code == "timeout":
        return ModelTimeout(sentence)
    if failed.code.startswith("provider:"):
        reason, _, detail = failed.code.removeprefix("provider:").partition(":")
        try:
            return ProviderError(FailureReason(reason), detail)
        except ValueError:
            return ProviderError(FailureReason.OTHER, detail)
    return ModelError(sentence)


class LinkedTokens:
    """The tokens of heavy jobs in a document process (D1882, ``document_executor.Tokens``): the main process holds
    the server's, and this asks it for one (one round trip) and gives it back. With the main process gone there is
    none, at once."""

    def __init__(self, link: Link):
        self._link = link

    async def take(self) -> bool:
        """See ``Tokens.take``."""
        try:
            return bool(await self._link.call("token"))
        except (LinkClosed, CallFailed):
            return False

    def give_back(self) -> None:
        """See ``Tokens.give_back``."""
        with contextlib.suppress(LinkClosed):
            self._link.send("token_back")


class LinkedServerFonts:
    """``admin_fonts.ServerFonts`` as a document process holds it (D1057): the server's name from ``shared``, the
    administrator of a sign-in and the adding of fonts asked of the main process. A document's method waits for both
    as it waited for the same work in one process."""

    def __init__(self, link: Link, shared: Shared):
        self._link = link
        self._shared = shared

    def name(self) -> str:
        """The server as a document's history names it (D1060)."""
        return self._shared.server_name or "this server"

    def administrator(self, token: str) -> str | None:
        """The administrator ``token`` signs in, ``None`` if it signs in nobody."""
        found = self._link.call_blocking("font_admin", ADMIN_TIMEOUT, token=token)
        return found if isinstance(found, str) else None

    def add(self, files: Sequence[tuple[str, bytes]], *, family: str, licence: str, admin: str) -> None:
        """Add ``files`` to the server as the collection ``family`` (``ServerFonts.add``); ``AddRefused`` as it
        says. The catalogue it answers with is this process's from now on."""
        sent = [[name, base64.b64encode(data).decode("ascii")] for name, data in files]
        try:
            catalogue = self._link.call_blocking(
                "font_add", FONT_ADD_TIMEOUT, files=sent, family=family, licence=licence, admin=admin
            )
        except CallFailed as failed:
            raise AddRefused(decode_text(failed.message)) from failed
        self._shared.catalogue = catalogue


class LinkedFontGetter:
    """``font_getting.FontGetter`` as a document process holds it (D1802): whether getting is on and its limit from
    ``shared``, the font sources looked in here (they ship with the server), and every Get asked of the main process,
    which runs one Get of a family for the whole server."""

    def __init__(self, link: Link, shared: Shared):
        self._link = link
        self._shared = shared
        self._listeners: dict[int, Callable[[str, int, int], None]] = {}
        self._numbers = iter(range(1, 2**62))

    @property
    def on(self) -> bool:
        """Whether the server gets open fonts now."""
        return bool((self._shared.getting or {}).get("on"))

    @property
    def limit(self) -> int:
        """The most bytes fonts got from font sources may take on the server."""
        return int((self._shared.getting or {}).get("limit", 0))

    def find(self, family: str) -> SourceFamily | None:
        """What the first font source that has ``family`` has of it; ``None`` while getting is off."""
        from claudia_fonts import FontSources  # noqa: PLC0415 - the list of sources loads when it is looked in

        return FontSources.shipped().find(family) if self.on else None

    @staticmethod
    def fits(family: SourceFamily) -> bool:
        """As ``FontGetter.fits``."""
        from .font_getting import FontGetter  # noqa: PLC0415

        return FontGetter.fits(family)

    async def get(self, family: SourceFamily, listener: Callable[[str, int, int], None], _document: object) -> None:
        """Get ``family`` onto the server, or wait for the Get of it that runs (``FontGetter.get``); ``listener`` hears
        how it goes, ``GetRefused`` when nothing was added. The catalogue it answers with is this process's from now
        on."""
        number = next(self._numbers)
        self._listeners[number] = listener
        try:
            catalogue = await self._link.call("font_get", family=family.family, listen=number)
        except CallFailed as failed:
            raise GetRefused(failed.code, decode_text(failed.message)) from failed
        except LinkClosed as exc:
            raise GetRefused("server-error", "the server is stopping") from exc
        finally:
            self._listeners.pop(number, None)
        self._shared.catalogue = catalogue

    def heard(self, message: dict) -> None:
        """How a Get goes (``font_progress`` from the main process)."""
        listener = self._listeners.get(message.get("listen"))  # type: ignore[arg-type]
        if listener is not None:
            listener(str(message["state"]), int(message["done"]), int(message["total"]))


class LinkedTemplates:
    """``template_library.TemplateLibrary`` as a document process holds it: each template it is asked for is asked of
    the main process (``template``), so that one added or removed a moment ago is as the server has it."""

    def __init__(self, link: Link):
        self._link = link

    def get(self, template_id: str) -> Template | None:
        """The template with this id, or ``None`` when the server has none."""
        data = self._link.call_blocking("template", TEMPLATE_TIMEOUT, template=template_id)
        if not isinstance(data, str):
            return None
        from .template_library import read_template_file  # noqa: PLC0415 - only a presentation asks

        return read_template_file(base64.b64decode(data))


def _request_data(request: Request) -> dict:
    """A request to the model as JSON (what a document process sends is never a pickle, ``document_link``)."""
    data = asdict(request)
    data["history"] = [dict(item) for item in request.history]
    data["exchange"] = [dict(item) for item in request.exchange]
    return data


# == in the main process ==============================================================================================
def request_of(data: dict) -> Request:
    """The request a document process sent (:func:`_request_data`), checked as it is read."""

    def messages(found: object) -> tuple[dict[str, str], ...]:
        if not isinstance(found, list):
            raise ValueError("messages are a list")
        return tuple({str(k): str(v) for k, v in item.items()} for item in found if isinstance(item, dict))

    tools = tuple(ToolSpec(**{k: str(v) for k, v in tool.items()}) for tool in data.get("tools") or [])
    return Request(
        asker=str(data["asker"]),
        text=str(data["text"]),
        context=str(data.get("context", "")),
        tools=tools,
        history=messages(data.get("history", [])),
        exchange=messages(data.get("exchange", [])),
        persona=str(data.get("persona", "")),
        skills=str(data.get("skills", "")),
    )


def refuse_model_error(error: ModelError) -> CallRefused:
    """A runner's error as the answer to the call (:func:`model_error` makes it again)."""
    if isinstance(error, ModelTimeout):
        return CallRefused("model", "timeout", str(error))
    if isinstance(error, ProviderError):
        return CallRefused("model", f"provider:{error.reason.value}:{error.detail}", str(error))
    return CallRefused("model", "error", str(error))


async def answer_ai(host: ProcessHost, args: dict) -> Turn:
    """``ai_answer``: the answer of the desk's runner of ``slot``, if it is still the one ``key`` names."""
    desk = host.desk
    runner = None if desk is None else (desk.local if args.get("slot") == LOCAL else desk.claude)
    if runner is None or id(runner) != args.get("key"):
        raise CallRefused("model", "error", "this model was switched off")
    try:
        return await runner.answer(request_of(dict(args["request"])))
    except ModelError as error:
        raise refuse_model_error(error) from error


def note_ai_health(host: ProcessHost, message: dict) -> None:
    """``ai_health``: what a document process noted about a provider, noted on the server's desk."""
    desk = host.desk
    if desk is None:
        return
    provider = str(message.get("provider"))
    if message.get("reason") is None:
        desk.health.answered(provider)
        return
    try:
        reason = FailureReason(message["reason"])
    except ValueError:
        reason = FailureReason.OTHER
    desk.health.failed(Failure(provider, reason, str(message.get("detail", "")), str(message.get("when", ""))))


def answer_font_admin(host: ProcessHost, args: dict) -> str | None:
    """``font_admin``: the administrator a sign-in token is (``ServerFonts.administrator``)."""
    server_fonts = host.state.server_fonts
    token = args.get("token")
    return server_fonts.administrator(token) if server_fonts is not None and isinstance(token, str) else None


async def answer_font_add(host: ProcessHost, args: dict) -> object:
    """``font_add``: add a document's fonts to the server (``ServerFonts.add``); the catalogue after it. The files are
    written in a thread: on the main loop they would hold up every document of the server (S5, #709)."""
    server_fonts = host.state.server_fonts
    if server_fonts is None:
        raise CallRefused("font", "refused", "this server takes no fonts from a document")
    files = [(str(name), base64.b64decode(data)) for name, data in args.get("files") or []]
    try:
        await asyncio.to_thread(
            server_fonts.add, files, family=str(args["family"]), licence=str(args["licence"]), admin=str(args["admin"])
        )
    except AddRefused as exc:
        raise CallRefused("font", "refused", str(exc)) from exc
    return host.hub.font_catalogue()


async def answer_font_get(host: ProcessHost, running: RunningDocument, args: dict) -> object:
    """``font_get``: get a family onto the server for the document of ``running`` (``FontGetter.get``), telling it how
    the Get goes; the catalogue after it."""
    getter = host.state.getter
    found = getter.find(str(args.get("family"))) if getter is not None else None
    if getter is None or found is None:
        raise CallRefused("font", "not-expected", "no font source has this family")
    listen = args.get("listen")

    def listener(state: str, done: int, total: int) -> None:
        running.tell("font_progress", listen=listen, state=state, done=done, total=total)

    try:
        await getter.get(found, listener, running)  # one Get of a family for the whole server; the others wait
    except GetRefused as refused:
        raise CallRefused("font", refused.code, str(refused)) from refused
    return host.hub.font_catalogue()


def answer_template(host: ProcessHost, args: dict) -> str | None:
    """``template``: the file of the server's template with that id, in base64 (what crosses the link is JSON); ``None``
    when the server has none."""
    library = host.hub.template_library()
    template_id = args.get("template")
    found = library.get(template_id) if library is not None and isinstance(template_id, str) else None
    if found is None:
        return None
    from claudia_core.clock import utc_now  # noqa: PLC0415 - only a presentation asks

    from .template_library import template_file  # noqa: PLC0415

    data = template_file(found.model, found.info, exporter="this server", exported_at=utc_now())
    return base64.b64encode(data).decode("ascii")
