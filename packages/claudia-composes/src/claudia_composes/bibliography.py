"""The bibliography of a text (E9.15, D2183, D2185): its bibliography entries, in the order they were added.

An entry belongs to the document, as the BibTeX text it was given (:class:`~claudia_composes.BibEntry`); nothing
outside the document is asked to read it, so it reads the same on every server and after every source is gone.

Each entry has three ways of being told apart (D2185):

* its **id**, made by the server and never given twice: what a citation and an undo step hold;
* its **citation key**, BibTeX's own name, once in the bibliography whatever its case (D2184), and written out
  unchanged on export;
* its **name**, what people find it by. It is worked out from the entry ("Victor et al. 2019") until somebody chooses
  one. Entries whose worked-out names would be the same all get a letter after the year ("Meadows 1999a",
  "Meadows 1999b"), in the order of their titles as the author-year style letters them, so that a name and a
  citation agree; somebody who finds that hard to remember renames them. A chosen name is the entry's own; the
  worked-out ones step aside for it. Names are a namespace of the bibliography's, not the things' of D550.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from typing import Any

from claudia_core import MAX_THING_NAME, Refusal, clean_name, distinct_name, name_key, name_problem

from .bibtex import BibEntry, read_entry

#: How many words of its title an entry without authors is called by.
TITLE_WORDS = 5


@dataclass(frozen=True)
class KeptEntry:
    """One entry of a bibliography: its ``id``, the ``entry`` itself and the name a person ``chosen`` for it (empty
    while it is called by its worked-out name)."""

    id: str
    entry: BibEntry
    chosen: str = ""

    def to_data(self) -> dict:
        """The plain-data form in the state of a text."""
        return {"id": self.id, "text": self.entry.text} | ({"name": self.chosen} if self.chosen else {})

    @classmethod
    def from_data(cls, data: Mapping[str, Any]) -> KeptEntry:
        """Inverse of :meth:`to_data`."""
        return cls(str(data["id"]), read_entry(str(data["text"])), str(data.get("name", "")))


@dataclass(frozen=True)
class NamedEntry:
    """An entry and the name it has now."""

    kept: KeptEntry
    name: str

    @property
    def id(self) -> str:
        """The entry's id."""
        return self.kept.id

    def to_summary(self) -> dict:
        """What the clients are told of the entry: its id, its name and whether somebody chose it, and what
        :meth:`BibEntry.to_summary` says."""
        return {"id": self.id, "name": self.name, "named": bool(self.kept.chosen), **self.kept.entry.to_summary()}


def worked_out_name(entry: BibEntry) -> str:
    """What an entry is called until somebody names it: its authors' family names and its year ("Victor et al. 2019",
    "Meadows & Randers 1999"), the start of its title in place of authors it does not name, its citation key when it
    has neither."""
    names = entry.family_names()
    if len(names) == 1 and not entry.more_authors():
        who = names[0]
    elif len(names) == 2 and not entry.more_authors():  # noqa: PLR2004  # "A & B"; three or more are "A et al."
        who = f"{names[0]} & {names[1]}"
    elif names:
        who = f"{names[0]} et al."
    else:
        words = (entry.field("title") or "").split()
        who = " ".join(words[:TITLE_WORDS]) + ("…" if len(words) > TITLE_WORDS else "")
    named = clean_name(f"{who} {entry.year()}") if who else ""
    return _fitted(named or entry.key)


def _fitted(name: str) -> str:
    return name if len(name) <= MAX_THING_NAME else name[: MAX_THING_NAME - 1].rstrip() + "…"


def title_order(entries: Iterable[KeptEntry]) -> list[KeptEntry]:
    """``entries`` in the order their letters after the year go, "a" first: by title, without case, then by id. The
    names of entries and the author-year style letter alike (D2185, D2186)."""
    return sorted(entries, key=lambda kept: ((kept.entry.field("title") or "").casefold(), kept.id))


def year_letter(at: int) -> str:
    """The letter after the year of the ``at``-th of works alike: "a" to "z", then "aa", "ab", …"""
    return chr(ord("a") + at) if at < 26 else year_letter(at // 26 - 1) + chr(ord("a") + at % 26)  # noqa: PLR2004


class Bibliography:
    """The entries of a text, in the order they were added; an entry is found by its id, or by its citation key in any
    case."""

    def __init__(self, entries: Iterable[KeptEntry] = ()):
        self._entries: list[KeptEntry] = []
        for kept in entries:
            self.add(kept)

    def __iter__(self) -> Iterator[KeptEntry]:
        return iter(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def _index(self, entry_id: str) -> int | None:
        return next((at for at, kept in enumerate(self._entries) if kept.id == entry_id), None)

    def get(self, entry_id: str) -> KeptEntry | None:
        """The entry with this id, if there is one."""
        at = self._index(entry_id)
        return None if at is None else self._entries[at]

    def with_key(self, key: str) -> KeptEntry | None:
        """The entry whose citation key is ``key`` in any case, if there is one."""
        wanted = key.casefold()
        return next((kept for kept in self._entries if kept.entry.key.casefold() == wanted), None)

    def add(self, kept: KeptEntry, at: int | None = None) -> None:
        """Add ``kept`` at the place ``at`` (at the end for ``None``). ``ValueError`` when its id or its citation key is
        taken: the command that adds it says so to the person first."""
        if self._index(kept.id) is not None:
            raise ValueError(f"the bibliography has an entry {kept.id!r} already")
        if self.with_key(kept.entry.key) is not None:
            raise ValueError(f"the bibliography has the citation key {kept.entry.key!r} already")
        self._entries.insert(len(self._entries) if at is None else at, kept)

    def remove(self, entry_id: str) -> tuple[KeptEntry, int]:
        """Take the entry ``entry_id`` away; it and the place it had. ``KeyError`` when there is none."""
        at = self._index(entry_id)
        if at is None:
            raise KeyError(entry_id)
        return self._entries.pop(at), at

    def choose_name(self, entry_id: str, name: str) -> str:
        """Give the entry ``entry_id`` the name ``name`` (cleaned), or back its worked-out one for ``""``; the name it
        had chosen before. :class:`~claudia_core.Refusal` for a name that cannot be one or that another entry has now,
        ``KeyError`` for an entry there is not."""
        at = self._index(entry_id)
        if at is None:
            raise KeyError(entry_id)
        wanted = clean_name(name)
        if wanted:
            problem = name_problem(wanted)
            if problem is not None:
                raise problem
            other = next((e for e in self.named() if e.id != entry_id and name_key(e.name) == name_key(wanted)), None)
            if other is not None:
                raise Refusal("The bibliography has an entry called “{name}” already", name=other.name)
        old = self._entries[at].chosen
        self._entries[at] = replace(self._entries[at], chosen=wanted)
        return old

    def named(self) -> list[NamedEntry]:
        """Every entry with the name it has now, in order (see the module's text for how names are worked out)."""
        chosen = [kept.chosen for kept in self._entries if kept.chosen]
        plain = {kept.id: worked_out_name(kept.entry) for kept in self._entries if not kept.chosen}
        alike: dict[str, list[KeptEntry]] = {}
        for kept in self._entries:
            if not kept.chosen:
                alike.setdefault(name_key(plain[kept.id]), []).append(kept)
        clashing = {name_key(name) for name in chosen}
        lettered: dict[str, str] = {}
        for key, group in alike.items():
            dated = [kept for kept in group if kept.entry.year() and plain[kept.id].endswith(kept.entry.year())]
            if len(group) > 1 or key in clashing:
                for at, kept in enumerate(title_order(dated)):
                    lettered[kept.id] = _fitted(plain[kept.id] + year_letter(at))
        taken = list(chosen)
        named: list[NamedEntry] = []
        for kept in self._entries:
            if kept.chosen:
                named.append(NamedEntry(kept, kept.chosen))
                continue
            name = distinct_name(lettered.get(kept.id, plain[kept.id]), taken)  # " (2)" where letters cannot help
            taken.append(name)
            named.append(NamedEntry(kept, name))
        return named

    def to_summaries(self) -> list[dict]:
        """What the clients are told of every entry (:meth:`NamedEntry.to_summary`)."""
        return [named.to_summary() for named in self.named()]

    def state(self) -> dict:
        """What a text's ``serialize`` adds: nothing for a text without entries, so it writes what it wrote before
        bibliographies existed; else the entries, in order."""
        return {"bibliography": [kept.to_data() for kept in self._entries]} if self._entries else {}

    @classmethod
    def from_state(cls, state: Mapping[str, Any]) -> Bibliography:
        """Inverse of :meth:`state` (none before D2183)."""
        return cls(KeptEntry.from_data(item) for item in state.get("bibliography", ()))


@dataclass(frozen=True)
class BibliographyChanged:
    """The bibliography of the text changed: all of it, as :meth:`Bibliography.to_summaries` says it."""

    entries: tuple[dict, ...]

    def to_data(self) -> dict:
        """The plain-data form of the event, as sent to clients."""
        return {"type": "bibliography", "entries": list(self.entries)}
