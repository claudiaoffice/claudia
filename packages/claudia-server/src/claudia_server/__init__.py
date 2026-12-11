"""claudia-server: the process that holds documents and lets people work on them together (E3.1).

``create_app(hub, directory)`` is the FastAPI application: one WebSocket per person and document (see
``claudia_server.app`` for the handshake and ``claudia_server.protocol`` for the methods and events), ``/api/health``
and ``/api/protocol``. ``python3 -m claudia_server`` starts one.

Every name below is loaded when it is first used (``__getattr__``), not when the package is: a document process
(E3.15, D1880) imports ``claudia_server.hub`` and its app's methods, and must not load the web server and the readers
and writers of every app on the way (#705)."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

from ._version import __version__

if TYPE_CHECKING:
    from .admin import AdminAccount, AdminDirectory, needs_administrator
    from .admin_api import AdminContext, AiRuntime, admin_router
    from .admin_sessions import AdminSession, AdminSessions
    from .ai import Ai, AiTurn, AsyncEngine, Call, Engine, Say, Task
    from .app import Gateway, create_app
    from .apps.composes.methods import composes_methods
    from .apps.composes.standin import TextEngine
    from .apps.computes.methods import computes_methods, computes_methods_with
    from .apps.computes.standin import ScriptedEngine
    from .apps.creates.methods import creates_methods, creates_methods_with
    from .apps.registry import methods_for, model_ai_for, stand_in_ai_for
    from .auth import AI_USER, Account, AuthRefused, Credentials, ScryptDirectory, UserDirectory, WarmableDirectory
    from .certs import Certificate, CertificateError, ensure_certificate
    from .document_executor import DocumentExecutor, LocalTokens, Stale, Tokens
    from .filestore import FileDirectory, FileProvider
    from .folder_lock import FolderLock, FolderLocked
    from .heavy_dispatch import HeavyDispatcher, Viewing
    from .help import HelpContentError, HelpLibrary, Topic, default_library, parse_topic
    from .hub import Connection, DocumentProvider, HostedDocument, Hub, HubError, MemoryProvider, Room, StoredInfo
    from .idle import IdleWatch
    from .kdf_policy import KdfPolicy
    from .login_throttle import LoginThrottle
    from .model_engine import ModelEngine
    from .protocol import (
        ERROR_CODES,
        EVENTS,
        PROTOCOL_VERSION,
        Effect,
        Limits,
        Method,
        MethodTable,
        RequestError,
        core_methods,
        parse_request,
    )
    from .restore import Resolution, RestoreCoordinator, RestoreError, RestoreProposal
    from .sealed import SealedDocuments
    from .server_settings import (
        AiSettings,
        Changed,
        SecuritySettings,
        ServerSettings,
        TypesetSettings,
        load_admins,
        load_settings,
        save_admins,
        save_settings,
    )
    from .suite import APP_MODELS, Module, Suite
    from .workers import DEFAULT_MAX_WAITING, DEFAULT_WORKERS, JobFailed, PoolBusy, WorkerPool

#: Where each name of the package lives: the module it is loaded from when it is first asked for.
_WHERE: dict[str, str] = {
    "AdminAccount": "admin",
    "AdminDirectory": "admin",
    "needs_administrator": "admin",
    "AdminContext": "admin_api",
    "AiRuntime": "admin_api",
    "admin_router": "admin_api",
    "AdminSession": "admin_sessions",
    "AdminSessions": "admin_sessions",
    "Ai": "ai",
    "AiTurn": "ai",
    "AsyncEngine": "ai",
    "Call": "ai",
    "Engine": "ai",
    "Say": "ai",
    "Task": "ai",
    "Gateway": "app",
    "create_app": "app",
    "methods_for": "apps.registry",
    "model_ai_for": "apps.registry",
    "stand_in_ai_for": "apps.registry",
    "AI_USER": "auth",
    "Account": "auth",
    "AuthRefused": "auth",
    "Credentials": "auth",
    "ScryptDirectory": "auth",
    "UserDirectory": "auth",
    "WarmableDirectory": "auth",
    "Certificate": "certs",
    "CertificateError": "certs",
    "ensure_certificate": "certs",
    "composes_methods": "apps.composes.methods",
    "computes_methods": "apps.computes.methods",
    "computes_methods_with": "apps.computes.methods",
    "creates_methods": "apps.creates.methods",
    "creates_methods_with": "apps.creates.methods",
    "FileDirectory": "filestore",
    "FileProvider": "filestore",
    "FolderLock": "folder_lock",
    "FolderLocked": "folder_lock",
    "DocumentExecutor": "document_executor",
    "LocalTokens": "document_executor",
    "Stale": "document_executor",
    "Tokens": "document_executor",
    "HeavyDispatcher": "heavy_dispatch",
    "Viewing": "heavy_dispatch",
    "HelpContentError": "help",
    "HelpLibrary": "help",
    "Topic": "help",
    "default_library": "help",
    "parse_topic": "help",
    "Connection": "hub",
    "DocumentProvider": "hub",
    "HostedDocument": "hub",
    "Hub": "hub",
    "HubError": "hub",
    "MemoryProvider": "hub",
    "Room": "hub",
    "StoredInfo": "hub",
    "IdleWatch": "idle",
    "KdfPolicy": "kdf_policy",
    "LoginThrottle": "login_throttle",
    "ModelEngine": "model_engine",
    "ERROR_CODES": "protocol",
    "EVENTS": "protocol",
    "PROTOCOL_VERSION": "protocol",
    "Limits": "protocol",
    "Effect": "protocol",
    "Method": "protocol",
    "MethodTable": "protocol",
    "RequestError": "protocol",
    "core_methods": "protocol",
    "parse_request": "protocol",
    "Resolution": "restore",
    "RestoreCoordinator": "restore",
    "RestoreError": "restore",
    "RestoreProposal": "restore",
    "SealedDocuments": "sealed",
    "AiSettings": "server_settings",
    "Changed": "server_settings",
    "SecuritySettings": "server_settings",
    "ServerSettings": "server_settings",
    "TypesetSettings": "server_settings",
    "load_admins": "server_settings",
    "load_settings": "server_settings",
    "save_admins": "server_settings",
    "save_settings": "server_settings",
    "ScriptedEngine": "apps.computes.standin",
    "TextEngine": "apps.composes.standin",
    "APP_MODELS": "suite",
    "Module": "suite",
    "Suite": "suite",
    "DEFAULT_MAX_WAITING": "workers",
    "DEFAULT_WORKERS": "workers",
    "JobFailed": "workers",
    "PoolBusy": "workers",
    "WorkerPool": "workers",
}

__all__ = [
    "AI_USER",
    "APP_MODELS",
    "DEFAULT_MAX_WAITING",
    "DEFAULT_WORKERS",
    "ERROR_CODES",
    "EVENTS",
    "PROTOCOL_VERSION",
    "Account",
    "AdminAccount",
    "AdminContext",
    "AdminDirectory",
    "AdminSession",
    "AdminSessions",
    "AiRuntime",
    "AiSettings",
    "Ai",
    "AsyncEngine",
    "AuthRefused",
    "Call",
    "Certificate",
    "CertificateError",
    "Changed",
    "Connection",
    "Credentials",
    "DocumentExecutor",
    "DocumentProvider",
    "Engine",
    "FileDirectory",
    "FileProvider",
    "FolderLock",
    "FolderLocked",
    "Gateway",
    "HeavyDispatcher",
    "HelpContentError",
    "HelpLibrary",
    "HostedDocument",
    "Hub",
    "HubError",
    "IdleWatch",
    "JobFailed",
    "KdfPolicy",
    "LocalTokens",
    "LoginThrottle",
    "Limits",
    "MemoryProvider",
    "Effect",
    "Method",
    "MethodTable",
    "ModelEngine",
    "Module",
    "PoolBusy",
    "RestoreProposal",
    "RequestError",
    "Resolution",
    "RestoreCoordinator",
    "RestoreError",
    "Room",
    "Say",
    "ScriptedEngine",
    "SealedDocuments",
    "SecuritySettings",
    "ServerSettings",
    "Stale",
    "AiTurn",
    "ScryptDirectory",
    "StoredInfo",
    "Suite",
    "Task",
    "TextEngine",
    "Tokens",
    "Topic",
    "TypesetSettings",
    "UserDirectory",
    "Viewing",
    "WarmableDirectory",
    "WorkerPool",
    "__version__",
    "admin_router",
    "composes_methods",
    "computes_methods",
    "computes_methods_with",
    "core_methods",
    "create_app",
    "creates_methods",
    "creates_methods_with",
    "default_library",
    "ensure_certificate",
    "load_admins",
    "load_settings",
    "methods_for",
    "model_ai_for",
    "needs_administrator",
    "parse_request",
    "parse_topic",
    "save_admins",
    "save_settings",
    "stand_in_ai_for",
]


def __getattr__(name: str) -> Any:  # noqa: ANN401 - whatever the name is
    """Load ``name`` from its module the first time it is asked for, and keep it here (PEP 562)."""
    where = _WHERE.get(name)
    if where is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(f".{where}", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """What the package offers, as if everything were loaded."""
    return sorted({*globals(), *_WHERE})
