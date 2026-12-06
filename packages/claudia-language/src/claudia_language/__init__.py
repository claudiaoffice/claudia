"""claudia-language: the language packages the writing tools read (E17.9, D1846, D1852).

A language is a folder the server's administrator installs; nothing in Claudia's code is specific to a language. Code
reaches a package only through its parts (:mod:`claudia_language.parts`): a dictionary per region, a thesaurus, a word
splitter, word frequencies and word lists, and the notice of every source its data comes from. Everything answers
offline.
"""

from ._version import __version__
from .package import PACKAGE_FORMAT, LanguagePackage, Languages, PackageError, read_languages, read_package
from .parts import Dictionary, Frequencies, Notice, Segment, Sense, Splitter, Thesaurus, WordLists

__all__ = [
    "PACKAGE_FORMAT",
    "Dictionary",
    "Frequencies",
    "LanguagePackage",
    "Languages",
    "Notice",
    "PackageError",
    "Segment",
    "Sense",
    "Splitter",
    "Thesaurus",
    "WordLists",
    "__version__",
    "read_languages",
    "read_package",
]
