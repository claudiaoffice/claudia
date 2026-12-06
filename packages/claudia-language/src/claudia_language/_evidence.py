"""What a word says about its language, for any detector to weigh (D1848): the script its letters are in, whether a
language's dictionary has it, and how much its letters look like the language's words."""

from __future__ import annotations

import unicodedata
from functools import lru_cache

from .package import LanguagePackage

__all__ = ["in_dictionary", "letters_score", "script_of", "script_share"]

#: Unicode's names of scripts (the first word of a letter's name) as ISO 15924 codes, for the scripts a package states
_SCRIPTS = {
    "LATIN": "Latn",
    "CYRILLIC": "Cyrl",
    "GREEK": "Grek",
    "ARABIC": "Arab",
    "HEBREW": "Hebr",
    "DEVANAGARI": "Deva",
    "THAI": "Thai",
    "HANGUL": "Hang",
    "HIRAGANA": "Hira",
    "KATAKANA": "Kana",
    "CJK": "Hani",
    "ARMENIAN": "Armn",
    "GEORGIAN": "Geor",
}


@lru_cache(maxsize=4096)
def script_of(letter: str) -> str:
    """The ISO 15924 code of a letter's script (``"Latn"``), or Unicode's own name of it for a script not listed."""
    first = unicodedata.name(letter, "UNKNOWN").split(" ")[0]
    return _SCRIPTS.get(first, first)


def script_share(word: str, scripts: tuple[str, ...]) -> float:
    """The share of the word's letters written in one of ``scripts``, from 0 to 1 (1 for a word without letters)."""
    letters = [c for c in word if c.isalpha()]
    if not letters:
        return 1.0
    return sum(script_of(c) in scripts for c in letters) / len(letters)


def in_dictionary(package: LanguagePackage, word: str) -> bool:
    """Whether any of the package's regional dictionaries takes ``word`` as right."""
    return any(d.is_right(word) for d in package.dictionaries.values())


def letters_score(package: LanguagePackage, word: str) -> float | None:
    """How much the word's letters look like the language's words (:class:`~.parts.Letters`); ``None`` for a package
    without letter patterns."""
    return package.letters.score(word) if package.letters is not None else None
