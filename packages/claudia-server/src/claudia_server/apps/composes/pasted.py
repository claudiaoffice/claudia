"""Word styles on pasted words (E9.35, D2243).

A paste from outside brings the five known looks as built-in word styles (the page maps them); a paste from another
claudia document brings its word styles by id, with what they are, and a word style the document lacks is added to it.
Either way the words go in as `replace_text` puts any text in, and the word styles are laid on them afterwards, in the
same step: a paste is undone as one.
"""

from __future__ import annotations

from collections.abc import Sequence

from claudia_composes import InsertText, SetWordStyle, TextModel
from claudia_core import WORD_KIND, Command, CreateStyle, StyleDef, plain
from claudia_core.facets import check_kind

from ...i18n import msg
from ...protocol import RequestError

#: How many word styles one paste may bring along: a page's styles are few, and a request is not a style book.
MAX_PASTED_STYLES = 50


def pasted_word_styles(
    model: TextModel, text: str, commands: Sequence[Command], stretches: list, definitions: list | None
) -> tuple[list[Command], list[Command]]:
    """The steps that add the word styles a paste brings and the document lacks, and those that lay the word styles on
    the pasted words: `stretches` are `[length, word style]` over `text` (`null`: none), one after the other.

    A word style the document has (by id, or a word style of the same name) is used as it is; one it lacks is added
    from `definitions` (`{id, name, purpose, css}`), never from anything else. A stretch whose word style is neither is
    left plain. The words of a table's box take none."""
    if len(plain(text)) != len(text):  # (the offsets would not hold: a paste brings no references, step H)
        return [], []
    spans = _spans(stretches, len(text))
    made, ids = _word_styles(model, {style for _, _, style in spans if style}, definitions or [])
    lines = _lines(text, commands)
    steps: list[Command] = []
    for start, end, style in spans:
        target = ids.get(style) if style else None
        if style and target is None:
            continue
        for paragraph, offset, line_start, line_end in lines:
            lo, hi = max(start, line_start), min(end, line_end)
            if lo < hi and model.takes_word_styles(paragraph):
                steps.append(SetWordStyle.of(paragraph, offset + lo - line_start, offset + hi - line_start, target))
    return made, steps


def _spans(stretches: list, length: int) -> list[tuple[int, int, str | None]]:
    """`[length, word style]` one after the other as `(start, end, word style)`; `invalid` unless they cover `length`
    characters exactly."""
    out: list[tuple[int, int, str | None]] = []
    at = 0
    try:
        for count, style in stretches:
            if not isinstance(count, int) or count < 0 or (style is not None and not isinstance(style, str)):
                raise ValueError
            out.append((at, at + count, style))
            at += count
    except (TypeError, ValueError):
        raise RequestError("invalid", msg("word styles are [length, word style] pairs")) from None
    if at != length:
        raise RequestError("invalid", msg("the word styles must cover the words pasted, no more and no less"))
    return out


def _word_styles(model: TextModel, wanted: set[str], definitions: list) -> tuple[list[Command], dict[str, str]]:
    """The word styles of the document that the pasted ones are, by their id in the paste; and the steps that add those
    it lacks, as `definitions` describe them."""
    if len(definitions) > MAX_PASTED_STYLES:
        raise RequestError("invalid", msg("a paste brings at most {limit} word styles", limit=MAX_PASTED_STYLES))
    book = model.styles
    described = {d.get("id"): d for d in definitions if isinstance(d, dict)}
    ids: dict[str, str] = {}
    made: list[Command] = []
    taken: set[str] = set()
    for style in sorted(wanted):
        found = book.get(style) if style in book else None
        if found is not None and found.kind == WORD_KIND:
            ids[style] = style
            continue
        definition = described.get(style)
        if definition is None:
            continue
        name = str(definition.get("name") or "").strip()
        same = next((s for s in book if s.kind == WORD_KIND and s.name.casefold() == name.casefold()), None)
        if same is not None:
            ids[style] = same.id
            continue
        css = definition.get("css")
        if not name or name.casefold() in taken or book.name_taken(name) or not isinstance(css, dict):
            continue
        try:
            check_kind(WORD_KIND, css)
        except ValueError:
            continue  # what a word style may not say is not brought along: its words are left plain
        new_id = book.unique_id(name)
        while new_id in {c.style.id for c in made if isinstance(c, CreateStyle)}:
            new_id = book.unique_id(f"{name} {len(made) + 1}")
        purpose = str(definition.get("purpose") or "")
        made.append(CreateStyle(StyleDef(new_id, name, purpose, None, dict(css), kind=WORD_KIND)))
        taken.add(name.casefold())
        ids[style] = new_id
    return made, ids


def _lines(text: str, commands: Sequence[Command]) -> list[tuple[str, int, int, int]]:
    """Where each line of `text` went: `(paragraph, offset, start, end)`, `start` and `end` offsets of `text`. The
    lines that have words are put in by an `InsertText` each, in order (`edit_plan`); an empty line has none."""
    inserted = iter(c for c in commands if isinstance(c, InsertText))
    out: list[tuple[str, int, int, int]] = []
    at = 0
    for line in text.split("\n"):
        if line:
            put = next(inserted, None)
            if put is None or put.text != line:
                return out  # (not a plan of lines: nothing to lay word styles on)
            out.append((put.paragraph, put.offset, at, at + len(line)))
        at += len(line) + 1
    return out


__all__ = ["MAX_PASTED_STYLES", "pasted_word_styles"]
