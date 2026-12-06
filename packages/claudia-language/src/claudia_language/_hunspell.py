"""A dictionary in Hunspell format, read by spylls (D1846): the base ``.aff``/``.dic`` with Claudia's additions merged
in on load, and the forbidden words taken out.

The additions are lines in ``.dic`` form (``Klimaticket`` or ``Klimaticket/S`` with the base's flags), so an added word
inflects like the base's words and is offered as an alternative like them. A forbidden word is never right and never
offered, whatever the base says.
"""

from __future__ import annotations

import io
from itertools import islice
from pathlib import Path

from spylls.hunspell import Dictionary as _Spylls
from spylls.hunspell import readers
from spylls.hunspell.readers.file_reader import BaseReader, FileReader


class _Lines(BaseReader):
    """spylls' reader over text already read: the base ``.dic`` and the additions, one after the other."""

    def __init__(self, text: str) -> None:
        self._text = text
        super().__init__(io.StringIO(text))

    def reset_encoding(self, encoding: str) -> None:  # the text is decoded already
        self.reset_io(io.StringIO(self._text))


def _count_line(line: str) -> bool:
    return line.strip().isdigit()


def dictionary_words(stem: Path) -> list[str]:
    """The words of ``<stem>.dic`` as they are listed, without their flags: what the letter patterns are counted
    from (D1856). Read in the encoding its ``.aff`` names; comment lines (a tab first) are skipped."""
    _, context = readers.read_aff(FileReader(f"{stem}.aff"))
    lines = Path(f"{stem}.dic").read_text(encoding=context.encoding, errors="replace").splitlines()
    if lines and _count_line(lines[0]):
        lines = lines[1:]
    return [_word(line) for line in lines if line.strip() and not line.startswith(("\t", "#"))]


def _word(line: str) -> str:
    """The word of a ``.dic`` line: up to its flags (``/``) or its morphology (a tab or a space)."""
    for end, char in enumerate(line):
        if char in "/\t " and end > 0 and line[end - 1] != "\\":
            return line[:end]
    return line


class HunspellDictionary:
    """The spelling of one variant of a language, from ``<stem>.aff`` and ``<stem>.dic``."""

    def __init__(self, stem: Path, additions: list[str], forbidden: frozenset[str]) -> None:
        aff, context = readers.read_aff(FileReader(f"{stem}.aff"))
        base = Path(f"{stem}.dic").read_text(encoding=context.encoding, errors="surrogateescape").splitlines()
        if base and _count_line(base[0]):
            base = base[1:]
        text = "\n".join([str(len(base) + len(additions)), *base, *additions]) + "\n"
        self._spylls = _Spylls(aff, readers.read_dic(_Lines(text), aff=aff, context=context))
        self._forbidden = forbidden

    def is_right(self, word: str) -> bool:
        return word not in self._forbidden and bool(self._spylls.lookup(word))

    def alternatives(self, word: str, limit: int = 5) -> list[str]:
        # neither the word she wrote nor a part of a compound ("Adress-", "-dress") is a word she meant
        offered = (
            w
            for w in self._spylls.suggest(word)
            if w != word and w not in self._forbidden and not w.startswith("-") and not w.endswith("-")
        )
        return list(islice(offered, max(limit, 0)))

    def stems(self, word: str) -> list[str]:
        if not self.is_right(word):
            return []
        found: list[str] = []
        for form in self._spylls.lookuper.good_forms(word):
            if form.stem not in found:
                found.append(form.stem)
        return found
