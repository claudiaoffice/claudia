"""The runs of words of a paragraph of a kept docx when its words are written again (CODE-145, D2023).

A run's properties (``w:rPr``) say how its words look and what they are: bold, a character style, a language of their
own (an English quotation in a German text), "do not check" for names and code. The model holds none of it, so an
edited paragraph is written again from its words; each word keeps the properties it had in the file, and a word that is
new takes those of the word before it (at the start of the paragraph, of the word after it), as a person typing in
Word would get them."""

from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from typing import Any

from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph as DocxParagraph

from ._docx_links import same_stretches
from ._docx_pictures import text_length

#: What a run of text holds: the words and the marks between them. A run that holds anything else (a picture, a note's
#: mark, a field) is not text and stays when the words of its paragraph are written again.
_TEXT_ONLY = tuple(qn(tag) for tag in ("w:rPr", "w:t", "w:tab", "w:br", "w:cr", "w:noBreakHyphen", "w:softHyphen"))

#: A character whose properties are not known yet: new, or one of a link's or a picture's.
_UNKNOWN = object()


def is_words(run: Any) -> bool:  # noqa: ANN401
    """Whether ``run`` (a ``w:r``) holds only words and the marks between them."""
    return all(child.tag in _TEXT_ONLY for child in run)


def clear_runs(paragraph: DocxParagraph) -> None:
    """Take the runs of words out of ``paragraph``: the new text is written after what stays."""
    element = paragraph._p  # python-docx's own documented way to reach markup it does not model (its FAQ)
    for run in element.findall(qn("w:r")):
        if is_words(run):
            element.remove(run)


def run_looks(paragraph: Any, before: str, after: str) -> list[Any]:  # noqa: ANN401
    """For each character of ``after``, the new words of ``paragraph`` (a ``w:p`` whose words are ``before``), the
    ``w:rPr`` it is written with, or ``None`` for none."""
    old = _old_looks(paragraph, len(before))
    new: list[Any] = [_UNKNOWN] * len(after)
    for start, place, size in same_stretches(before, after):
        new[place : place + size] = old[start : start + size]
    return _filled(new)


def add_runs(paragraph: DocxParagraph, words: str, looks: Sequence[Any]) -> None:
    """Add ``words`` to ``paragraph`` as runs, a new one where the look changes (``looks``: one per character)."""
    start = 0
    for end in range(1, len(words) + 1):
        if end == len(words) or looks[end] is not looks[start]:
            run = paragraph.add_run(words[start:end])
            if looks[start] is not None:
                run._r.insert(0, deepcopy(looks[start]))
            start = end


def _old_looks(paragraph: Any, length: int) -> list[Any]:  # noqa: ANN401
    """The ``w:rPr`` of each character of the words of ``paragraph`` (``None`` for none); a link's or a picture's
    characters are unknown."""
    looks: list[Any] = []
    for child in paragraph:
        size = text_length(child)
        known = child.tag == qn("w:r") and is_words(child)
        looks += [child.find(qn("w:rPr")) if known else _UNKNOWN] * size
    return (looks + [_UNKNOWN] * length)[:length]


def _filled(looks: list[Any]) -> list[Any]:
    """``looks`` with each unknown taking the look before it, and those at the start the first one known."""
    first = next((look for look in looks if look is not _UNKNOWN), None)
    filled: list[Any] = []
    for look in looks:
        filled.append(look if look is not _UNKNOWN else (filled[-1] if filled else first))
    return filled
