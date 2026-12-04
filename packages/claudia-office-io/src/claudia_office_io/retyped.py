"""Where the characters of words written again come from (D2023): what a kept file said of the old words carried over
to the new ones.

A format's patch writes a changed paragraph again from the model's words; what the file said of each character (the
properties of its run, the paragraph it was in) the model does not hold. The old and the new words are matched word
by word, as a person edits them: a word left as it was keeps what it had, a word typed over another takes what the
first character of the old one had (Word gives a word typed over a selection the look of what it replaces), and a word
typed in takes what the character before it has (at the start, the one after it)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from difflib import SequenceMatcher
from typing import Any, Final

#: What is not known of a character of the old words: one that has no run of words of its own (a link's, a picture's,
#: a paragraph break). It takes what its neighbours have, like a new one.
UNKNOWN: Final = object()

#: The most words that are matched one by one; past it a text is matched by what it starts and ends with, which is
#: where a person edits a long paragraph, and costs nothing.
_MATCHED_WHOLE = 2000
_WORDS = re.compile(r"\w+|\W", re.UNICODE)


def carried_over(before: str, after: str, old: Sequence[Any], default: Any = None) -> list[Any]:  # noqa: ANN401
    """For each character of ``after``, what ``old`` (one value per character of ``before``, :data:`UNKNOWN` where
    nothing is known) says of the character it comes from; ``default`` where nothing at all is known."""
    new: list[Any] = [UNKNOWN] * len(after)
    for tag, start, end, place, stop in _edits(before, after):
        if tag == "equal":
            new[place:stop] = old[start:end]
        elif tag == "replace":
            new[place:stop] = [old[start]] * (stop - place)
    return _filled(new, default)


def _edits(before: str, after: str) -> list[tuple[str, int, int, int, int]]:
    """What became of the words of ``before`` in ``after``, as :meth:`difflib.SequenceMatcher.get_opcodes` says it, in
    characters."""
    old, new = _WORDS.findall(before), _WORDS.findall(after)
    if len(old) > _MATCHED_WHOLE or len(new) > _MATCHED_WHOLE:
        return _ends(before, after)
    at_old, at_new = _offsets(old), _offsets(new)
    return [
        (tag, at_old[i1], at_old[i2], at_new[j1], at_new[j2])
        for tag, i1, i2, j1, j2 in SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
    ]


def _ends(before: str, after: str) -> list[tuple[str, int, int, int, int]]:
    """The edits of a long text: what it starts and ends with stays, what is between them is typed over."""
    head = 0
    while head < min(len(before), len(after)) and before[head] == after[head]:
        head += 1
    tail = 0
    while tail < min(len(before), len(after)) - head and before[-1 - tail] == after[-1 - tail]:
        tail += 1
    middle = "replace" if head < len(before) - tail and head < len(after) - tail else "insert"
    return [
        ("equal", 0, head, 0, head),
        (middle, head, len(before) - tail, head, len(after) - tail),
        ("equal", len(before) - tail, len(before), len(after) - tail, len(after)),
    ]


def _offsets(words: list[str]) -> list[int]:
    """Where each word starts, in characters, and where the last one ends."""
    offsets = [0]
    for word in words:
        offsets.append(offsets[-1] + len(word))
    return offsets


def _filled(values: list[Any], default: Any) -> list[Any]:  # noqa: ANN401
    """``values`` with each unknown taking the value before it, and those at the start the first one known."""
    first = next((value for value in values if value is not UNKNOWN), default)
    filled: list[Any] = []
    for value in values:
        filled.append(value if value is not UNKNOWN else (filled[-1] if filled else first))
    return filled
