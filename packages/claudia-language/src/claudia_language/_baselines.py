"""Three simple detectors to measure the others against on the test bench (D1848): each uses one kind of evidence
alone, so the bench shows what the others add.

``stated``
    every word is in the language stated over it: what a checker without a detector does.
``dictionary``
    a word one installed dictionary has is in that language; one several have, or none, keeps the stated language.
``letters``
    every word is in the language its letters look most like, and nothing else counts.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from ._detection import Stated, WordLanguage, primary
from ._evidence import in_dictionary, letters_score
from .package import Languages
from .parts import Segment

__all__ = ["DictionaryDetector", "LettersDetector", "StatedDetector"]


def _stated(stated: Stated, word: Segment, languages: Languages) -> str | None:
    said = primary(stated.at(word.start, word.end))
    return said if said in languages.tags else None


class StatedDetector:
    """Every word in the language stated over it."""

    name = "stated"
    version = "1"

    def detect(self, text: str, words: Sequence[Segment], stated: Stated, languages: Languages) -> list[WordLanguage]:
        answers = []
        for w in words:
            said = _stated(stated, w, languages)
            answers.append(WordLanguage(w.start, w.end, said, 1.0 if said else 0.0))
        return answers


class DictionaryDetector:
    """A word in exactly one installed dictionary is in its language; else the stated language."""

    name = "dictionary"
    version = "1"

    def detect(self, text: str, words: Sequence[Segment], stated: Stated, languages: Languages) -> list[WordLanguage]:
        answers = []
        for w in words:
            word = text[w.start : w.end]
            having = [p.tag for p in languages.packages if in_dictionary(p, word)]
            said = _stated(stated, w, languages)
            if len(having) == 1:
                answers.append(WordLanguage(w.start, w.end, having[0], 1.0))
            elif said is not None and (not having or said in having):
                answers.append(WordLanguage(w.start, w.end, said, 1 / max(len(having), 2)))
            elif having:
                answers.append(WordLanguage(w.start, w.end, having[0], 1 / len(having)))
            else:
                answers.append(WordLanguage(w.start, w.end, None, 0.0))
        return answers


class LettersDetector:
    """Every word in the language its letters look most like; the confidence is the share of that language in a
    softmax over the installed ones."""

    name = "letters"
    version = "1"

    def detect(self, text: str, words: Sequence[Segment], stated: Stated, languages: Languages) -> list[WordLanguage]:
        answers = []
        for w in words:
            word = text[w.start : w.end]
            scores = {p.tag: s for p in languages.packages if (s := letters_score(p, word)) is not None}
            if not scores:
                answers.append(WordLanguage(w.start, w.end, None, 0.0))
                continue
            top = max(scores.values())
            weights = {tag: math.exp(s - top) for tag, s in scores.items()}
            best = max(weights, key=lambda tag: weights[tag])
            answers.append(WordLanguage(w.start, w.end, best, round(weights[best] / sum(weights.values()), 4)))
        return answers
