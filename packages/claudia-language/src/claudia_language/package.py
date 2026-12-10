"""A language package and the folder of them a server has (D1846, D1852).

A package is a folder named by its language tag::

    de/
      package.json         format, tag, name, version, its dictionaries, the hyphenation language of each
      dictionary/de-DE.aff the base of each dictionary (igerman98, SCOWL), in Hunspell format
      dictionary/de-DE.dic
      dictionary/additions.dic   Claudia's additions in .dic form, merged into every dictionary on load (optional)
      dictionary/forbidden.txt   words never right, one per line (optional)
      thesaurus.xml.gz     WN-LMF, gzipped (or thesaurus.xml; optional)
      frequencies.tsv      word<TAB>Zipf frequency (optional)
      lists/<name>.txt     word lists, one entry per line (optional)
      letters.tsv          the letter triples of the dictionary's words and their counts (optional, D1856)
      notices/<source>.json  one per source: source, url, licence, commercial_use, text

A package that cannot be read is left out with the reason, and the others are used: a server never fails to start
because of its language data. By default every part is read when the package is read, so a damaged file is found
there and then (the build reads a package back this way). A server reads them ``on_first_use`` (D1855): at start it
checks only the description, the notices and that the dictionary files are there, and reads the dictionary, the
thesaurus and the frequencies the first time each is asked, so a server a desktop app starts does not wait seconds
for them, nor hold them when nobody writes. A damaged file is then found on that first question, which raises
:class:`PackageError` naming it.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from claudia_core.language import LanguageError, normalize_language

from ._hunspell import HunspellDictionary
from ._later import DictionaryOnFirstUse, FrequenciesOnFirstUse, OnFirstUse, ThesaurusOnFirstUse
from ._letters import LETTERS_FILE, LetterModel
from ._plain import FolderWordLists, NoFrequencies, NoThesaurus, UnicodeSplitter, ZipfFrequencies, _entries
from ._wordnet import WordNetThesaurus
from .parts import Dictionary, Frequencies, Letters, Notice, Splitter, Thesaurus, WordLists

__all__ = ["PACKAGE_FORMAT", "LanguagePackage", "Languages", "PackageError", "read_languages", "read_package"]

#: The format of ``package.json`` this version reads; it rises when a field changes meaning or goes away.
PACKAGE_FORMAT = 1


class PackageError(ValueError):
    """A folder that is not a language package this version can read; the message says why. ``passing`` when the
    reason may pass (the disk, not the file: an ``OSError``), so that a part read on first use is read again on the
    next question instead of keeping the error (PERF-30)."""

    def __init__(self, message: str, *, passing: bool = False):
        super().__init__(message)
        self.passing = passing


@dataclass(frozen=True, eq=False)
class LanguagePackage:
    """One installed language: what it is, and the parts code reaches it through."""

    tag: str
    name: str
    version: str
    #: the regional dictionaries by tag; the first is used for a text whose region is not known (en is en-GB, D1852)
    dictionaries: dict[str, Dictionary]
    #: the hyphenation language of each dictionary; the server's patterns are used, a package carries none (D1852)
    hyphenation: dict[str, str]
    thesaurus: Thesaurus
    splitter: Splitter
    frequencies: Frequencies
    word_lists: WordLists
    notices: tuple[Notice, ...]
    folder: Path = field(repr=False)
    #: the scripts the language is written in, as ISO 15924 codes (``Latn``); ``package.json``'s ``scripts``
    scripts: tuple[str, ...] = ("Latn",)
    #: the letter patterns of its words (``letters.tsv``), or ``None`` for a package built without them (D1856)
    letters: Letters | None = None

    def dictionary(self, tag: str | None = None) -> Dictionary:
        """The dictionary for ``tag`` (``en-GB``); the package's first one for its plain tag, or a region it has no
        dictionary of."""
        if tag is not None:
            wanted = normalize_language(tag)
            for variant, dictionary in self.dictionaries.items():
                if variant == wanted:
                    return dictionary
        return next(iter(self.dictionaries.values()))


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PackageError(f"{path.name} is missing") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise PackageError(f"{path.name} is not JSON: {error}") from None
    if not isinstance(data, dict):
        raise PackageError(f"{path.name} is not a JSON object")
    return data


def _text(data: dict, key: str, where: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise PackageError(f"{where}: {key!r} is missing or not text")
    return value.strip()


def _tag(value: str, where: str) -> str:
    try:
        return normalize_language(value)
    except LanguageError as error:
        raise PackageError(f"{where}: {error}") from None


def _notices(folder: Path) -> tuple[Notice, ...]:
    paths = sorted(folder.glob("*.json")) if folder.is_dir() else []
    if not paths:
        raise PackageError("notices/ is empty: every source of a package needs its notice")
    notices = []
    for path in paths:
        data = _json(path)
        where = f"notices/{path.name}"
        commercial = data.get("commercial_use")
        if not isinstance(commercial, bool):
            raise PackageError(f"{where}: 'commercial_use' must be true or false")
        text = data.get("text", "")
        notices.append(
            Notice(
                _text(data, "source", where),
                _text(data, "url", where),
                _text(data, "licence", where),
                commercial,
                text if isinstance(text, str) else "",
            )
        )
    return tuple(notices)


def _part[T](what: str, read: type[T] | object, *args: object) -> T:
    """Read one part, naming it in the error of a damaged file."""
    try:
        return read(*args)  # type: ignore[operator]
    except Exception as error:  # a parser of outside data may raise anything; the package is left out, not the server
        raise PackageError(
            f"{what} could not be read: {error or type(error).__name__}", passing=isinstance(error, OSError)
        ) from None


def _optional_lines(path: Path) -> list[str]:
    """The entries of a list a package may leave out."""
    return _part(f"dictionary/{path.name}", _entries, path) if path.is_file() else []


def _read_part[P](on_first_use: bool, later: Callable[[OnFirstUse], P], what: str, read: object, *args: object) -> P:
    """The part read now, or ``later`` around one read on the first question."""

    def now() -> P:
        return _part(what, read, *args)

    return later(OnFirstUse(now)) if on_first_use else now()


def read_package(folder: str | Path, *, on_first_use: bool = False) -> LanguagePackage:
    """The package in ``folder``; :class:`PackageError` if it cannot be used. With ``on_first_use`` its dictionary,
    thesaurus and frequencies are read the first time they are asked (D1855)."""
    root = Path(folder)
    meta = _json(root / "package.json")
    if meta.get("format") != PACKAGE_FORMAT:
        raise PackageError(f"package format {meta.get('format')!r} is not known (this version reads {PACKAGE_FORMAT})")
    tag = _tag(_text(meta, "tag", "package.json"), "package.json")
    if tag != root.name:
        raise PackageError(f"package.json says {tag!r}, but the folder is {root.name!r}")
    variants = meta.get("dictionaries")
    if not isinstance(variants, list) or not variants:
        raise PackageError("package.json: 'dictionaries' must name at least one dictionary, like [\"de-DE\"]")
    hyphenation = meta.get("hyphenation", {})
    if not isinstance(hyphenation, dict):
        raise PackageError("package.json: 'hyphenation' must map each dictionary to a hyphenation language")

    notices = _notices(root / "notices")
    words = root / "dictionary"
    additions = _optional_lines(words / "additions.dic")
    forbidden = frozenset(_optional_lines(words / "forbidden.txt"))
    dictionaries: dict[str, Dictionary] = {}
    for raw in variants:
        variant = _tag(str(raw), "package.json, dictionaries")
        if variant.split("-")[0] != tag:
            raise PackageError(f"package.json: dictionary {variant!r} is not of the language {tag!r}")
        for suffix in (".aff", ".dic"):
            if not (words / f"{variant}{suffix}").is_file():
                raise PackageError(f"dictionary/{variant}{suffix} is missing")
        dictionaries[variant] = _read_part(
            on_first_use,
            DictionaryOnFirstUse,
            f"dictionary/{variant}",
            HunspellDictionary,
            words / variant,
            additions,
            forbidden,
        )
    hyphenation_tags = {
        _tag(str(k), "package.json, hyphenation"): _tag(str(v), "package.json, hyphenation")
        for k, v in hyphenation.items()
    }

    thesaurus_path = next(
        (root / name for name in ("thesaurus.xml.gz", "thesaurus.xml") if (root / name).is_file()),
        root / "thesaurus.xml",
    )
    frequencies_path = root / "frequencies.tsv"
    thesaurus: Thesaurus = NoThesaurus()
    if thesaurus_path.is_file():
        thesaurus = _read_part(on_first_use, ThesaurusOnFirstUse, thesaurus_path.name, WordNetThesaurus, thesaurus_path)
    frequencies: Frequencies = NoFrequencies()
    if frequencies_path.is_file():
        frequencies = _read_part(
            on_first_use, FrequenciesOnFirstUse, "frequencies.tsv", ZipfFrequencies, frequencies_path
        )
    scripts = meta.get("scripts", ["Latn"])
    if not isinstance(scripts, list) or not scripts or not all(isinstance(s, str) and s for s in scripts):
        raise PackageError("package.json: 'scripts' must name the scripts it is written in, like [\"Latn\"]")
    letters_path = root / LETTERS_FILE
    letters = _part(LETTERS_FILE, LetterModel.read, letters_path) if letters_path.is_file() else None
    return LanguagePackage(
        tag=tag,
        name=_text(meta, "name", "package.json"),
        version=_text(meta, "version", "package.json"),
        dictionaries=dictionaries,
        hyphenation=hyphenation_tags,
        thesaurus=thesaurus,
        splitter=UnicodeSplitter(),
        frequencies=frequencies,
        word_lists=_part("lists/", FolderWordLists, root / "lists"),
        notices=notices,
        folder=root,
        scripts=tuple(scripts),
        letters=letters,
    )


@dataclass(frozen=True)
class Languages:
    """The language packages of a server: those it uses, and those it left out with the reason."""

    packages: tuple[LanguagePackage, ...] = ()
    #: (folder name, why it was left out)
    left_out: tuple[tuple[str, str], ...] = ()

    def package_for(self, tag: str) -> LanguagePackage | None:
        """The package for a text in ``tag`` (``de``, ``en-GB``, ``de-AT``), or ``None`` when the server has none."""
        try:
            language = normalize_language(tag).split("-")[0]
        except LanguageError:
            return None
        return next((package for package in self.packages if package.tag == language), None)

    def dictionary_for(self, tag: str) -> Dictionary | None:
        """The dictionary for a text in ``tag``, or ``None`` when the server has no package for its language."""
        package = self.package_for(tag)
        return package.dictionary(tag) if package is not None else None

    def missing(self, tag: str) -> str | None:
        """What to answer a question about a text in ``tag`` when the server has no package for its language
        ("no language package for en"); ``None`` when it has one. Never an error: a missing language is a fact."""
        if self.package_for(tag) is not None:
            return None
        try:
            language = normalize_language(tag).split("-")[0]
        except LanguageError:
            return f"{tag!r} is not a language tag"
        return f"no language package for {language}"

    @property
    def tags(self) -> tuple[str, ...]:
        """The languages the server has, in the order of their folders."""
        return tuple(package.tag for package in self.packages)


def read_languages(folder: str | Path, *, on_first_use: bool = False) -> Languages:
    """Every package in the subfolders of ``folder``; a folder that does not exist has none. ``on_first_use`` as for
    :func:`read_package`."""
    root = Path(folder)
    if not root.is_dir():
        return Languages()
    packages: list[LanguagePackage] = []
    left_out: list[tuple[str, str]] = []
    for sub in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
        try:
            packages.append(read_package(sub, on_first_use=on_first_use))
        except PackageError as error:
            left_out.append((sub.name, str(error)))
    return Languages(tuple(packages), tuple(left_out))
