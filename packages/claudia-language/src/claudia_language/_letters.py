"""Letter patterns of a language (D1856): how often each letter triple occurs in the words of its dictionary.

A word no dictionary knows ("Adress", "adress") still leans to a language by its letters: "ss" at the end, "dr" after
a vowel, "th" or "sch". The build counts the triples of every dictionary word, lower-cased and with ``^`` and ``$``
marking its ends, into ``letters.tsv``; :class:`LetterModel` reads them back and scores a word by the mean log
probability of its triples, add-one smoothed, so a triple the language never has costs the same in every language
with the same amount of data.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path

__all__ = ["LETTERS_FILE", "LetterModel", "count_letters", "triples", "write_letters"]

LETTERS_FILE = "letters.tsv"


def triples(word: str) -> list[str]:
    """The letter triples of ``word``, lower-cased, with ``^`` before and ``$`` after it: "Haus" gives ``^ha``,
    ``hau``, ``aus``, ``us$``."""
    letters = "^" + word.lower() + "$"
    return [letters[i : i + 3] for i in range(len(letters) - 2)]


def count_letters(words: Iterable[str]) -> Counter[str]:
    """How often each letter triple occurs in ``words`` (each word once, as a dictionary lists it)."""
    counts: Counter[str] = Counter()
    for word in words:
        if any(c.isalpha() for c in word):
            counts.update(triples(word))
    return counts


def write_letters(path: Path, counts: Mapping[str, int], *, least: int = 1) -> None:
    """Write ``counts`` to ``path`` as ``letters.tsv``, leaving out triples seen fewer than ``least`` times; the
    first line after the comment says how many triples were counted in all, so the probabilities stay right."""
    total = sum(counts.values())
    kept = sorted((t, n) for t, n in counts.items() if n >= least and "\t" not in t and "\n" not in t)
    lines = ["# letter triple<TAB>count (D1856)", f"*\t{total}", *(f"{t}\t{n}" for t, n in kept)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class LetterModel:
    """The letter triples of one language and their log probabilities."""

    def __init__(self, counts: Mapping[str, int], total: int | None = None) -> None:
        self._total = total if total is not None else sum(counts.values())
        # every triple ever seen gets one more count; an unseen one gets one count of its own
        self._unseen = math.log(1 / (self._total + len(counts) + 1))
        self._log = {t: math.log((n + 1) / (self._total + len(counts) + 1)) for t, n in counts.items()}

    @classmethod
    def read(cls, path: Path) -> LetterModel:
        """The model in ``letters.tsv``; ``ValueError`` for a line that is not a triple and a count."""
        counts: dict[str, int] = {}
        total: int | None = None
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line or line.startswith("#"):
                continue
            triple, _, count = line.partition("\t")
            if not count.isdigit():
                raise ValueError(f"{path.name}: line {number} is not a letter triple and a count")
            if triple == "*":
                total = int(count)
            else:
                counts[triple] = int(count)
        return cls(counts, total)

    def score(self, word: str) -> float:
        """The mean log probability of the word's letter triples (higher: more like this language's words)."""
        found = triples(word)
        return sum(self._log.get(t, self._unseen) for t in found) / len(found)
