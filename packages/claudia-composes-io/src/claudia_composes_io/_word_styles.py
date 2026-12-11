"""What the docx and odt converters share of word styles (E9.35, D2243): which a text uses, the word style of each
character of a paragraph, and a paragraph's runs with the word styles a file gave its words."""

from __future__ import annotations

from collections.abc import Sequence

from claudia_composes import TextModel
from claudia_core import Paragraph, Run
from claudia_core.paragraphs import styled_stretches, with_word_style


def used_word_styles(model: TextModel) -> set[str]:
    """The word styles the paragraphs of the text use: the ones a file is given."""
    return {run.word_style for paragraph in model.paragraphs for run in paragraph.runs if run.word_style}


def unchanged_word_styles(baseline: TextModel, current: TextModel) -> set[str]:
    """The word styles that look as they did when a kept file was read: the file's character styles of them stay."""
    return {
        style.id
        for style in current.styles
        if style.id in baseline.styles and baseline.styles.computed(style.id) == current.styles.computed(style.id)
    }


def word_styles_of_chars(paragraph: Paragraph) -> list[str | None]:
    """The word style of each character of ``paragraph`` (``None``: none)."""
    out: list[str | None] = []
    for start, end, style in styled_stretches(paragraph.runs):
        out += [style] * (end - start)
    return (out + [None] * len(paragraph.text))[: len(paragraph.text)]


def restyled(before: Paragraph, after: Paragraph) -> bool:
    """Whether a paragraph of a kept file has its words in other word styles than it had: which word styles, in which
    order. Words typed inside styled words take theirs, as the file's runs do; how long each stretch is, is no
    change of word style. A paragraph whose runs say nothing (none known) is left as the file has it."""
    if not after.runs:
        return False
    return _order(before) != _order(after)


def _order(paragraph: Paragraph) -> tuple[str | None, ...]:
    return tuple(style for _, _, style in styled_stretches(paragraph.runs))


def with_word_styles(runs: Sequence[Run], text: str, chars: Sequence[str | None]) -> tuple[Run, ...]:
    """``runs`` (of ``text``) with the word style a file gave each character (``chars``); as they are when the file's
    words are not ``text`` (a reference read as its words) or it gave none."""
    if len(chars) != len(text) or not any(chars):
        return tuple(runs)
    base = list(runs) if runs else [Run(len(text), None)]
    styles: list[tuple[int, str | None]] = []
    for style in chars:
        if styles and styles[-1][1] == style:
            styles[-1] = (styles[-1][0] + 1, style)
        else:
            styles.append((1, style))
    return tuple(with_word_style(base, 0, tuple(styles)))


__all__ = ["restyled", "unchanged_word_styles", "used_word_styles", "with_word_styles", "word_styles_of_chars"]
