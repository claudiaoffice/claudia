"""claudia-language: the language packages the writing tools read (E17.9, D1846, D1852).

A language is a folder the server's administrator installs; nothing in Claudia's code is specific to a language. Code
reaches a package only through its parts (:mod:`claudia_language.parts`): a dictionary per region, a thesaurus, a word
splitter, word frequencies and word lists, and the notice of every source its data comes from. Everything answers
offline. Which language each word of a text is in is the detectors' (E17.2, D1848): :func:`read_words` with one of
:func:`load_detectors`, compared on the test bench (``python -m claudia_language bench``).
"""

from ._version import __version__
from .detect import (
    NO_LANGUAGE,
    ClaudiaDetector,
    Detection,
    Detector,
    Stated,
    Weights,
    WordLanguage,
    builtin_detectors,
    load_detectors,
    read_words,
)
from .package import PACKAGE_FORMAT, LanguagePackage, Languages, PackageError, read_languages, read_package
from .parts import Dictionary, Frequencies, Letters, Notice, Segment, Sense, Splitter, Thesaurus, WordLists

__all__ = [
    "NO_LANGUAGE",
    "PACKAGE_FORMAT",
    "ClaudiaDetector",
    "Detection",
    "Detector",
    "Dictionary",
    "Frequencies",
    "LanguagePackage",
    "Languages",
    "Letters",
    "Notice",
    "PackageError",
    "Segment",
    "Sense",
    "Splitter",
    "Stated",
    "Thesaurus",
    "Weights",
    "WordLanguage",
    "WordLists",
    "__version__",
    "builtin_detectors",
    "load_detectors",
    "read_languages",
    "read_package",
    "read_words",
]
