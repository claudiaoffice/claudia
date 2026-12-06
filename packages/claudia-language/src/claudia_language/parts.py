"""What code may ask a language package (D1846): its interfaces, and what they answer with.

Nothing outside ``claudia_language`` knows how a package stores its data or which library reads it. A dictionary is
asked whether a word is right, for alternatives and for the words it is formed from; a thesaurus for the senses of a
word; a splitter for the words of a text; the frequencies how common a word is; the word lists for a list by name.
Every part answers offline, from the files of its package.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

__all__ = ["Dictionary", "Frequencies", "Letters", "Notice", "Segment", "Sense", "Splitter", "Thesaurus", "WordLists"]


@dataclass(frozen=True)
class Sense:
    """One meaning a word has in a thesaurus: its id there, what it means if the thesaurus says, and every word that
    has this meaning (the asked word among them)."""

    id: str
    gloss: str | None
    words: tuple[str, ...]


@dataclass(frozen=True)
class Segment:
    """A stretch of a text from ``start`` to ``end`` (code points of the Python string): a ``word``, a ``number``,
    or ``other`` (space, punctuation). The segments of a text follow one another and together are the whole text."""

    start: int
    end: int
    kind: Literal["word", "number", "other"]


@dataclass(frozen=True)
class Notice:
    """Where one source of a package's data comes from and under which licence; Help ▸ About lists them."""

    source: str
    url: str
    licence: str
    #: whether the licence allows commercial use; Claudia ships no source where it does not (D1846)
    commercial_use: bool
    #: the licence's text or the credit the source asks for, as the source gives it
    text: str = ""


class Dictionary(Protocol):
    """The spelling of one language as written in one region (``de-DE``, ``en-GB``)."""

    def is_right(self, word: str) -> bool:
        """Whether ``word`` is spelt right. Fast: asked for every word of a paragraph."""
        ...

    def alternatives(self, word: str, limit: int = 5) -> list[str]:
        """Up to ``limit`` words she may have meant, best first. Slow: asked only when she opens a gloss."""
        ...

    def stems(self, word: str) -> list[str]:
        """The dictionary words ``word`` is formed from (``houses`` → ``house``); empty for a word that is not right."""
        ...


class Thesaurus(Protocol):
    """Words of one language grouped by meaning."""

    def senses(self, word: str) -> list[Sense]:
        """Every meaning ``word`` has here; empty when the thesaurus does not know it."""
        ...


class Splitter(Protocol):
    """How the text of one language is cut into words."""

    #: changes whenever the same text may be cut differently
    version: str

    def split(self, text: str) -> list[Segment]:
        """The segments of ``text``, in order, covering all of it."""
        ...


class Frequencies(Protocol):
    """How common the words of one language are."""

    def zipf(self, word: str) -> float | None:
        """The word's frequency on the Zipf scale (about 7 for the commonest words, 1 for very rare ones), or
        ``None`` for a word the list does not have."""
        ...


class Letters(Protocol):
    """How a language's words are spelt, as letter patterns (D1856): what tells the language detector which language
    a word it finds in no dictionary leans to."""

    def score(self, word: str) -> float:
        """The mean log probability of the word's letter triples in this language (higher: more like its words)."""
        ...


class WordLists(Protocol):
    """Named lists of words or phrases of one language (``conjunctions``, ``fillers`` …), used by the glasses."""

    def names(self) -> tuple[str, ...]:
        """The names of the lists this package has."""
        ...

    def words(self, name: str) -> frozenset[str]:
        """The entries of the list ``name``; empty for a list the package does not have."""
        ...
