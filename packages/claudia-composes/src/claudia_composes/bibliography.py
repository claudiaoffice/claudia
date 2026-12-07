"""The bibliography of a text (E9.15, D2183): the BibTeX entries it holds, in the order they were added.

An entry belongs to the document, as the text it was given as (:class:`~claudia_composes.BibEntry`); nothing outside
the document is asked to read it, so it reads the same on every server and after every source is gone. A citation key
is there once, whatever the case of its letters: BibTeX itself does not tell ``Victor2019`` from ``victor2019``.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from .bibtex import BibEntry, read_entry


class Bibliography:
    """The entries of a text, in the order they were added; an entry is found by its citation key in any case."""

    def __init__(self, entries: Iterable[BibEntry] = ()):
        self._entries: list[BibEntry] = []
        for entry in entries:
            self.add(entry)

    def __iter__(self) -> Iterator[BibEntry]:
        return iter(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def _index(self, key: str) -> int | None:
        wanted = key.casefold()
        return next((at for at, entry in enumerate(self._entries) if entry.key.casefold() == wanted), None)

    def get(self, key: str) -> BibEntry | None:
        """The entry whose citation key is ``key`` in any case, if there is one."""
        at = self._index(key)
        return None if at is None else self._entries[at]

    def add(self, entry: BibEntry, at: int | None = None) -> None:
        """Add ``entry`` at the place ``at`` (at the end for ``None``). ``KeyError`` when its key is taken: the
        command that adds it says so to the person first."""
        if self._index(entry.key) is not None:
            raise KeyError(entry.key)
        self._entries.insert(len(self._entries) if at is None else at, entry)

    def remove(self, key: str) -> tuple[BibEntry, int]:
        """Take the entry ``key`` away; it and the place it had. ``KeyError`` when there is none."""
        at = self._index(key)
        if at is None:
            raise KeyError(key)
        return self._entries.pop(at), at

    def to_summaries(self) -> list[dict]:
        """What the clients are told of every entry (:meth:`BibEntry.to_summary`)."""
        return [entry.to_summary() for entry in self._entries]

    def state(self) -> dict:
        """What a text's ``serialize`` adds: nothing for a text without entries, so it writes what it wrote before
        bibliographies existed; else the entries' texts, in order."""
        return {"bibliography": [entry.text for entry in self._entries]} if self._entries else {}

    @classmethod
    def from_state(cls, state: Mapping[str, Any]) -> Bibliography:
        """Inverse of :meth:`state` (none before D2183)."""
        return cls(read_entry(text) for text in state.get("bibliography", ()))


@dataclass(frozen=True)
class BibliographyChanged:
    """The bibliography of the text changed: all of it, as :meth:`Bibliography.to_summaries` says it."""

    entries: tuple[dict, ...]

    def to_data(self) -> dict:
        """The plain-data form of the event, as sent to clients."""
        return {"type": "bibliography", "entries": list(self.entries)}
