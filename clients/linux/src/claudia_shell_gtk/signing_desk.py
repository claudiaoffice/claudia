"""What the shell does with the page's ``signing_*`` requests (E2.14 #914, D2209), without GTK.

The page asks; the shell does the rest with parts of its own and tells the page how things stand:

* ``signing_status``: the kept key, described without its passphrase, and whether signing is on;
* ``signing_import``: the shell's Open dialog, then its passphrase window, then the signing page checks the key, then
  the secret storage keeps it and signing is on;
* ``signing_create``: the passphrase window (asked twice there), then the signing page makes the key, then as above;
* ``signing_turn``: on or off; off keeps the key, on needs one.

The page is told what the dialog shows and the public key a document gets (D2207), never the passphrase, the key file
or the private key (D2209). Import and create open windows of the shell, so one of them at a time: while one is under
way, another is refused as busy. Status and on/off open nothing and are always answered.
"""

from __future__ import annotations

import base64
import logging
from collections.abc import Callable
from typing import Any, Protocol

from . import contract
from .signing_store import KeyStoreProblem

__all__ = ["SigningDesk"]

log = logging.getLogger(__name__)

_MAX_PUBLIC_KEY_TEXT = 48 * 1024  # base64; the contract's limit, so the answer fits one message


class _Store(Protocol):
    def load(self) -> str | None: ...
    def save(self, locked: str) -> None: ...


class _Page(Protocol):
    def ask(self, request: dict[str, Any], on_reply: Callable[[dict[str, Any]], None]) -> None: ...


ChooseFile = Callable[[Callable[[bytes | None], None]], None]
"""Show the Open dialog for a key file; call back with its bytes, or ``None`` if the person closed it."""
AskPassphrase = Callable[[str, Callable[[str | None], None]], None]
"""Ask for a passphrase in the shell's own window: ``"unlock"`` (an imported key's) or ``"new"`` (asked twice); call
back with it, or ``None`` if the person closed the window."""


class SigningDesk:
    """The signing requests of one window's page."""

    def __init__(
        self,
        *,
        store: _Store,
        page: _Page,
        choose_file: ChooseFile,
        ask_passphrase: AskPassphrase,
        load_on: Callable[[], bool],
        save_on: Callable[[bool], None],
        send: Callable[[contract.Message], object],
    ) -> None:
        self._store = store
        self._page = page
        self._choose_file = choose_file
        self._ask_passphrase = ask_passphrase
        self._load_on = load_on
        self._save_on = save_on
        self._send = send
        self._dialog: str | None = None
        """The request whose windows of the shell are open (import, create): only one at a time."""

    def handle(self, message: contract.Message) -> None:
        """Do what a checked ``signing_*`` message asks; the answer is one ``signing_state``."""
        request = message["request"]
        kind = message["type"]
        if kind in ("signing_import", "signing_create"):
            if self._dialog is not None:
                # Answered at once, and the request under way goes on.
                why = "Another signing dialog is open."
                self._send(contract.signing_state(request, "refused", on=False, problem="busy", message=why))
                return
            self._dialog = request
        if kind == "signing_import":
            self._import(request)
        elif kind == "signing_create":
            self._create(request, message["name"], message["email"])
        elif kind == "signing_turn":
            self._turn(request, message["on"])
        else:
            self._answer(request, "done")

    # ------------------------------------------------------------------------------------------------ the flows

    def _import(self, request: str) -> None:
        def chosen(file: bytes | None) -> None:
            if file is None:
                self._answer(request, "cancelled")
                return
            encoded = base64.b64encode(file).decode("ascii")
            self._with_passphrase(
                request, "unlock", lambda passphrase: {"op": "import", "file": encoded, "passphrase": passphrase}
            )

        self._choose_file(chosen)

    def _create(self, request: str, name: str, email: str) -> None:
        self._with_passphrase(
            request, "new", lambda passphrase: {"op": "create", "name": name, "email": email, "passphrase": passphrase}
        )

    def _with_passphrase(self, request: str, kind: str, build: Callable[[str], dict[str, Any]]) -> None:
        def given(passphrase: str | None) -> None:
            if passphrase is None:
                self._answer(request, "cancelled")
                return
            self._page.ask(build(passphrase), lambda reply: self._keep(request, reply))

        self._ask_passphrase(kind, given)

    def _keep(self, request: str, reply: dict[str, Any]) -> None:
        if not reply.get("ok"):
            self._refused(request, reply)
            return
        key = reply["key"]
        if len(key.get("publicKey", "")) > _MAX_PUBLIC_KEY_TEXT:
            message = "This key is too large to give to documents: it carries too many signatures."
            self._answer(request, "refused", problem="too_large", message=message)
            return
        try:
            self._store.save(key["locked"])
        except KeyStoreProblem as problem:
            self._answer(request, "failed", message=str(problem))
            return
        self._save_on(True)
        self._answer(request, "done", key=key)

    def _turn(self, request: str, on: bool) -> None:
        if on and not self._has_key(request):
            return
        self._save_on(on)
        self._answer(request, "done")

    def _has_key(self, request: str) -> bool:
        try:
            kept = self._store.load()
        except KeyStoreProblem as problem:
            self._send(contract.signing_state(request, "failed", on=False, message=str(problem)))
            return False
        if kept is None:
            self._answer(request, "refused", problem="no_key", message="There is no signing key on this device yet.")
            return False
        return True

    def _refused(self, request: str, reply: dict[str, Any]) -> None:
        problem, message = reply.get("problem"), str(reply.get("message", ""))
        if problem in ("unavailable", "bad_request"):
            self._answer(request, "failed", message=message)
        else:
            self._answer(request, "refused", problem=problem, message=message)

    # ------------------------------------------------------------------------------------------------ the answer

    def _answer(
        self,
        request: str,
        outcome: str,
        *,
        key: dict[str, Any] | None = None,
        problem: str | None = None,
        message: str | None = None,
    ) -> None:
        """End the request under way with ``signing_state`` and how things stand now. ``key`` is a key just kept;
        without it the kept key is described by the signing page, which answers later."""
        if request == self._dialog:
            self._dialog = None
        if key is not None:
            self._send(
                contract.signing_state(request, outcome, on=True, key=_shown(key), problem=problem, message=message)
            )
            return
        try:
            kept = self._store.load()
        except KeyStoreProblem as trouble:
            self._send(contract.signing_state(request, "failed", on=False, message=message or str(trouble)))
            return
        if kept is None:
            self._send(contract.signing_state(request, outcome, on=False, problem=problem, message=message))
            return

        def described(reply: dict[str, Any]) -> None:
            on = self._load_on()
            shown = _shown(reply["key"]) if reply.get("ok") else None
            self._send(contract.signing_state(request, outcome, on=on, key=shown, problem=problem, message=message))

        self._page.ask({"op": "describe", "locked": kept}, described)


def _shown(key: dict[str, Any]) -> dict[str, Any]:
    """What the page may know of a key (D2209): not ``locked``."""
    return {
        "fingerprint": key["fingerprint"],
        "short": key["short"],
        "created": key["created"],
        "user_ids": list(key["userIds"]),
        "public_key": key["publicKey"],
    }
