"""The parts of a package that are plain text: the word splitter by the Unicode word rules, the frequency list and
the word lists."""

from __future__ import annotations

import unicodedata
from pathlib import Path
from typing import Literal

import regex

from .parts import Segment

#: Unicode's default word boundaries (UAX #29) as the ``regex`` module draws them under its WORD flag
_BOUNDARY = regex.compile(r"(?w)\b")


def _kind(piece: str) -> Literal["word", "number", "other"]:
    categories = {unicodedata.category(c)[0] for c in piece}
    if "L" in categories:
        return "word"
    if "N" in categories:
        return "number"
    return "other"


class UnicodeSplitter:
    """Cuts text where the Unicode word rules allow: a compound stays one word, the hyphen in "E-Mail" splits,
    an apostrophe between letters joins, "1.000" is one number. Languages written without spaces need a splitter
    with a dictionary instead (a later package)."""

    version = f"uax29-regex-{regex.__version__}"

    def split(self, text: str) -> list[Segment]:
        cuts = sorted({0, len(text), *(m.start() for m in _BOUNDARY.finditer(text))})
        return [Segment(a, b, _kind(text[a:b])) for a, b in zip(cuts, cuts[1:], strict=False) if a < b]


def _entries(path: Path) -> list[str]:
    """The lines of a text file that are not empty and not comments (``#``)."""
    lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    return [line for line in lines if line and not line.startswith("#")]


class ZipfFrequencies:
    """A frequency list of ``word<TAB>zipf`` lines."""

    def __init__(self, path: Path) -> None:
        table: dict[str, float] = {}
        for number, line in enumerate(_entries(path), start=1):
            word, _, value = line.partition("\t")
            try:
                table[word] = float(value)
            except ValueError:
                raise ValueError(f"{path.name}, entry {number}: {line[:40]!r} is not word<TAB>number") from None
        self._table = table

    def zipf(self, word: str) -> float | None:
        found = self._table.get(word)
        return self._table.get(word.lower()) if found is None else found


class NoFrequencies:
    """The frequencies of a package that has none."""

    def zipf(self, word: str) -> float | None:
        return None


class FolderWordLists:
    """``<name>.txt`` files in a folder, one entry per line."""

    def __init__(self, folder: Path | None) -> None:
        files = sorted(folder.glob("*.txt")) if folder is not None and folder.is_dir() else []
        self._lists = {path.stem: frozenset(_entries(path)) for path in files}

    def names(self) -> tuple[str, ...]:
        return tuple(self._lists)

    def words(self, name: str) -> frozenset[str]:
        return self._lists.get(name, frozenset())


class NoThesaurus:
    """The thesaurus of a package that has none."""

    def senses(self, word: str) -> list:
        return []
