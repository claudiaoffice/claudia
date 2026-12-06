"""Which language each word of a text is in (E17.2, D1843, D1848, D1856).

A detector takes the words of a stretch of text and what a person stated it is written in, and gives each word a
language (the tag of an installed package, or ``None``) and a confidence. :func:`read_words` splits the text, asks a
detector, and holds every detector to the same rules: a word stated as "no language" gets none, and no word gets a
language the server has no package for. The result is a value: nothing is kept, and nothing reaches the document.

Detectors are made to be compared (D1848). Claudia's own are :func:`builtin_detectors`: ``claudia``, the first
detector (``_viterbi.py``), and three simple ones to measure it against (``stated``, ``dictionary``, ``letters``).
Another is a class in a ``.py`` file of a folder (:func:`load_detectors`): anything with ``name``, ``version`` and
``detect`` that can be made without arguments. A variant of ``claudia`` with other weights is three lines::

    from claudia_language.detect import ClaudiaDetector, Weights

    class Sticky(ClaudiaDetector):
        name, version, weights = "claudia-sticky", "1", Weights(switch=-6.0)

The test bench (``python -m claudia_language bench``) scores every detector it is given on the same sentences.
"""

from __future__ import annotations

import importlib.util
import inspect
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol, cast, runtime_checkable

from ._baselines import DictionaryDetector, LettersDetector, StatedDetector
from ._detection import NO_LANGUAGE, Detection, Stated, WordLanguage, primary
from ._plain import UnicodeSplitter
from ._viterbi import ClaudiaDetector, Weights
from .package import Languages
from .parts import Segment

__all__ = [
    "NO_LANGUAGE",
    "ClaudiaDetector",
    "Detection",
    "Detector",
    "Stated",
    "Weights",
    "WordLanguage",
    "builtin_detectors",
    "load_detectors",
    "read_words",
]


@runtime_checkable
class Detector(Protocol):
    """Gives each word a language and a confidence (D1848). ``words`` are the word segments of ``text``;
    ``languages`` the server's packages, the only languages to answer with. One answer per word, in order."""

    name: str
    #: rises whenever the same text may get another answer
    version: str

    def detect(
        self, text: str, words: Sequence[Segment], stated: Stated, languages: Languages
    ) -> Sequence[WordLanguage]:
        """The language and confidence of each of ``words`` (segments of ``text``), in order."""
        ...


def read_words(text: str, stated: Stated, languages: Languages, detector: Detector) -> Detection:
    """Split ``text`` into words with the splitter of its stated language's package (the Unicode word rules when it
    has none) and give each its language with ``detector``."""
    package = languages.package_for(stated.base) if stated.base and stated.base != NO_LANGUAGE else None
    splitter = package.splitter if package else UnicodeSplitter()
    words = [s for s in splitter.split(text) if s.kind == "word"]
    answers = list(detector.detect(text, words, stated, languages))
    if [(a.start, a.end) for a in answers] != [(w.start, w.end) for w in words]:
        raise ValueError(f"detector {detector.name!r} did not answer once per word, in order")
    installed = set(languages.tags)
    kept = []
    for answer in answers:
        if stated.at(answer.start, answer.end) == NO_LANGUAGE:
            kept.append(WordLanguage(answer.start, answer.end, None, 1.0))
        elif answer.language is not None and answer.language not in installed:
            kept.append(WordLanguage(answer.start, answer.end, None, 0.0))
        else:
            kept.append(answer)
    missing = tuple(t for t in dict.fromkeys(primary(s) for s in stated.tags()) if t and t not in installed)
    return Detection(tuple(kept), f"{detector.name} {detector.version}", missing)


def builtin_detectors() -> dict[str, Detector]:
    """Claudia's own detectors by name: ``claudia`` first, then the simple ones it is measured against."""
    made: list[Detector] = [ClaudiaDetector(), StatedDetector(), DictionaryDetector(), LettersDetector()]
    return {d.name: d for d in made}


def _detectors_in(path: Path) -> list[Detector]:
    name = f"claudia_detectors.{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:  # pragma: no cover - a .py file always has a loader
        raise ImportError("not a Python module")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    found: list[Detector] = []
    for _, cls in inspect.getmembers(module, inspect.isclass):
        if cls.__module__ == name and all(hasattr(cls, a) for a in ("name", "version", "detect")):
            found.append(cast("Detector", cls()))
    if not found:
        raise ImportError("it defines no detector (a class with name, version and detect)")
    return found


def load_detectors(folder: str | Path | None) -> tuple[dict[str, Detector], tuple[tuple[str, str], ...]]:
    """The built-in detectors and those of the ``.py`` files in ``folder`` (D1856), by name; and every file left
    out, with why. The files run with the rights of whoever loads them: whoever controls the folder controls its
    detectors (D38)."""
    detectors = builtin_detectors()
    left_out: list[tuple[str, str]] = []
    root = Path(folder) if folder else None
    for path in sorted(root.glob("*.py")) if root and root.is_dir() else []:
        if path.name.startswith((".", "_")):
            continue
        try:
            found = _detectors_in(path)
        except Exception as error:  # a detector file is outside code; it is left out, not the server
            left_out.append((path.name, f"{type(error).__name__}: {error}"))
            continue
        for detector in found:
            if detector.name in detectors:
                left_out.append((path.name, f"the name {detector.name!r} is taken already"))
            else:
                detectors[detector.name] = detector
    return detectors, tuple(left_out)
