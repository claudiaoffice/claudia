"""``/api/admin/*``: the server settings pages, and nothing else (E3.1, D5x).

Everything here is about the *server* — who may configure it and what it is configured to do — never about a
document; a document's own protocol (``app.py``) does not call into this module and this module does not call into
it. Every route but ``status``, ``setup``, ``setup-code`` and ``login`` needs a current administrator session
(``Authorization: Bearer <token>``, issued by ``login`` or ``setup``); :func:`admin_router` is the one way in.

``AdminContext`` is everything the routes need that is not already on the ``Suite``: the administrators themselves,
their sessions, the server's settings, where to persist both, whether this server is exposed beyond this computer
(decided once, at bind time, from the already-existing ``is_loopback`` signal: see ``cli.py``), and ``AiRuntime`` for
the one setting that is more than a value to remember — changing the AI model restarts the model itself (see
:meth:`AiRuntime.apply`). The one thing it does *not* carry is a way to change the access secret: that belongs to the
``Gateway`` that ``create_app`` builds, so ``admin_router`` takes it as a plain function instead (there is no other
reason for this module to know what a ``Gateway`` is)."""

import asyncio
import contextlib
import logging
import math
import secrets
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Request

from claudia_ai import ClaudeModel, FailureReason, ModelError, ModelRunner, OpenVinoModel, ProviderError
from claudia_ai.claude import DEFAULT_BASE_URL
from claudia_core import DocumentModel
from claudia_core.clock import utc_now
from claudia_typeset.programs import EngineUnavailable, resolve_program

from . import documents_view
from .admin import AdminAccount, AdminDirectory, needs_administrator
from .admin_fonts import FontsPageServer, font_admin_routes
from .admin_sessions import AdminSessions
from .admin_start import ResetNote, dismiss_reset_note
from .admin_templates import template_admin_routes
from .ai import Ai
from .ai_desk import ProviderDesk, Runner
from .ai_server_runner import AiServerRunner, AiServerStart
from .apps.creates.template_library import TemplateLibrary
from .apps.registry import has_lens, routed_ai_for
from .fonts import FontService
from .http_refusal import Refused
from .i18n import message_of, msg
from .kdf_policy import KdfPolicy, check_target
from .languages import LanguageService
from .login_throttle import LoginThrottle
from .server_settings import (
    CLAUDE,
    LOCAL,
    PROVIDERS,
    STAND_IN,
    AiSettings,
    Changed,
    ClaudeSettings,
    JobSettings,
    ProcessSettings,
    ServerSettings,
    TypesetSettings,
    save_admins,
    save_settings,
)
from .setup_code import SetupCode, remove_code
from .suite import Suite
from .typeset_check import check_identity

log = logging.getLogger("claudia_server")
JsonBody = Annotated[dict, Body()]


def ai_factories_for(models: Iterable[type[DocumentModel]], desk: ProviderDesk) -> dict[str, Callable[[], Ai] | None]:
    """The factory that makes the ai of each app, by app. Each ai asks ``desk`` who answers a question (the scripted
    stand-in, the local model or Claude, E7.11). ``None`` for an app that has neither a stand-in nor a language-model
    lens."""
    return {model.app: routed_ai_for(model, desk) for model in models}


def any_lens(models: Iterable[type[DocumentModel]]) -> bool:
    """Can a language model work in at least one of these apps?"""
    return any(has_lens(model) for model in models)


class AiRefused(ValueError):
    """Anthropic did not accept what the administrator applied; ``reason`` says why (it is on the page, E7.11)."""

    def __init__(self, reason: FailureReason, sentence: str):
        super().__init__(sentence)
        self.reason = reason


APPROVAL_SENTENCE = msg("Document content is sent to Anthropic when someone asks @ai.")
MAX_SERVER_NAME = 80
"""The longest name a server may be given (D1060): it goes into history lines and onto the settings pages."""
TEST_QUESTION = [{"role": "user", "content": "Answer with the single word: ok."}]


@dataclass
class AiRuntime:
    """Where the admin API finds, and changes, the ai's language model while the server runs.

    ``enabled`` is ``False`` for a server started with ``--no-ai``: an operator's own decision that the
    settings pages must not be able to undo. ``models`` are the document models of the server's apps — the
    model-driven ai is described to the language model in their terms (``apps.model_ai_for``); one
    model serves all of them (D432)."""

    models: tuple[type[DocumentModel], ...]
    enabled: bool
    desk: ProviderDesk = field(default_factory=ProviderDesk)
    """The providers and whether Claude was approved, as the settings page set them (``ProviderDesk``)."""
    anthropic_key: str | None = None
    """A provider key the operator gave (``ANTHROPIC_API_KEY``, ``--anthropic-key-file``): it wins over the saved one
    (D154), and the settings page cannot change or remove it."""
    anthropic_url: str | None = None
    """The address of Anthropic, for tests and a proxy. Never a field of a page, as it would send the key anywhere."""
    ai_server: bool = False
    """Does the local model run in an AI server of its own (D1970)? So it does whenever documents run in processes."""

    def key_in_use(self, settings: AiSettings) -> str | None:
        """The provider key that is used: the operator's, else the saved one."""
        return self.anthropic_key or settings.claude.key

    def claude_model(self, settings: AiSettings) -> ClaudeModel:
        """Claude, as ``settings`` describe it. ``ValueError`` if there is no key."""
        key = self.key_in_use(settings)
        if key is None:
            raise ValueError(msg("Claude needs a provider key."))
        return ClaudeModel(
            key, settings.claude.model, base_url=self.anthropic_url or DEFAULT_BASE_URL, read_timeout=settings.timeout
        )

    async def _test_claude(self, settings: AiSettings) -> None:
        """Ask Claude one question, so that a wrong key or model is found where the administrator is looking."""
        model = self.claude_model(settings)
        try:
            await asyncio.to_thread(model.generate, TEST_QUESTION, max_new_tokens=8, stop=lambda: False)
        except ProviderError as error:
            sentence = error.reason.admin_sentence(
                model=settings.claude.model, seconds=settings.timeout, detail=error.detail
            )
            raise AiRefused(error.reason, sentence) from error

    @property
    def runner(self) -> Runner | None:
        """The local model that is loaded, if any."""
        return self.desk.local

    def claude_runner(self, settings: AiSettings) -> ModelRunner:
        """Claude behind its own worker, as ``settings`` describe it. ``ValueError`` if there is no key."""
        return ModelRunner(
            self.claude_model(settings), max_new_tokens=settings.claude.max_tokens, timeout=settings.timeout
        )

    async def apply(self, suite: Suite, settings: AiSettings) -> None:
        """Make ``settings`` the ai's configuration in every app of ``suite``, from now on: for every question
        asked after this, in documents opened before as well as after (each document's router asks the desk, E7.11).
        A question that is running on a model this replaces is stopped. Closes what it replaces.

        The local model is loaded whenever a model folder is set and the provider is not the stand-in: with Claude
        chosen it is what answers in documents whose owners did not allow Claude.

        ``ValueError`` if the ai is disabled for this server, the model cannot be loaded, Anthropic does not accept the
        key, or none of this server's apps has an ai for the model."""
        if not self.enabled:
            raise ValueError(msg("the ai is disabled for this server (it was started with --no-ai)"))
        if settings.provider == CLAUDE:
            await self._test_claude(settings)
        local = None
        if settings.model_dir and settings.provider != STAND_IN:
            local = await self._load(settings.model_dir, settings, required=settings.provider == LOCAL)
        claude = self.claude_runner(settings) if settings.provider == CLAUDE else None
        replaced = self.desk.install(
            provider=settings.provider, local=local, claude=claude, approved=settings.claude.confirmed is not None
        )
        for app, factory in ai_factories_for(self.models, self.desk).items():
            module = suite.module(app)
            if module is not None:
                module.use_ai(factory)
        for module in suite:
            # who answers `@ai` changed: an open window asks again, as when the owners' consent changes (UX-75)
            module.tell_open_documents("ai_consent_changed", {"provider": settings.provider})
        for runner in replaced:
            await asyncio.to_thread(runner.close)

    def local_runner(self, model_dir: str, device: str, max_tokens: int, timeout: float) -> Runner:
        """The local model of ``model_dir`` on ``device``: in an AI server of its own when documents run in processes
        (D1970), else in this process. Blocks until it is loaded; ``ModelError`` if it cannot be."""
        if not self.ai_server:
            return ModelRunner(OpenVinoModel(model_dir, device), max_new_tokens=max_tokens, timeout=timeout)
        runner = AiServerRunner(
            AiServerStart.of_folder(model_dir, device, max_tokens, timeout), health=self.desk.health, now=self.desk.now
        )
        runner.start()
        failure = runner.loaded()
        if failure is not None:
            runner.close()
            raise ModelError(failure)
        return runner

    async def _load(self, model_dir: str, settings: AiSettings, *, required: bool) -> Runner | None:
        """The local model of ``model_dir``. With ``Claude`` as the provider a model that cannot be loaded is not a
        reason to refuse Claude: the stand-in answers where the model would have."""
        try:
            runner = await asyncio.to_thread(
                self.local_runner, model_dir, settings.device, settings.max_tokens, settings.timeout
            )
        except ModelError as exc:
            if not required:
                log.warning("the local model could not be loaded, the stand-in answers instead: %s", exc)
                return None
            raise ValueError(str(exc)) from exc
        if required and not any_lens(self.models):
            await asyncio.to_thread(runner.close)
            raise ValueError(msg("this server's document model has no ai yet"))
        return runner


@dataclass
class AdminContext:
    """Everything the admin API needs besides the ``Suite`` itself."""

    admins: AdminDirectory
    sessions: AdminSessions
    settings: ServerSettings
    state_dir: Path
    ai_runtime: AiRuntime
    exposed: bool
    fonts: FontService | None = None
    """The server's fonts, for Server settings ▸ Fonts (``admin_fonts``); ``None`` for a server without them."""
    templates: TemplateLibrary | None = None
    """The server's templates, for Server settings ▸ Templates (``admin_templates``); ``None`` for a server without."""
    kdf: KdfPolicy | None = None
    """What password hashing costs for new documents, for Server settings ▸ Security (D1267); ``None`` for a server
    that keeps no documents of its own."""
    setup_code: SetupCode | None = None
    """The code that ``setup`` asks for while nobody is named (D1370, D1371); ``None`` once somebody is, and for a
    server that made none, which then lets nobody set up."""
    reset_note: ResetNote | None = None
    """When the administrators were last reset from the console, until one of them dismisses it (D1375)."""
    languages: LanguageService | None = None
    """The server's language packages and detectors, for Server settings ▸ Writing tools (E17.2, D1856); ``None`` for
    a server without them."""


def _bearer_token(request: Request) -> str | None:
    scheme, _, token = (request.headers.get("authorization") or "").partition(" ")
    return token.strip() if scheme.lower() == "bearer" else None


def _account_dict(account: AdminAccount, *, signed_in_as: str) -> dict:
    return {"name": account.name, "added": account.added, "you": account.name == signed_in_as}


def _diagnose_typeset(typeset: TypesetSettings) -> dict[str, dict]:
    """Whether ``xelatex`` and ``pdftocairo`` can be found as ``typeset`` configures them, right now. Cheap: this
    only looks at the file system and the ``PATH``, it does not run either program."""
    result: dict[str, dict] = {}
    for setting, value in (("xelatex", typeset.xelatex), ("pdftocairo", typeset.pdftocairo)):
        try:
            program = resolve_program(setting, value, setting)
        except EngineUnavailable as exc:
            result[setting] = {"ok": False, "detail": str(exc)}
        else:
            result[setting] = {"ok": True, "detail": str(program)}
    return result


ADMIN_LOGIN = (
    "\x00admin"  # the "document" of the administrators' sign-in in the login counters: no document is called so
)
ADMIN_SETUP = "\x00setup"  # the same for tries of the setup code (D1371); its "name" is always empty
WRONG_CODE = msg("that is not this server's setup code; look in the log of its last start (a restart makes a new code)")
TAKEN = msg("this server already has an administrator; sign in to add another")


def _too_many(seconds: float) -> Refused:
    """429 with the wait in ``Retry-After`` and ``retry_after`` (D1266)."""
    whole = max(1, math.ceil(seconds))
    return Refused(
        429,
        msg("too many tries; try again in {seconds} s", seconds=whole),
        headers={"Retry-After": str(whole)},
        retry_after=whole,
    )


def _check_code(context: AdminContext, throttle: LoginThrottle | None, address: str, given: object) -> None:
    """Refuse a try of the setup code unless ``given`` is this run's code (D1371): 429 inside a wait, 409 once somebody
    is named, 403 for a wrong code (counted against ``address``)."""
    if throttle is not None and (wait := throttle.check(address, ADMIN_SETUP, "")) > 0:
        raise _too_many(wait)
    if len(context.admins) > 0:
        raise HTTPException(409, TAKEN)
    if context.setup_code is None or not context.setup_code.matches(given):
        if throttle is not None:
            throttle.failed(address, ADMIN_SETUP, "")
        raise HTTPException(403, WRONG_CODE)


def _identity_routes(
    router: APIRouter,
    context: AdminContext,
    require_admin: Callable,
    throttle: LoginThrottle | None,
    address_of: Callable[[Request], str],
) -> None:
    """``status``, ``setup``, ``login``, ``logout``, ``me``: becoming and being an administrator."""
    Signedin = Annotated[str, Depends(require_admin)]

    @router.get("/status")
    async def status():
        """Public: whether this server needs somebody to become its first administrator (``exposed`` and nobody
        is one yet), and whether ``setup`` asks for a setup code (``setup_code``: never the code itself, D1371). A
        settings page checks this before anything else, since it decides what to show.

        ``administrator`` is the earliest-added administrator's name, or ``null`` if there is none yet — a hint a
        client can turn into a friendly label ("<name>'s server") before anyone has signed in to this server in
        this browser; it carries no authority and nothing here requires a session. ``name`` is the server's own name
        (D1060), or ``null`` while nobody named it: the label the pages prefer to the administrator's (D168)."""
        needs = needs_administrator(context.exposed, len(context.admins))
        first = context.admins.list_admins()
        return {
            "needs_administrator": needs,
            "exposed": context.exposed,
            "administrator": first[0].name if first else None,
            "name": context.settings.name,
            "setup_code": not first and context.setup_code is not None,
        }

    @router.post("/setup-code", status_code=204)
    async def check_setup_code(body: JsonBody, request: Request):
        """Is this the setup code? For a code that came with a link (D1372); a try like any other."""
        _check_code(context, throttle, address_of(request), body.get("code"))

    @router.post("/setup")
    async def setup(body: JsonBody, request: Request):
        """Become this server's first administrator, with the setup code of this run (D1370). Refused once it has
        one — sign in and add another instead."""
        _check_code(context, throttle, address_of(request), body.get("code"))
        name, password = body.get("name"), body.get("password")
        if not (isinstance(name, str) and isinstance(password, str)):
            raise HTTPException(400, msg("a name and a password are needed"))
        try:
            account = await asyncio.to_thread(context.admins.add, name, password, added=utc_now())
        except ValueError as exc:
            raise HTTPException(400, message_of(exc)) from exc
        save_admins(context.state_dir, context.admins)
        context.setup_code = None
        remove_code(context.state_dir)
        if throttle is not None:
            throttle.succeeded(address_of(request))
        token = context.sessions.issue(account.name)
        return {"token": token, "admin": _account_dict(account, signed_in_as=account.name)}

    @router.post("/login")
    async def login(body: JsonBody, request: Request):
        """Sign in as an existing administrator. Failed sign-ins wait longer each time (D1266): inside a wait the
        answer is 429 with the seconds in ``Retry-After`` and ``retry_after``, before any hashing."""
        name, password = body.get("name"), body.get("password")
        address = address_of(request)
        if throttle is not None and (wait := throttle.check(address, ADMIN_LOGIN, name)) > 0:
            raise _too_many(wait)
        account = await asyncio.to_thread(context.admins.verify, name, password)
        if account is None:
            if throttle is not None:
                throttle.failed(address, ADMIN_LOGIN, name)
            raise HTTPException(401, msg("wrong name or password"))
        if throttle is not None:
            throttle.succeeded(address)
        token = context.sessions.issue(account.name)
        return {"token": token, "admin": _account_dict(account, signed_in_as=account.name)}

    @router.post("/logout", status_code=204)
    async def logout(request: Request):
        """End the current session. Nothing happens if it already had, so signing out twice is not an error."""
        context.sessions.revoke(_bearer_token(request))

    @router.get("/me")
    async def me(admin: Signedin):
        return {"name": admin}


def _admin_routes(router: APIRouter, context: AdminContext, require_admin: Callable) -> None:
    """Administrators managing themselves and each other, once at least one of them is signed in."""
    Signedin = Annotated[str, Depends(require_admin)]

    def _save() -> None:
        save_admins(context.state_dir, context.admins)

    @router.get("/reset-note")
    async def reset_note(admin: Signedin):
        """When the administrators were last reset from the console and who they were (D1375), or ``null``."""
        note = context.reset_note
        return None if note is None else note.to_data()

    @router.delete("/reset-note", status_code=204)
    async def dismiss_reset(admin: Signedin):
        """An administrator has read the note: nobody sees it again. Dismissing twice is no error."""
        context.reset_note = None
        dismiss_reset_note(context.state_dir)

    @router.get("/admins")
    async def list_admins(admin: Signedin):
        return [_account_dict(account, signed_in_as=admin) for account in context.admins.list_admins()]

    @router.post("/admins")
    async def add_admin(admin: Signedin, body: JsonBody):
        name, password = body.get("name"), body.get("password")
        if not (isinstance(name, str) and isinstance(password, str)):
            raise HTTPException(400, msg("a name and a password are needed"))
        try:
            account = await asyncio.to_thread(context.admins.add, name, password, added=utc_now())
        except ValueError as exc:
            raise HTTPException(400, message_of(exc)) from exc
        _save()
        return _account_dict(account, signed_in_as=admin)

    @router.delete("/admins/{name}", status_code=204)
    async def remove_admin(name: str, admin: Signedin):
        try:
            context.admins.remove(name)
        except KeyError:
            raise HTTPException(404, msg("“{name}” is not an administrator", name=name)) from None
        except ValueError as exc:
            raise HTTPException(409, message_of(exc)) from exc
        context.sessions.revoke_all_of(name)
        _save()

    @router.post("/admins/{name}/password", status_code=204)
    async def change_password(name: str, admin: Signedin, body: JsonBody):
        password = body.get("password")
        if not isinstance(password, str):
            raise HTTPException(400, msg("a password is needed"))
        try:
            await asyncio.to_thread(context.admins.change_password, name, password)
        except KeyError:
            raise HTTPException(404, msg("“{name}” is not an administrator", name=name)) from None
        except ValueError as exc:
            raise HTTPException(400, message_of(exc)) from exc
        _save()


def settings_view(context: AdminContext) -> dict:
    """What a settings page shows: the public settings, how the LaTeX programs were found, and what password hashing
    costs for new documents now (``None`` for a server with no sealed documents)."""
    kdf = context.kdf.describe() if context.kdf is not None else None
    diagnosis = _diagnose_typeset(context.settings.typeset)
    view = context.settings.to_public_dict()
    key = context.ai_runtime.key_in_use(context.settings.ai)
    view["ai"]["claude"] |= {
        "key_set": key is not None,
        "key_tail": key[-4:] if key else None,
        "key_from_operator": context.ai_runtime.anthropic_key is not None,
    }
    view["ai"] |= _ai_state(context)
    return {**view, "typeset_diagnosis": diagnosis, "kdf": kdf, "detectors": _detectors(context)}


def _detectors(context: AdminContext) -> dict:
    """What Server settings ▸ Writing tools lists (E17.2, D1856): every detector the server has, with its version, the
    one in use, and the detector files left out at start with why."""
    service = context.languages
    if service is None:
        return {"available": [], "in_use": None, "left_out": []}
    return {
        "available": [{"name": d.name, "version": d.version} for d in service.detectors.values()],
        "in_use": service.detector.name,
        "left_out": [{"file": name, "why": why} for name, why in service.detectors_left_out],
    }


def _ai_state(context: AdminContext) -> dict:
    """What answers now and what went wrong with it last, in the words of the AI page (E7.11)."""
    desk, settings = context.ai_runtime.desk, context.settings.ai
    failure = desk.health.last
    last_error = None
    if failure is not None:
        sentence = (
            failure.detail  # the local model's sentence is its own (D1973)
            if failure.provider == LOCAL
            else failure.reason.admin_sentence(
                model=settings.claude.model, seconds=settings.timeout, detail=failure.detail
            )
        )
        last_error = {
            "provider": failure.provider,
            "reason": failure.reason.value,
            "sentence": sentence,
            "when": failure.when,
        }
    return {"answering": desk.answering_now().to_data(), "last_error": last_error}


def _name_route(router: APIRouter, context: AdminContext, require_admin: Callable) -> None:
    """The server's own name (D1060)."""
    Signedin = Annotated[str, Depends(require_admin)]

    @router.put("/settings/name")
    async def set_name(admin: Signedin, body: JsonBody):
        """The server's own name (D1060), one line of at most ``MAX_SERVER_NAME`` characters; a blank one takes it
        away, and a document's history says "this server" again."""
        value = body.get("name")
        if not isinstance(value, str) or len(value.strip()) > MAX_SERVER_NAME or not value.strip().isprintable():
            raise HTTPException(
                400, msg("the name must be one line of at most {limit} characters", limit=MAX_SERVER_NAME)
            )
        context.settings.name = value.strip() or None
        context.settings.note_changed("name", admin)
        save_settings(context.state_dir, context.settings)
        return settings_view(context)


def _document_limit_routes(router: APIRouter, suite: Suite, context: AdminContext, require_admin: Callable) -> None:
    """The limits of documents: the most the server holds, and the most open at once (D1888)."""
    Signedin = Annotated[str, Depends(require_admin)]

    def _dict() -> dict:
        return settings_view(context)

    def _save() -> None:
        save_settings(context.state_dir, context.settings)

    @router.put("/settings/max-documents")
    async def set_max_documents(admin: Signedin, body: JsonBody):
        value = body.get("max_documents")
        if not (isinstance(value, int) and not isinstance(value, bool) and value >= 1):
            raise HTTPException(400, msg("max_documents must be a whole number of at least 1"))
        suite.max_documents = value
        context.settings.max_documents = value
        context.settings.note_changed("max_documents", admin)
        _save()
        return _dict()

    @router.put("/settings/most-open-documents")
    async def set_most_open_documents(admin: Signedin, body: JsonBody):
        value = body.get("most_open_documents")
        if not (isinstance(value, int) and not isinstance(value, bool) and value >= 1):
            raise HTTPException(400, msg("most_open_documents must be a whole number of at least 1"))
        suite.most_open_documents = value
        context.settings.most_open_documents = value
        context.settings.note_changed("most_open_documents", admin)
        _save()
        return _dict()

    @router.put("/settings/processes")
    async def set_processes(admin: Signedin, body: JsonBody):
        """How the supervisor watches the document processes (D1886): any of ``stall_log_seconds``,
        ``stall_kill_seconds`` and ``memory_mib``; what is not sent stays as it is."""
        known = asdict(context.settings.processes)
        unknown = set(body) - set(known)
        if unknown:
            raise HTTPException(400, msg("unknown settings: {names}", names=", ".join(sorted(unknown))))
        try:
            chosen = ProcessSettings(**{**known, **body}).checked()
        except ValueError as exc:
            raise HTTPException(400, message_of(exc)) from exc
        suite.watch(chosen)
        context.settings.processes = chosen
        context.settings.note_changed("processes", admin)
        _save()
        return _dict()


def _job_routes(router: APIRouter, suite: Suite, context: AdminContext, require_admin: Callable) -> None:
    """How the heavy jobs of the documents run (D1882, E3.15 S5)."""
    Signedin = Annotated[str, Depends(require_admin)]

    @router.put("/settings/jobs")
    async def set_jobs(admin: Signedin, body: JsonBody):
        """How the heavy jobs of the documents run (D1882, E3.15 S5): any of ``heavy_jobs`` (how many at once on the
        server), ``wait_seconds``, ``idle_seconds`` and ``limits`` (seconds by kind of job: ``formula``, ``import``,
        ``export``); what is not sent stays as it is."""
        known = asdict(context.settings.jobs)
        unknown = set(body) - set(known)
        if unknown:
            raise HTTPException(400, msg("unknown settings: {names}", names=", ".join(sorted(unknown))))
        limits = body.get("limits", {})
        if not isinstance(limits, dict) or set(limits) - set(known["limits"]):
            raise HTTPException(400, msg("a time limit is for a formula, an import or an export"))
        try:
            chosen = JobSettings(**{**known, **body, "limits": {**known["limits"], **limits}}).checked()
        except (TypeError, ValueError) as exc:
            raise HTTPException(400, message_of(exc)) from exc
        suite.use_jobs(chosen)
        context.settings.jobs = chosen
        context.settings.note_changed("jobs", admin)
        save_settings(context.state_dir, context.settings)
        return settings_view(context)


def _ai_server_routes(router: APIRouter, context: AdminContext, require_admin: Callable) -> None:
    """The AI server of the local model on the AI page (E3.15 S8): how it is, and starting it again (D1973)."""
    Signedin = Annotated[str, Depends(require_admin)]

    def _ai_server() -> AiServerRunner | None:
        """The AI server of the local model, while the local model answers and runs in one (D1970)."""
        desk = context.ai_runtime.desk
        return desk.local if desk.provider == LOCAL and isinstance(desk.local, AiServerRunner) else None

    @router.get("/ai/server")
    async def ai_server_state(admin: Signedin):
        """How the AI server is, for the AI page (E3.15 S8): ``{"server": null}`` where there is none."""
        runner = _ai_server()
        return {"server": None if runner is None else await asyncio.to_thread(runner.status)}

    @router.post("/ai/server/start-again")
    async def start_ai_server_again(admin: Signedin):
        """Start the AI server again after it was held down (D1973): its ends are forgotten."""
        runner = _ai_server()
        if runner is None:
            raise HTTPException(404, msg("the local model does not run in an AI server here"))
        try:
            await asyncio.to_thread(runner.start_again)
        except ModelError as exc:
            raise HTTPException(503, str(exc)) from exc
        log.warning("%s started the AI server again", admin)
        return {"server": await asyncio.to_thread(runner.status)}


def _held_routes(router: APIRouter, suite: Suite, require_admin: Callable) -> None:
    """The documents the supervisor holds closed after their process died too often (D1886), and opening one again.
    A server whose documents run in its own process has no supervisor: it holds none."""
    Signedin = Annotated[str, Depends(require_admin)]

    @router.get("/documents/kept")
    async def kept_documents(admin: Signedin):
        """What the server keeps: each app's documents with their size on disk, the largest, the free disk (S8)."""
        return await asyncio.to_thread(documents_view.kept, suite)

    @router.get("/documents/in-use")
    async def documents_in_use(admin: Signedin):
        """What runs now: each open document's process, its people, memory and deaths, and those held closed (S8)."""
        return documents_view.in_use(suite)

    @router.get("/documents/held")
    async def held_documents(admin: Signedin):
        supervisor = suite.supervisor
        found = [] if supervisor is None else supervisor.held()
        return {
            "held": [
                {"app": held.app, "id": held.doc_id, "since": held.since, "last_end": held.last_end} for held in found
            ]
        }

    @router.post("/documents/held/{app}/{doc_id}/reopen", status_code=204)
    async def reopen_document(app: str, doc_id: str, admin: Signedin):
        supervisor = suite.supervisor
        if supervisor is None or not supervisor.reopen(app, doc_id, admin):
            raise HTTPException(404, msg("{app}/{id} is not held closed", app=app, id=doc_id))


def _settings_routes(
    router: APIRouter,
    suite: Suite,
    set_access_secret: Callable[[str | None], None],
    context: AdminContext,
    require_admin: Callable,
) -> None:
    """The settings themselves: the document cap, the access secret, the AI model, the LaTeX installation."""
    Signedin = Annotated[str, Depends(require_admin)]

    def _dict() -> dict:
        return settings_view(context)

    def _save() -> None:
        save_settings(context.state_dir, context.settings)

    @router.get("/settings")
    async def get_settings(admin: Signedin):
        return _dict()

    @router.get("/settings/access-secret")
    async def reveal_access_secret(admin: Signedin):
        """The access secret in the clear, for the settings page's "Reveal" button."""
        return {"access_secret": context.settings.access_secret}

    def _change_secret(value: str | None, admin: str) -> dict:
        try:
            set_access_secret(value)
        except ValueError as exc:
            raise HTTPException(400, message_of(exc)) from exc
        context.settings.access_secret = value
        context.settings.note_changed("access_secret", admin)
        _save()
        return _dict()

    @router.put("/settings/access-secret")
    async def put_access_secret(admin: Signedin, body: JsonBody):
        value = body.get("access_secret")
        if not (value is None or isinstance(value, str)):
            raise HTTPException(400, msg("access_secret must be a string or null"))
        return _change_secret(value, admin)

    @router.post("/settings/access-secret/rotate")
    async def rotate_access_secret(admin: Signedin):
        """Replace the access secret with a freshly made one and reveal it once; rotating it never signs anyone
        out (it is not how administrators sign in — see ``admin.py``)."""
        value = secrets.token_urlsafe(24)
        return {"access_secret": value, **_change_secret(value, admin)}

    @router.put("/settings/ai")
    async def set_ai(admin: Signedin, body: JsonBody):
        try:
            settings = _ai_settings_asked(context, body, admin)
            await context.ai_runtime.apply(suite, settings)
        except AiRefused as exc:
            raise Refused(400, str(exc), reason=exc.reason.value) from exc
        except ValueError as exc:
            raise HTTPException(400, message_of(exc)) from exc
        context.settings.ai = settings
        context.settings.note_changed("ai", admin)
        _save()
        return _dict()

    @router.put("/settings/typeset")
    async def set_typeset(admin: Signedin, body: JsonBody):
        context.settings.typeset = await _typeset_settings_asked(body)
        context.settings.note_changed("typeset", admin)
        _save()
        return _dict()


async def _typeset_settings_asked(body: dict) -> TypesetSettings:
    """The typesetting programs a ``PUT`` asks for, each seen to name itself (SEC-16, D2002); HTTP 400 otherwise."""
    asked = TypesetSettings(xelatex=body.get("xelatex"), pdftocairo=body.get("pdftocairo"))
    try:
        await check_identity("xelatex", asked.xelatex)
        await check_identity("pdftocairo", asked.pdftocairo)
    except ValueError as refused:
        raise HTTPException(400, message_of(refused)) from refused
    return asked


def _ai_settings_asked(context: AdminContext, body: dict, admin: str) -> AiSettings:
    """The AI settings a ``PUT`` asks for, on top of those there are. ``ValueError`` for what cannot be."""
    before = context.settings.ai
    model_dir = body.get("model_dir", before.model_dir) if "provider" in body else body.get("model_dir")
    provider = body.get("provider") or (LOCAL if model_dir else STAND_IN)
    if provider not in PROVIDERS:
        raise ValueError(msg("the provider must be one of: {providers}", providers=", ".join(PROVIDERS)))
    if provider == LOCAL and not model_dir:
        raise ValueError(msg("the local model needs a model folder"))
    asked = body.get("claude", {})
    key = None if asked.get("remove_key") else asked.get("key", before.claude.key)
    claude = ClaudeSettings(
        asked.get("model") or before.claude.model,
        key,
        before.claude.confirmed,
        max_tokens=asked.get("max_tokens", before.claude.max_tokens),
    )
    if not isinstance(claude.max_tokens, int) or isinstance(claude.max_tokens, bool) or claude.max_tokens < 1:
        raise ValueError(msg("the answer length must be at least 1"))
    if provider == CLAUDE:
        if context.ai_runtime.key_in_use(AiSettings(claude=claude)) is None:
            raise ValueError(msg("Claude needs a provider key."))
        if before.provider != CLAUDE:
            if not asked.get("confirm"):
                raise ValueError(msg("Confirm first: {sentence}", sentence=APPROVAL_SENTENCE))
            claude.confirmed = Changed(admin, utc_now())
    return AiSettings(
        provider=provider,
        model_dir=model_dir,
        device=body.get("device", before.device),
        max_tokens=body.get("max_tokens", before.max_tokens),
        timeout=body.get("timeout", before.timeout),
        claude=claude,
    )


def _security_routes(router: APIRouter, context: AdminContext, require_admin: Callable) -> None:
    """Server settings ▸ Security (D1267): how slow password hashing is for the documents made from now on."""
    Signedin = Annotated[str, Depends(require_admin)]

    @router.put("/settings/security")
    async def set_security(admin: Signedin, body: JsonBody):
        try:
            target = check_target(body.get("kdf_target_seconds"))
        except ValueError as exc:
            raise HTTPException(400, message_of(exc)) from exc
        context.settings.security.kdf_target_seconds = target
        context.settings.note_changed("security", admin)
        save_settings(context.state_dir, context.settings)
        if context.kdf is not None:
            context.kdf.retarget(target)
        return settings_view(context)


async def _asking_for(suite: Suite, families: set[str]) -> int:
    """How many documents open now, in every app, ask for one of ``families`` (D1805)."""
    return sum([await module.open_documents_asking_for(families) for module in suite])


def _writing_routes(router: APIRouter, suite: Suite, context: AdminContext, require_admin: Callable) -> None:
    """Server settings ▸ Writing tools (E17.2, D1856): which language detector the glasses read words with. The change
    applies to the next text read, with no restart (``LanguageService`` asks the settings at every call)."""
    Signedin = Annotated[str, Depends(require_admin)]

    @router.put("/settings/writing")
    async def set_writing(admin: Signedin, body: JsonBody):
        name = body.get("detector")
        have = context.languages.detectors if context.languages is not None else {}
        if not isinstance(name, str) or name not in have:
            raise HTTPException(400, msg("this server has no language detector named “{name}”", name=str(name)))
        context.settings.writing.detector = name
        context.settings.note_changed("writing", admin)
        save_settings(context.state_dir, context.settings)
        suite.share_settings()  # texts open in processes of their own read with it from their next reading too
        return settings_view(context)


def _fonts_page_server(suite: Suite, context: AdminContext) -> FontsPageServer:
    """The server as Server settings ▸ Fonts needs it: its settings, the documents open now in every app, and its Gets
    of fonts from font sources (one getter for every app, ``Suite.font_getter``)."""

    def removing(families: set[str]) -> contextlib.AbstractAsyncContextManager[None]:
        getter = suite.font_getter
        return getter.removing(families) if getter is not None else contextlib.nullcontext()

    return FontsPageServer(
        settings=lambda: context.settings,
        save_settings=lambda: save_settings(context.state_dir, context.settings),
        open_documents_asking_for=lambda families: _asking_for(suite, families),
        removing=removing,
    )


def admin_router(
    suite: Suite,
    set_access_secret: Callable[[str | None], None],
    context: AdminContext,
    *,
    throttle: LoginThrottle | None = None,
    address_of: Callable[[Request], str] = lambda request: request.client.host if request.client else "",
) -> APIRouter:
    """The ``/api/admin`` routes, closed over ``suite`` (the server's apps), ``context`` (one per server) and
    ``set_access_secret`` (``Gateway.set_secret``, passed in rather than imported: see the module docstring).

    With a ``throttle`` (the gateway's, so that an address has one count for both doors) failed sign-ins wait longer
    each time (D1266); ``address_of`` says who a request is, behind a proxy too (D1275)."""
    router = APIRouter(prefix="/api/admin")

    def require_admin(request: Request) -> str:
        admin = context.sessions.resolve(_bearer_token(request))
        if admin is None:
            raise HTTPException(401, msg("sign in as an administrator first"), headers={"WWW-Authenticate": "Bearer"})
        return admin

    _identity_routes(router, context, require_admin, throttle, address_of)
    _admin_routes(router, context, require_admin)
    _settings_routes(router, suite, set_access_secret, context, require_admin)
    _document_limit_routes(router, suite, context, require_admin)
    _job_routes(router, suite, context, require_admin)
    _held_routes(router, suite, require_admin)
    _ai_server_routes(router, context, require_admin)
    _name_route(router, context, require_admin)
    _security_routes(router, context, require_admin)
    _writing_routes(router, suite, context, require_admin)
    if context.fonts is not None:
        font_admin_routes(router, context.fonts, require_admin, _fonts_page_server(suite, context))
    if context.templates is not None:
        template_admin_routes(router, context.templates, require_admin)
    return router
