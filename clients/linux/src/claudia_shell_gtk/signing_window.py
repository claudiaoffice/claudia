"""A window's signing desk, put together from the shell's real parts (E2.14 #914, D2209).

``signing_desk_for`` gives a window a ``signing_desk.SigningDesk`` only where signing can work: the signing page is
built (``signing_requests.find_page_folder_here``) and the secret storage is there (``signing_store``). Otherwise the
window does not offer ``signing``, and the page says signing needs the desktop app set up for it.

The signing page is one hidden web view for the whole process, made at the first signing request, not with every
window: most people never sign, and a web view is a process of its own.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import contract
from ._gi import Gtk
from .i18n import translate as _
from .passphrase_dialog import ask_passphrase
from .settings import load_signing_on, save_signing_on
from .signing_desk import SigningDesk
from .signing_requests import find_page_folder_here
from .signing_store import KeyStoreProblem, SecretServiceKeyStore

__all__ = ["MAX_KEY_FILE_BYTES", "read_key_file", "signing_desk_for"]

log = logging.getLogger(__name__)

MAX_KEY_FILE_BYTES = 1024 * 1024
"""A key file is a few kilobytes; a larger file is not one, and is not read."""
_KEY_EXTENSIONS = ["asc", "gpg", "pgp", "key"]


def read_key_file(path: Path) -> bytes | None:
    """The bytes of the key file at ``path``, or ``None`` if it cannot be read or is too large to be a key."""
    try:
        if path.stat().st_size > MAX_KEY_FILE_BYTES:
            log.info("not a key file: larger than %d bytes", MAX_KEY_FILE_BYTES)
            return None
        return path.read_bytes()
    except OSError as problem:
        log.info("could not read the key file: %s", problem.strerror)
        return None


class _SharedPage:
    """The process's one signing page, made when it is first asked something."""

    _page: Any = None

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def ask(self, request: dict[str, Any], on_reply: Callable[[dict[str, Any]], None]) -> None:
        if _SharedPage._page is None:
            from .signing_page import SigningPage

            _SharedPage._page = SigningPage(self._folder)
        _SharedPage._page.ask(request, on_reply)


def signing_desk_for(
    window: Gtk.Window, *, dialogs: Any, send: Callable[[contract.Message], object]
) -> SigningDesk | None:
    """The signing desk of ``window``, whose Open dialog ``dialogs`` shows (``window.GtkDialogs``), or ``None`` where
    signing cannot work here."""
    folder = find_page_folder_here()
    if folder is None:
        log.info("signing is not offered: the signing page is not built")
        return None
    try:
        store = SecretServiceKeyStore()
    except KeyStoreProblem as problem:
        log.info("signing is not offered: %s", problem)
        return None

    def choose_file(on_chosen: Callable[[bytes | None], None]) -> None:
        def chosen(path: Path | None) -> None:
            on_chosen(read_key_file(path) if path is not None else None)

        def failed(message: str) -> None:
            log.info("the Open dialog failed: %s", message)
            on_chosen(None)

        dialogs.open(_("Import a Signing Key"), _KEY_EXTENSIONS, Path.home(), chosen, failed)

    return SigningDesk(
        store=store,
        page=_SharedPage(folder),
        choose_file=choose_file,
        ask_passphrase=ask_passphrase(window),
        load_on=load_signing_on,
        save_on=save_signing_on,
        send=send,
    )
