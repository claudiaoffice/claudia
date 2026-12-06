"""The test bench of language detectors (E17.2, D1848, D1856): the same sentences for every detector, each word with its
right language, and how many each detector gets right.

    python -m claudia_language bench LANGUAGES [--detectors DIR] [--only NAME,...] [--sentences FILE ...] [--misses]

``LANGUAGES`` is a folder of language packages (what the server is given with ``--languages``). The detectors are
Claudia's own (:func:`~claudia_language.detect.builtin_detectors`) and those of the ``.py`` files in ``--detectors``,
so trying another algorithm is a file and one command. The sentences are ``bench/*.txt`` of this package unless
``--sentences`` names others. The exit status is 1 when ``claudia`` gets a word of ``e17-2-examples.txt`` wrong (or
cannot run), 0 otherwise: the CI job's check that the story's examples hold.

A sentence file has one sentence per line: the stated language (``-`` for none), a tab, and the words, each followed
by ``/`` and its right language (``/-`` for none). A part without a mark (a number) is not scored; the punctuation of
a part belongs to it, and every word the splitter finds in a part gets the part's mark.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from .detect import Detector, Stated, load_detectors, read_words
from .package import Languages, read_languages

__all__ = ["EXAMPLES", "Sentence", "Score", "main", "parse_sentences", "score"]

#: the file of E17.2's examples, which ``claudia`` must get all right
EXAMPLES = "e17-2-examples.txt"
_MARK = re.compile(r"/([a-z]{2,3}|-)$")


@dataclass(frozen=True)
class Sentence:
    """One line of a sentence file: the text, its stated language, and the right language of each marked part, as
    ``(start, end, language)`` in the text (``None``: no language)."""

    source: str
    text: str
    stated: str | None
    answers: tuple[tuple[int, int, str | None], ...]


@dataclass
class Score:
    """How one detector did on one file: words right out of words scored, and every miss as
    ``(sentence, word, right, given)``."""

    right: int = 0
    total: int = 0
    misses: list[tuple[str, str, str | None, str | None]] = field(default_factory=list)


def parse_sentences(lines: Iterable[str], source: str) -> list[Sentence]:
    """The sentences of a sentence file's lines; ``ValueError`` naming the line for one without a tab."""
    found = []
    for number, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        stated, tab, words = line.rstrip("\n").partition("\t")
        if not tab:
            raise ValueError(f"{source}: line {number} has no tab between the stated language and the words")
        parts: list[str] = []
        answers: list[tuple[int, int, str | None]] = []
        at = 0
        for token in words.split():
            mark = _MARK.search(token)
            part = token[: mark.start()] if mark else token
            if parts:
                at += 1
            if mark:
                answers.append((at, at + len(part), None if mark.group(1) == "-" else mark.group(1)))
            parts.append(part)
            at += len(part)
        found.append(Sentence(source, " ".join(parts), None if stated == "-" else stated, tuple(answers)))
    return found


def score(detector: Detector, sentences: Sequence[Sentence], languages: Languages) -> Score:
    """How ``detector`` does on ``sentences``: every word inside a marked part is scored against the part's mark."""
    result = Score()
    for sentence in sentences:
        detection = read_words(sentence.text, Stated(sentence.stated), languages, detector)
        for word in detection.words:
            right = next(((a, b, lang) for a, b, lang in sentence.answers if a <= word.start and word.end <= b), None)
            if right is None:
                continue
            result.total += 1
            if word.language == right[2]:
                result.right += 1
            else:
                given = sentence.text[word.start : word.end]
                result.misses.append((sentence.text, given, right[2], word.language))
    return result


def _sentence_files(named: Sequence[str] | None) -> list[tuple[str, list[str]]]:
    if named:
        return [(Path(p).name, Path(p).read_text(encoding="utf-8").splitlines()) for p in named]
    folder = resources.files("claudia_language").joinpath("bench")
    files = sorted((e for e in folder.iterdir() if e.name.endswith(".txt")), key=lambda e: e.name)
    return [(e.name, e.read_text(encoding="utf-8").splitlines()) for e in files]


def main(argv: list[str] | None = None, *, say: Callable[[str], None] = print) -> int:
    """``python -m claudia_language bench …``; the exit status (see the module's text)."""
    parser = argparse.ArgumentParser(prog="python -m claudia_language bench", description=__doc__.splitlines()[0])
    parser.add_argument("languages", help="a folder of language packages, as the server's --languages")
    parser.add_argument("--detectors", metavar="DIR", help="a folder of .py files with more detectors to score")
    parser.add_argument("--only", metavar="NAMES", help="score only these detectors, comma-separated")
    parser.add_argument("--sentences", metavar="FILE", nargs="+", help="sentence files instead of the bench's own")
    parser.add_argument("--misses", action="store_true", help="list every word a detector got wrong")
    args = parser.parse_args(argv)

    languages = read_languages(args.languages, on_first_use=True)
    if not languages.tags:
        say(f"no language packages in {args.languages}")
        return 1
    detectors, left_out = load_detectors(args.detectors)
    for name, why in left_out:
        say(f"left out: {name}: {why}")
    if args.only:
        wanted = [n.strip() for n in args.only.split(",") if n.strip()]
        unknown = [n for n in wanted if n not in detectors]
        if unknown:
            say(f"no detector named {', '.join(unknown)}; there are {', '.join(detectors)}")
            return 1
        detectors = {n: detectors[n] for n in wanted}
    files = [(name, parse_sentences(lines, name)) for name, lines in _sentence_files(args.sentences)]

    say(f"languages: {', '.join(languages.tags)} from {args.languages}")
    names = [name for name, _ in files]
    say("detector".ljust(20) + "".join(n.removesuffix(".txt").rjust(22) for n in names) + "all".rjust(16))
    failed = False
    for detector in detectors.values():
        scores = [score(detector, sentences, languages) for _, sentences in files]
        right, total = sum(s.right for s in scores), sum(s.total for s in scores)
        cells = "".join(f"{s.right}/{s.total} {100 * s.right / max(s.total, 1):5.1f}%".rjust(22) for s in scores)
        say(f"{detector.name} {detector.version}".ljust(20) + cells + f"{100 * right / max(total, 1):5.1f}%".rjust(16))
        if args.misses:
            for _, s in zip(names, scores, strict=True):
                for text, word, want, got in s.misses:
                    say(f"    {word!r}: {got or '-'}, not {want or '-'}  ({text})")
        if detector.name == "claudia" and EXAMPLES in names and scores[names.index(EXAMPLES)].misses:
            failed = True
    if failed:
        say(f"claudia gets a word of {EXAMPLES} wrong: E17.2's examples do not hold")
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
