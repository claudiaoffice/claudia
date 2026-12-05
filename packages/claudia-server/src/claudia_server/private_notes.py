"""What a store that keeps people's private notes offers the server (E16.8, D1921).

Only the sealed store (``sealed.py``) keeps document files, and so private notes; the memory and plain stores of
tests and demos do not, and the scrapbook is ``unavailable`` there.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol, runtime_checkable

from claudia_core import Scrapbook
from claudia_document_file.slots import PrivateNotesKey


@runtime_checkable
class PrivateNotesStore(Protocol):
    """A store whose documents keep each person's private notes."""

    def take_private(self, doc_id: str, name: str) -> PrivateNotesKey | None:
        """The key to ``name``'s private notes that her login just unlocked, once; ``None`` if there is none."""
        ...

    def scrapbook(self, doc_id: str, private: PrivateNotesKey) -> Scrapbook:
        """The scrapbook kept in these private notes."""
        ...

    def change_scrapbook(
        self, doc_id: str, private: PrivateNotesKey, change: Callable[[Scrapbook], Scrapbook]
    ) -> Scrapbook:
        """Apply ``change`` to the scrapbook in these private notes and keep what it returns."""
        ...
