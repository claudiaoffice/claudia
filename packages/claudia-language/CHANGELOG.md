# Changelog of claudia-language

Newest first. The format follows [Keep a Changelog](https://keepachangelog.com/); versions follow the versioning
policy (`docs/versioning.md`). While the major version is 0, a minor version may break the API.

## [Unreleased]

### Added
- The language detector (E17.2, D1848, D1856): `read_words(text, stated, languages, detector)` gives each word of a
  text a language and a confidence (`Detection`, `WordLanguage`, `Stated` with `NO_LANGUAGE`); every detector is held
  to the same rules there (one answer per word, none for a word stated as no language, none outside the installed
  packages). `ClaudiaDetector` (`claudia`) weighs script, dictionary and letter patterns, starts from the stated
  language and pays for switching language (Viterbi, forward-backward for the confidence); all its numbers are in
  `Weights`, so a variant to compare is a subclass. `stated`, `dictionary` and `letters` are simple detectors to
  measure it against (`builtin_detectors()`); `load_detectors(folder)` adds the classes of the `.py` files in a
  folder and names those left out.
- `python -m claudia_language bench LANGUAGES [--detectors DIR] [--only NAMES] [--sentences FILE…] [--misses]`: the
  test bench scores every detector on the same mixed-language sentences (`bench/*.txt`), and exits 1 when `claudia`
  gets a word of E17.2's examples wrong.
- A package's letter patterns (`letters.tsv`, counted by the build from its dictionaries' words) and its scripts
  (`package.json`'s `scripts`, `Latn` when not given): `LanguagePackage.letters` and `.scripts`, the part `Letters`.
- The German additions take "na" ("Na dann"), which igerman98 lacks.
- `read_package(folder, on_first_use=True)` and `read_languages(folder, on_first_use=True)` (D1855): the package is
  checked now (its description, notices and that its dictionary files are there) and its dictionaries, thesaurus and
  frequencies are read the first time each is asked, once, also from two threads at once. A file that turns out
  damaged raises `PackageError`, naming it, on that question and every one after it. Without the option every part is
  read at once, as before.
- `python -m claudia_language build OUT [--sources DIR] [--offline]` (`claudia_language.build`): builds the German and
  English packages from `languages.lock.json` (igerman98 as built by Debian, SCOWL 2026.02.25 en_GB-ize and en_US,
  wordfreq 3.2's lists), each source fetched over https and checked by its SHA-256, with Claudia's own data from
  `data/<tag>/` and a notice for every source. A language whose sources are not the pinned ones is not built.
- The thesauri: OpenThesaurus' export converted to WN-LMF (notes in brackets taken off, fragments and groups of one
  word left out) and checked by loading it with `wn`; Open English WordNet 2025 as published. A package keeps its
  thesaurus gzipped (`thesaurus.xml.gz`; a plain `thesaurus.xml` is read too).
- A lock source may be pinned when the package is built (`"pin": "at-build"`, D1853): fetched afresh by every build
  that may go online, at most `max_size` bytes, its SHA-256 written into `package.json` and the notice; `--offline`
  (and `build(refresh=False)`) use the copy kept from the last build. OpenThesaurus is the one such source.
- `Languages.missing(tag)`: what to answer about a text whose language the server has no package for ("no language
  package for en"), never an error.
- No data that forbids commercial use is built into a package (D1846): the build refuses a source whose credit says
  so, whose licence names a non-commercial, academic or educational-only term, or which is DeReWo, DeReKo, SUBTLEX or
  the Leipzig Wortschatz; a lock whose package part has no credit is not read. `tests/test_language_sources.py`
  checks the packaged lock.
- `claudia_language.testing.write_sources` and `source_lock`: small sources in the real formats, for offline tests.

### Changed
- `Dictionary.alternatives` no longer offers the word itself or a part of a compound (`Adress-`).

## [0.1.0] - 2026-12-06

The language packages the writing tools read (E17.9, D1846, D1852).

### Added
- `read_languages(folder)` and `Languages`: the packages in the subfolders of a folder, and those left out with the
  reason; `package_for(tag)` and `dictionary_for(tag)` find the package and the regional dictionary for a text's
  language (plain `en` is `en-GB`, a region without its own dictionary takes the language's first).
- `read_package(folder)`, `LanguagePackage` and `PackageError`: one package (`package.json`, Hunspell dictionaries
  with Claudia's additions merged in on load and a forbidden list, a WN-LMF thesaurus, a Zipf frequency list, word
  lists and the notice of every source), every part read at once so a damaged file is found at start.
- The parts code reaches a package through: `Dictionary` (`is_right`, `alternatives`, `stems`), `Thesaurus`
  (`senses`, with `Sense`), `Splitter` (`split`, with `Segment`; the Unicode word rules), `Frequencies` (`zipf`),
  `WordLists` (`names`, `words`), and `Notice`.
- `claudia_language.testing`: small German and English packages for tests.
