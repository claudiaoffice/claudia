"""What the docx and odt converters share of stated languages (E17.7, D1844): the script a character is written in,
which decides where a file says its language; what a paragraph states as the file says it, character by character;
and which language each character of a paragraph of the text is stated in."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from claudia_core import Paragraph, Run

#: Stated for words that are never checked (D1843).
NO_LANGUAGE = "zxx"

_EAST_ASIAN = (
    (0x1100, 0x11FF),
    (0x2E80, 0x2FFF),
    (0x3000, 0x303F),
    (0x3040, 0x30FF),
    (0x3100, 0x31FF),
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xA960, 0xA97F),
    (0xAC00, 0xD7FF),
    (0xF900, 0xFAFF),
    (0xFF00, 0xFFEF),
    (0x20000, 0x3FFFF),
)
_COMPLEX = (
    (0x0590, 0x08FF),  # Hebrew, Arabic, Syriac, Thaana, N'Ko
    (0x0900, 0x0DFF),  # the Indic scripts and Sinhala
    (0x0E00, 0x0EFF),  # Thai and Lao
    (0xFB1D, 0xFDFF),
    (0xFE70, 0xFEFF),
)


def script_of(char: str) -> str:
    """The kind of script ``char`` is written in: ``"asian"`` (Chinese, Japanese, Korean), ``"complex"`` (Arabic,
    Hebrew, the Indic scripts, Thai) or ``"western"``: a file says each one's language in a place of its own."""
    point = ord(char)
    if any(low <= point <= high for low, high in _EAST_ASIAN):
        return "asian"
    if any(low <= point <= high for low, high in _COMPLEX):
        return "complex"
    return "western"


@dataclass(frozen=True)
class ReadLanguages:
    """The language each character of a paragraph's words is in, as the file says it (``None``: it says none), and the
    styles whose language its words took."""

    chars: tuple[str | None, ...]
    styles: frozenset[str]


def stated(read: ReadLanguages, text: str, document: str | None) -> tuple[str | None, tuple[Run, ...]]:
    """The language ``text`` states and its runs with the languages its words state of their own (all written by
    nobody known), from what the file says of each character (``read``) and the document's language ``document``.
    When the file's words are not ``text`` (a reference read as its words) only the paragraph's language is kept."""
    letters = Counter(language for char, language in zip(text, read.chars, strict=False) if char.isalpha())
    letters.pop(None, None)
    own = letters.most_common(1)[0][0] if letters else None
    language = own if own is not None and not _same(own, document) else None
    base = language or document
    if not text:
        return language, ()
    if len(read.chars) != len(text):
        return language, (Run(len(text), None),)
    runs: list[Run] = []
    for char_language in read.chars:
        mine = char_language if char_language is not None and not _same(char_language, base) else None
        if runs and runs[-1].language == mine:
            runs[-1] = Run(runs[-1].length + 1, None, None, mine)
        else:
            runs.append(Run(1, None, None, mine))
    return language, tuple(runs)


def _same(a: str | None, b: str | None) -> bool:
    return (a or "").lower() == (b or "").lower()


def languages_of(paragraph: Paragraph) -> list[str | None]:
    """The language stated for each character of ``paragraph`` (its words', else its own; ``None``: the document's)."""
    out: list[str | None] = []
    for run in paragraph.runs:
        out += [run.language or paragraph.language] * run.length
    return (out + [paragraph.language] * len(paragraph.text))[: len(paragraph.text)]


def restated(before: Paragraph, after: Paragraph) -> bool:
    """Whether a paragraph of a kept file states its languages otherwise than it did: its own, or which languages its
    words state in which order. Words typed inside stated words take theirs from the file's runs as they are; a
    paragraph whose runs say nothing (none known) is left as the file has it."""
    if not after.runs:
        return False
    return before.language != after.language or _order(before) != _order(after)


def _order(paragraph: Paragraph) -> tuple[str | None, ...]:
    out: list[str | None] = []
    for run in paragraph.runs:
        if run.length and (not out or out[-1] != run.language):
            out.append(run.language)
    return tuple(out)
