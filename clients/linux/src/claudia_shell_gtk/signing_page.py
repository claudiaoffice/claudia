"""The signing page in a hidden web view of the shell's own (E2.14 #914, D2206).

openpgp.js runs here, in the shell, not in the document's page, which the server serves (D2201): the view has its own
web process (a web context of its own), a network session that keeps nothing, and a URI scheme only the shell serves
(``signing_requests.PageFiles``). It never navigates anywhere but its page, and answers are taken only from that page.
The scheme is registered as secure, so the page has WebCrypto, which openpgp.js uses.

The view is never shown. Requests sent before the page has loaded wait for it; if it cannot load, or its process ends,
every waiting request is answered as unavailable.

Not yet run on a machine with WebKit's GObject bindings (gir1.2-webkit-6.0); tests/test_signing_page.py runs it where
they are.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from ._gi import Gio, GLib
from .signing_requests import PAGE_URI, SCHEME, PageFiles, Reply, Requests

import gi  # isort: skip

gi.require_version("WebKit", "6.0")
from gi.repository import WebKit  # noqa: E402

__all__ = ["SigningPage"]

log = logging.getLogger(__name__)

HANDLER = "signing"


class SigningPage:
    """The signing page, loaded from ``folder`` (``signing_requests.find_page_folder``)."""

    def __init__(self, folder: Path) -> None:
        self._files = PageFiles(folder)
        self._requests = Requests()
        self._ready = False
        self._queued: list[str] = []

        context = WebKit.WebContext()
        context.register_uri_scheme(SCHEME, self._serve)
        context.get_security_manager().register_uri_scheme_as_secure(SCHEME)

        manager = WebKit.UserContentManager()
        manager.register_script_message_handler(HANDLER, None)
        manager.connect(f"script-message-received::{HANDLER}", self._message_received)

        settings = WebKit.Settings()
        settings.set_javascript_can_open_windows_automatically(False)
        settings.set_allow_file_access_from_file_urls(False)
        settings.set_allow_universal_access_from_file_urls(False)
        settings.set_enable_webrtc(False)
        settings.set_enable_media_stream(False)

        self._view = WebKit.WebView(
            web_context=context,
            network_session=WebKit.NetworkSession.new_ephemeral(),
            user_content_manager=manager,
            settings=settings,
        )
        self._view.connect("decide-policy", self._decide_policy)
        self._view.connect("load-changed", self._load_changed)
        self._view.connect("load-failed", self._load_failed)
        self._view.connect("web-process-terminated", self._process_terminated)
        self._view.load_uri(PAGE_URI)

    def ask(self, request: Mapping[str, Any], on_reply: Callable[[Reply], None]) -> None:
        """Send ``request`` (``{"op": "import", "file": <base64>, "passphrase": ...}`` or ``{"op": "create", "name",
        "email", "passphrase"}``) to the page; ``on_reply`` gets its answer, on the main loop."""
        script = self._requests.ask(request, on_reply)
        if self._ready:
            self._run(script)
        else:
            self._queued.append(script)

    # ------------------------------------------------------------------------------------------------ signals

    def _serve(self, request: WebKit.URISchemeRequest) -> None:
        found = self._files.resolve(request.get_uri())
        if found is None:
            request.finish_error(GLib.Error.new_literal(Gio.io_error_quark(), "not served", Gio.IOErrorEnum.NOT_FOUND))
            return
        data, content_type = found
        stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(data))
        request.finish(stream, len(data), content_type)

    def _message_received(self, _manager: WebKit.UserContentManager, value: object) -> None:
        if self._view.get_uri() != PAGE_URI:
            log.warning("ignored a message from %s", self._view.get_uri())
            return
        self._requests.answer(value.to_string())  # type: ignore[attr-defined]

    def _decide_policy(
        self, _view: WebKit.WebView, decision: WebKit.PolicyDecision, kind: WebKit.PolicyDecisionType
    ) -> bool:
        if kind not in (WebKit.PolicyDecisionType.NAVIGATION_ACTION, WebKit.PolicyDecisionType.NEW_WINDOW_ACTION):
            return False
        uri = decision.get_navigation_action().get_request().get_uri()
        if kind is WebKit.PolicyDecisionType.NAVIGATION_ACTION and uri == PAGE_URI:
            return False  # the one navigation it makes: WebKit's default, which loads it
        decision.ignore()
        return True

    def _load_changed(self, _view: WebKit.WebView, event: WebKit.LoadEvent) -> None:
        if event is not WebKit.LoadEvent.FINISHED:
            return
        self._ready = True
        queued, self._queued = self._queued, []
        for script in queued:
            self._run(script)

    def _load_failed(self, _view: WebKit.WebView, _event: WebKit.LoadEvent, uri: str, problem: GLib.Error) -> bool:
        log.warning("the signing page could not be loaded from %s: %s", uri, problem.message)
        self._stop("the signing page could not be loaded")
        return True

    def _process_terminated(self, _view: WebKit.WebView, _reason: WebKit.WebProcessTerminationReason) -> None:
        self._stop("the signing page stopped")

    def _stop(self, message: str) -> None:
        self._ready = False
        self._queued = []
        self._requests.give_up(message)

    def _run(self, script: str) -> None:
        self._view.evaluate_javascript(script, -1, None, None, None, None)
