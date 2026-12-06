"""The values a language detector takes and gives (E17.2, D1843): kept apart from :mod:`.detect` so the detectors
themselves can use them."""

from __future__ import annotations

from dataclasses import dataclass

from claudia_core.language import LanguageError, normalize_language

__all__ = ["NO_LANGUAGE", "Detection", "Stated", "WordLanguage", "primary"]

#: Stated for words that are never to be checked (D1843): differs from ``None``, nothing stated.
NO_LANGUAGE = "zxx"


@dataclass(frozen=True)
class Stated:
    """What a person stated a stretch of text is written in (D1843): ``base`` for all of it (the document's language,
    D915), and ``spans`` over parts of it (a paragraph's, a few words'; E17.7), each ``(start, end, tag)`` with
    ``tag`` a language or :data:`NO_LANGUAGE`; a later span is more specific than an earlier one it overlaps.
    ``None`` is "nothing stated"."""

    base: str | None = None
    spans: tuple[tuple[int, int, str], ...] = ()

    def at(self, start: int, end: int) -> str | None:
        """The most specific statement over the word from ``start`` to ``end``."""
        for first, last, tag in reversed(self.spans):
            if first <= start and end <= last:
                return tag
        return self.base

    def tags(self) -> tuple[str, ...]:
        """Every language stated anywhere, without :data:`NO_LANGUAGE`, in order."""
        found = [t for t in (self.base, *(s[2] for s in self.spans)) if t and t != NO_LANGUAGE]
        return tuple(dict.fromkeys(found))


@dataclass(frozen=True)
class WordLanguage:
    """One word: where it is in the text (code points, as :class:`~claudia_language.parts.Segment`), its language
    (an installed package's tag, ``"de"``), or ``None``, and how sure the detector is of that, from 0 to 1."""

    start: int
    end: int
    language: str | None
    confidence: float


@dataclass(frozen=True)
class Detection:
    """What :func:`read_words` found: a :class:`WordLanguage` per word in order (numbers and punctuation are not
    words), the detector that found it (``"claudia 1"``), and the stated languages the server has no package for."""

    words: tuple[WordLanguage, ...]
    detector: str
    missing: tuple[str, ...] = ()


def primary(tag: str | None) -> str | None:
    """The language of a stated tag (``"de-AT"`` → ``"de"``); ``None`` for nothing, "no language" or no tag."""
    if not tag or tag == NO_LANGUAGE:
        return None
    try:
        return normalize_language(tag).split("-")[0]
    except LanguageError:
        return None
