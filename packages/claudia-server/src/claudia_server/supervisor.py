"""The supervisor of a server's document processes (E3.15 S4, D1886): which documents died, and which it holds closed.

A document process that ends without being asked to (it crashed, the watchdog killed it, it ran out of memory) is a
death. Its windows are closed with ``protocol.RESTARTED_CLOSE``, which the apps do not take as final: they connect
again, and their hello starts a new process, which comes back from the journal. Nothing starts by itself (Q1 of #708):
a document nobody comes back to stays closed until somebody does.

After ``DEATHS`` deaths within ``WITHIN`` seconds the document is held closed: a crash that every replay of
its journal repeats would otherwise go round for ever. A hello is then refused with ``protocol.HELD_CLOSE``, which is
final, until an administrator opens the document again. Being held closed is kept on disk, in the server's state
folder (``supervisor/held.json``), so that restarting the server does not open it again behind the administrator's
back (Q3 of #708). The deaths that lead to it are counted in memory only.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

from claudia_core.clock import utc_now

from .state import private_dir, write_private

log = logging.getLogger("claudia_server")

#: How many deaths ...
DEATHS = 3
#: ... within how many seconds hold a document closed (D1886).
WITHIN = 300.0
#: Where being held closed is kept, under the server's state folder.
HELD_FILE = Path("supervisor") / "held.json"


@dataclass(frozen=True)
class Held:
    """A document held closed: since when (UTC, ISO 8601), and how its last process ended."""

    app: str
    doc_id: str
    since: str
    last_end: str


class Supervisor:
    """Counts the deaths of each document's processes and holds a document closed after too many (see the module
    docstring). ``state_dir`` is where being held closed is kept; ``None`` keeps it in memory (a test)."""

    def __init__(
        self,
        state_dir: Path | None,
        *,
        deaths: int = DEATHS,
        within: float = WITHIN,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._path = None if state_dir is None else state_dir / HELD_FILE
        self._deaths_held = deaths
        self._within = within
        self._clock = clock
        self._deaths: dict[tuple[str, str], list[float]] = {}
        self._held: dict[tuple[str, str], Held] = self._load()

    def died(self, app: str, doc_id: str, how: str) -> bool:
        """The process of ``app``/``doc_id`` ended unasked (``how``: its exit, for the log): whether the document is
        now held closed."""
        now = self._clock()
        key = (app, doc_id)
        recent = [at for at in self._deaths.get(key, []) if now - at < self._within]
        recent.append(now)
        self._deaths[key] = recent
        if len(recent) < self._deaths_held or key in self._held:
            log.warning("the process of %s/%s died (%s); it starts again when somebody comes back", app, doc_id, how)
            return key in self._held
        self._held[key] = Held(app, doc_id, utc_now(), how)
        self._save()
        log.error(
            "the process of %s/%s died %d times in %d seconds (last: %s); the document is held closed until an "
            "administrator opens it again",
            app,
            doc_id,
            len(recent),
            int(self._within),
            how,
        )
        return True

    def deaths(self, app: str, doc_id: str) -> int:
        """How many times the process of ``app``/``doc_id`` died in the last ``WITHIN`` seconds."""
        now = self._clock()
        return sum(1 for at in self._deaths.get((app, doc_id), []) if now - at < self._within)

    def is_held(self, app: str, doc_id: str) -> bool:
        """Whether the document is held closed."""
        return (app, doc_id) in self._held

    def held(self) -> list[Held]:
        """The documents held closed, the longest held first."""
        return sorted(self._held.values(), key=lambda held: (held.since, held.app, held.doc_id))

    def reopen(self, app: str, doc_id: str, by: str) -> bool:
        """An administrator (``by``) opens the document again: its deaths are forgotten. Whether it was held."""
        key = (app, doc_id)
        self._deaths.pop(key, None)
        if self._held.pop(key, None) is None:
            return False
        self._save()
        log.warning("%s opened %s/%s again, which was held closed", by, app, doc_id)
        return True

    # -- on disk ------------------------------------------------------------------------------------------------------
    def _load(self) -> dict[tuple[str, str], Held]:
        if self._path is None or not self._path.is_file():
            return {}
        try:
            entries = json.loads(self._path.read_text(encoding="utf-8"))["held"]
            return {(entry["app"], entry["doc_id"]): Held(**entry) for entry in entries}
        except (OSError, ValueError, KeyError, TypeError):
            log.exception("%s cannot be read; no document is held closed", self._path)
            return {}

    def _save(self) -> None:
        if self._path is None:
            return
        try:
            private_dir(self._path.parent)
            write_private(self._path, json.dumps({"held": [asdict(held) for held in self.held()]}).encode("utf-8"))
        except OSError:  # held for as long as this server runs, then
            log.exception("%s cannot be written", self._path)
