"""Claudia's first language detector (D1848): evidence per word, smoothed over the sentence by a hidden Markov model.

The states are the installed languages, *unknown*, and each language stated over the text that no installed package
reads: it scores only the stated bonus, so a word it states is not given to another language for want of a choice, and
glasses that need its package leave the word alone. Each word scores each state with log odds (:class:`Weights`): its
script, whether the language's dictionary has it, how much its letters look like the language's words, and a start bonus
for the language stated over it. Moving to another language between two neighbours costs a penalty, less across a
sentence end or a quotation mark. Viterbi picks the likeliest languages for the stretch; the forward-backward algorithm
gives each word the probability of its language, which is the confidence. Words stated as "no language" stand outside
the chain, and the chain goes on past them as past a sentence end.

Every number is in :class:`Weights`, so a variant to compare on the test bench is a subclass with other weights.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from ._detection import NO_LANGUAGE, Stated, WordLanguage, primary
from ._evidence import in_dictionary, letters_score, script_share
from .package import LanguagePackage, Languages
from .parts import Segment

__all__ = ["ClaudiaDetector", "Weights"]

#: between two words, any of these makes a weaker break: a sentence end, a quotation, a bracket, a dash
_BREAKS = frozenset('.!?;:„“”"«»‹›‚‘’()[]—–')


@dataclass(frozen=True)
class Weights:
    """The numbers of :class:`ClaudiaDetector`, as log odds added up per word and language."""

    #: what a word loses for a language when none of its letters is in a script the language is written in (a share of
    #: it when some are): high, but never a hard rule
    script: float = 10.0
    #: for a word the language's dictionary takes as right
    dictionary: float = 4.0
    #: for a word the language's dictionary lacks while another installed dictionary has it
    absent: float = -3.0
    #: times how much more the word's letters look like this language than like the mean of the installed ones
    letters: float = 3.0
    #: for the language stated over the word
    stated: float = 1.5
    #: what *unknown* scores for any word; it wins only where no language's script fits
    unknown: float = -1.0
    #: for moving to another language between two neighbouring words
    switch: float = -3.0
    #: the same across a sentence end, a quotation mark or a bracket
    switch_at_break: float = -1.0


class ClaudiaDetector:
    """The first detector, ``claudia`` (D1848): see the module's text. Subclass with other :attr:`weights`, a
    ``name`` and a ``version`` of its own to compare a variant on the test bench."""

    name = "claudia"
    version = "2"
    weights = Weights()

    def detect(self, text: str, words: Sequence[Segment], stated: Stated, languages: Languages) -> list[WordLanguage]:
        """Each word's language from the likeliest languages of the stretch, and its probability as the confidence."""
        packages = list(languages.packages)
        answers: list[WordLanguage | None] = [None] * len(words)
        chain = [i for i, w in enumerate(words) if stated.at(w.start, w.end) != NO_LANGUAGE]
        installed = {p.tag for p in packages}
        said = {primary(stated.at(words[i].start, words[i].end)) for i in chain}
        unread = sorted(tag for tag in said if tag is not None and tag not in installed)
        states: list[LanguagePackage | str | None] = [*packages, *unread, None]
        for i, w in enumerate(words):
            if i not in chain:
                answers[i] = WordLanguage(w.start, w.end, None, 1.0)
        if chain and packages:
            scores = [self._emission(text[words[i].start : words[i].end], words[i], stated, states) for i in chain]
            breaks = [
                self._break(text[words[a].end : words[b].start]) or (b - a > 1)
                for a, b in zip(chain, chain[1:], strict=False)
            ]
            best, posterior = self._decode(scores, breaks)
            for k, i in enumerate(chain):
                state = states[best[k]]
                tag = state if isinstance(state, str) or state is None else state.tag
                answers[i] = WordLanguage(words[i].start, words[i].end, tag, round(posterior[k][best[k]], 4))
        for i, w in enumerate(words):
            if answers[i] is None:
                answers[i] = WordLanguage(w.start, w.end, None, 0.0)
        return [a for a in answers if a is not None]

    @staticmethod
    def _break(between: str) -> bool:
        return any(c in _BREAKS for c in between)

    def _emission(
        self, word: str, segment: Segment, stated: Stated, states: Sequence[LanguagePackage | str | None]
    ) -> list[float]:
        w = self.weights
        said = primary(stated.at(segment.start, segment.end))
        packages = [p for p in states if isinstance(p, LanguagePackage)]
        letters = {p.tag: letters_score(p, word) for p in packages}
        known = [s for s in letters.values() if s is not None]
        having = {p.tag for p in packages if in_dictionary(p, word)}
        mean = sum(known) / len(known) if known else 0.0
        scores = []
        for state in states:
            if state is None:
                scores.append(w.unknown)
                continue
            if isinstance(state, str):  # stated, and no package reads it: no evidence for or against
                scores.append(w.stated if said == state else w.unknown)
                continue
            score = w.script * (script_share(word, state.scripts) - 1.0)
            if state.tag in having:
                score += w.dictionary
            elif having:
                score += w.absent
            own = letters[state.tag]
            if own is not None:
                score += w.letters * (own - mean)
            if said == state.tag:
                score += w.stated
            scores.append(score)
        return scores

    def _decode(self, scores: list[list[float]], breaks: list[bool]) -> tuple[list[int], list[list[float]]]:
        """Viterbi's best path and forward-backward's posterior per word, in log space."""
        n, k = len(scores), len(scores[0])

        def move(t: int, a: int, b: int) -> float:
            if a == b:
                return 0.0
            return self.weights.switch_at_break if breaks[t] else self.weights.switch

        best = [list(scores[0])]
        back: list[list[int]] = []
        for t in range(1, n):
            row, came = [], []
            for b in range(k):
                a = max(range(k), key=lambda a: best[-1][a] + move(t - 1, a, b))
                row.append(best[-1][a] + move(t - 1, a, b) + scores[t][b])
                came.append(a)
            best.append(row)
            back.append(came)
        path = [max(range(k), key=lambda s: best[-1][s])]
        for came in reversed(back):
            path.append(came[path[-1]])
        path.reverse()

        forward = [list(scores[0])]
        for t in range(1, n):
            forward.append(
                [_sum(forward[-1][a] + move(t - 1, a, b) for a in range(k)) + scores[t][b] for b in range(k)]
            )
        backward = [[0.0] * k for _ in range(n)]
        for t in range(n - 2, -1, -1):
            backward[t] = [
                _sum(move(t, a, b) + scores[t + 1][b] + backward[t + 1][b] for b in range(k)) for a in range(k)
            ]
        posterior = []
        for t in range(n):
            joint = [forward[t][s] + backward[t][s] for s in range(k)]
            total = _sum(joint)
            posterior.append([math.exp(j - total) for j in joint])
        return path, posterior


def _sum(values) -> float:
    """log(sum(exp(v))) without overflow."""
    values = list(values)
    top = max(values)
    return top + math.log(sum(math.exp(v - top) for v in values))
