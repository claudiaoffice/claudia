"""The Linux shell's side of the signing page, without WebKit (E2.14 #914, D2206).

The signing page is openpgp.js in a page of the shell's own (``clients/neutralino/tools/build-signing-page.mjs``):
the shell loads it from a URI scheme only the shell serves, so the document's page, from another origin, cannot reach
it. This module holds what that needs apart from the web view itself (``signing_page.py``): which files the scheme
serves and where they are found, how a request becomes a call into the page, and how the page's answer finds the one
who asked. A request may carry the passphrase; nothing here logs a request or an answer.

No GTK.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

log = logging.getLogger(__name__)

SCHEME = "claudia-signing"
_HOST = "page"
PAGE_FILE = "signing-page.html"
SCRIPT_FILE = "signing-page.js"
PAGE_URI = f"{SCHEME}://{_HOST}/{PAGE_FILE}"
_SERVED = {PAGE_FILE: "text/html", SCRIPT_FILE: "text/javascript"}

Reply = dict[str, Any]


class PageFiles:
    """The two files of the signing page in ``folder``, as the shell's URI scheme serves them, and nothing else."""

    def __init__(self, folder: Path):
        self._folder = folder

    def resolve(self, uri: str) -> tuple[bytes, str] | None:
        """The bytes and type of what ``uri`` names, or ``None`` if the scheme does not serve it."""
        parts = urlsplit(uri)
        name = parts.path.removeprefix("/")
        if parts.scheme != SCHEME or parts.netloc != _HOST or name not in _SERVED:
            return None
        try:
            return (self._folder / name).read_bytes(), _SERVED[name]
        except OSError:
            return None


def find_page_folder(env: Mapping[str, str], shell_package: Path, *, checkout: Path | None) -> Path | None:
    """The folder of the built signing page, or ``None``: the one ``$CLAUDIA_SIGNING_PAGE_DIR`` names (then the only
    candidate, like ``$CLAUDIA_WEB_DIR``), the one the package puts next to the shell, or the build of a development
    checkout (``npm run build:signing-page``)."""
    explicit = env.get("CLAUDIA_SIGNING_PAGE_DIR")
    if explicit:
        return Path(explicit) if _is_page(Path(explicit)) else None
    candidates = [shell_package / "data" / "signing-page"]
    if checkout is not None:
        candidates.append(checkout / "clients" / "neutralino" / "dist" / "signing-page")
    return next((folder for folder in candidates if _is_page(folder)), None)


def find_page_folder_here() -> Path | None:
    """:func:`find_page_folder` for this process: its environment, this package, the checkout it runs from if any."""
    from .paths import default_repo

    return find_page_folder(os.environ, Path(__file__).resolve().parent, checkout=default_repo())


def _is_page(folder: Path) -> bool:
    return (folder / PAGE_FILE).is_file()


class Requests:
    """The requests sent to the signing page that wait for their answer, each with the function that takes it."""

    def __init__(self) -> None:
        self._waiting: dict[str, Callable[[Reply], None]] = {}

    def ask(self, request: Mapping[str, Any], on_reply: Callable[[Reply], None]) -> str:
        """Register ``request`` and return the script that hands it to the page. The request is JSON inside a
        JavaScript string literal (JSON twice), so nothing in it can end the call."""
        request_id = str(uuid.uuid4())
        self._waiting[request_id] = on_reply
        payload = json.dumps({**request, "id": request_id})
        return f"claudiaSigning({json.dumps(payload)})"

    def answer(self, text: str) -> bool:
        """Hand the page's answer to the one who asked. ``False`` (and nothing happens) for an answer that is not one,
        or that nobody waits for any more."""
        try:
            reply = json.loads(text)
        except ValueError:
            log.warning("the signing page answered something that is not JSON")
            return False
        if not isinstance(reply, dict) or not isinstance(reply.get("id"), str):
            log.warning("the signing page answered without an id")
            return False
        on_reply = self._waiting.pop(reply["id"], None)
        if on_reply is None:
            log.warning("the signing page answered a request nobody waits for")
            return False
        on_reply(reply)
        return True

    def give_up(self, message: str) -> None:
        """Answer every request still waiting as unavailable, with ``message``: the page could not be loaded or went
        away."""
        waiting, self._waiting = self._waiting, {}
        for request_id, on_reply in waiting.items():
            on_reply({"id": request_id, "ok": False, "problem": "unavailable", "message": message})
