# E17.9 German and English language packages: architecture

Story E17.9, decisions D1846 and D1852 (the owner's answers to the review of the specs, 2026-12-06), specs
`specs/server/language-packages.feature`. It follows the hyphenation patterns (D913, `claudia_server/hyphenation.py`): a
lock pins every source by URL and SHA-256, one command fetches it, the server reads a folder at start and leaves out,
and names, whatever is missing or damaged.

**Built so far (slice "a server reads the packages in its folder", 2026-12-06):** `packages/claudia-language` and
`claudia_server/languages.py` with `--languages` and the banner lines. The build, the thesaurus conversion, the route
for About and the licence test are the next slices. Where the build differs from the plan below:

* `Dictionary.forms` is `stems` (the dictionary words a word is formed from): that is what a Hunspell reader can
  answer; generating every form of a word is not needed by any glasses yet.
* Additions and the forbidden list are merged **on load** (D1846), not by the build: `dictionary/additions.dic` in
  `.dic` form, so an added word inflects with the base's flags; `dictionary/forbidden.txt` is checked before the base.
* `package.json` names no class per part: the parts are found by file name (`thesaurus.xml`, `frequencies.tsv`,
  `lists/`). A package with another kind of part (a dictionary splitter) brings that back when it is needed.
* The thesaurus is read at runtime with the standard library's expat parser, not with `wn`: `wn` keeps one database
  per process and needs an import step. `wn` stays the build's check that a WN-LMF file is valid.
* Every part was read at start, so a damaged file was named in the banner. Since D1855 a server checks a package at
  start and reads its dictionaries, thesaurus and frequencies on first use (see "the installers" below).
* `LanguageService.listing()` and `GET /api/languages` came with the About slice (below).

**Built in the slice "packages build from pinned sources" (2026-12-06):** `claudia_language/build.py`,
`languages.lock.json` and `data/<tag>/`.

* **Sources:** igerman98 20161207 as Debian builds it (`hunspell-de-de_20161207-16`, unmodified, GPL-2+): upstream
  ships only sources that need ispell tools to build. SCOWL 2026.02.25 `en_GB-ize` (Oxford spelling, the owner's choice of 2026-12-06) and
  `en_US`. wordfreq 3.2's `large_de` and `large_en` lists, with the licence section of its README as notice, which
  credits SUBTLEX as Marc Brysbaert's permission asks.
* **Measured** with the real data on this laptop: the build takes 4 s; German is 12 MB, English 5 MB. A server reads
  both in about 2.5 s and holds about 300 MB at peak; the frequency lists are most of it (634,502 German words, about
  100 MB in a dict). Checking 150 German words takes 23 ms; alternatives for one word about 0.7 s. If the memory
  matters, the frequency list can keep only what the rare-word gloss needs, or move to a sorted file read by bisection.
* **Not yet:** the Wiktionary-derived word lists (with E17.5, whose prose glasses use them;
  hand-written conjunctions and fillers until then), and the Docker image and installers building the packages (they
  wait for the owner's answer on which installer carries which package).

## Where the code lives

| Module | Holds | Depends on |
|---|---|---|
| `packages/claudia-language` (new shared package) | The interfaces (`Dictionary`, `Thesaurus`, `Splitter`, `Frequencies`, `WordLists`), `LanguagePackage` and `Notice`, the reader of a package folder, the default implementations | spylls, regex; nothing of Claudia but `claudia_core.language` (tags) |
| `claudia_language.build` | Reading `languages.lock.json`, fetching and checking the sources, merging the dictionary, converting OpenThesaurus to WN-LMF, writing the package folder and its notices | `claudia_file_writer` (`fetch_pinned`, as hyphenation uses) |
| `claudia_server/languages.py` | `LanguageService`: the installed packages, the start-up banner line, `GET /api/languages` (tags, names, notices for About) | `claudia-language`, `hyphenation.py` (D1852: the package names its hyphenation language, the server's patterns are used) |
| `web/app/components/AboutDialog.vue` | The "Data and licences" section, from `GET /api/languages` | — |

`claudia-language` is a shared package and not part of the server, so that the glasses (E17.3 and later), the detector
(E17.2) and the test bench can use packages without a running server, and so that the apps never import the server
(coding standards §3). Glasses run on the server; the apps never load a package.

## Types

```mermaid
classDiagram
    direction LR

    class LanguagePackage {
        +tag: str
        +name: str
        +version: str
        +variants: tuple~str~
        +dictionary(variant) Dictionary
        +thesaurus() Thesaurus
        +splitter() Splitter
        +frequencies() Frequencies
        +word_lists() WordLists
        +hyphenation_tag: str
        +notices: tuple~Notice~
        +from_folder(path)$ LanguagePackage
    }

    class Dictionary {
        <<interface>>
        +is_right(word) bool
        +alternatives(word, limit) list~str~
        +forms(word) list~str~
    }
    class Thesaurus {
        <<interface>>
        +senses(word) list~Sense~
    }
    class Sense {
        +id: str
        +gloss: str | None
        +words: tuple~str~
    }
    class Splitter {
        <<interface>>
        +version: str
        +split(text) list~Segment~
    }
    class Segment {
        +start: int
        +end: int
        +kind: word | number | other
    }
    class Frequencies {
        <<interface>>
        +zipf(word) float | None
    }
    class WordLists {
        <<interface>>
        +names() tuple~str~
        +words(name) frozenset~str~
    }
    class Notice {
        +source: str
        +url: str
        +licence: str
        +commercial_use: bool
        +text: str
    }

    class HunspellDictionary
    class WordNetThesaurus
    class UnicodeSplitter
    class WordfreqFrequencies
    class FolderWordLists

    Dictionary <|.. HunspellDictionary : spylls
    Thesaurus <|.. WordNetThesaurus : wn, WN-LMF
    Splitter <|.. UnicodeSplitter : UAX 29 via regex
    Frequencies <|.. WordfreqFrequencies : wordfreq list file
    WordLists <|.. FolderWordLists

    LanguagePackage --> Dictionary
    LanguagePackage --> Thesaurus
    LanguagePackage --> Splitter
    LanguagePackage --> Frequencies
    LanguagePackage --> WordLists
    LanguagePackage --> "1..*" Notice
    Thesaurus ..> Sense
    Splitter ..> Segment

    class LanguageService {
        +packages: dict~str, LanguagePackage~
        +left_out: dict~str, str~
        +package_for(tag) LanguagePackage | None
        +listing() dict
        +summary() str
        +from_folder(path, hyphenation)$ LanguageService
    }
    LanguageService --> "0..*" LanguagePackage
```

* **The interfaces are `typing.Protocol`s**, so a later reader (a native Hunspell, a dictionary splitter for a language
  without spaces) replaces a class without touching a caller. The default classes are private to `claudia-language`;
  `LanguagePackage.from_folder` picks them from the package's `package.json`.
* **Positions** in `Segment` are code points of the Python string (the one unit the word-boundaries research asked to
  agree on). The client gets positions from the server and never splits words itself.
* **`Dictionary.alternatives` is slow by nature** (spylls' suggestions); the glasses call it only when she opens a gloss
  (ticket 13). `is_right` is a lookup and must be fast enough for a whole paragraph on every pause: a target for the
  build task to measure, with a native reader behind the same interface as the fallback.
* **`LanguageService.package_for("en-GB")`** finds the `en` package and its `en-GB` dictionary; an unknown tag gives
  `None`, which every caller turns into "no language package for …" (D1852). A plain `en` gives the `en-GB` dictionary.

## A package folder

```
languages/
  de/
    package.json          tag, name, version, variants, hyphenation tag, the class of each part, lock hash it was built from
    dictionary/de-DE.dic  merged: igerman98 + additions − forbidden (written by the build)
    dictionary/de-DE.aff
    thesaurus.xml         WN-LMF (OpenThesaurus, converted)
    frequencies.tsv       word → Zipf frequency (from wordfreq)
    lists/*.txt           one word or phrase per line, with a header naming its source
    notices/*.json        one per source: name, URL, licence, commercial use allowed, the licence text
```

`package.json` has a `format` number, like the hyphenation lock, and a package of a format the server does not know is
left out and named. The additions and forbidden files and the hand-written lists are in the repo
(`packages/claudia-language/data/<tag>/`) under Claudia's licence; everything else comes from the lock.

## The build

`python -m claudia_language build OUT [--sources DIR]` reads `languages.lock.json`, fetches each source (or takes it
from `--sources`, as the tests and an offline build do), checks size and SHA-256, and writes `OUT/<tag>/`. A source that
does not match its pin fails the build for its language only. OpenThesaurus' text export is converted to WN-LMF by
`claudia_language.build.openthesaurus` (one synset per line of synonyms; levels and categories kept as notes); the build
then loads the result with `wn` once, so a package the server cannot read is never written.

`tests/test_language_sources.py` reads the lock and every built notice and fails on a source whose licence forbids
commercial use or that is one of the named lists (DeReWo, SUBTLEX-DE, Leipzig Wortschatz).

## Not in this story

The glasses and their contract (E17.6), the detector (E17.2), the update pipeline from corpus counts (E17.12), packages
installed by an administrator through a page (later; a folder now). Which installer carries which package was asked
in Taiga and answered with D1855: every installer brings German and English.

**Built in the slice "the thesauri" (2026-12-06):**

* **German:** OpenThesaurus' nightly text export, pinned when the package is built (D1853), converted by
  `_openthesaurus.py`: one synset per line, a lemma per term with its bracketed notes ("(ugs.)", "(etwas)") taken off,
  fragments ("Deputat...") and one-word groups left out, part of speech `u` (OpenThesaurus has none), no definitions.
  The build has `wn` load the result in a database of its own (it found a missing `ili` attribute on the first try).
  Today's export: 48,431 synsets, 3 MB gzipped; converting takes 2 s, `wn`'s check 11.5 s.
* **English:** Open English WordNet 2025 as published (`english-wordnet-2025.xml.gz`, CC BY 4.0), 11 MB gzipped.
* **Measured:** the whole build takes 9 s (German 15 MB, English 16 MB). A server reads both packages in about 4 s
  and holds about 450 MB at peak: the English thesaurus adds about 1.5 s and 100 MB, the frequency lists remain the
  largest part. Keeping only lemmas, synsets and definitions in memory is already what the reader does; the next step,
  if memory matters, is to load a language's thesaurus and frequencies on first use instead of at start.

**Built in the slice "Help ▸ About ▸ Data and licences" (2026-12-06):** `GET /api/languages`
(`claudia_server/languages.py`); a section that opens in `AboutDialog.vue`, read from the server the first time it
is opened (`web/app/lib/language-data.ts`), each language named by the browser in her own language (`Intl.DisplayNames`),
each source linked with its licence; `docs/third-party.md`, the libraries of the server and the web app with their
licences, made by `scripts/third_party.py` from the lock files and checked by `tests/test_third_party.py`. The Linux
client shows this dialog too and has none of its own (D1854). Checked in the browser, in English and German.

**Built in the slice "the installers carry the packages" (2026-12-06, D1855):** the Docker image builds the packages
in its Python stage into `/app/languages` and sets `CLAUDIA_LANGUAGES_DIR`; `packaging/debian/build-deb.sh` builds them
into `/opt/claudia/languages` and the launchers export the variable; the Windows workflow builds them into
`build/languages`, `build.py stage` copies `de` and `en` (not the downloads) to `{app}\languages`, `packaged.json` names
the folder for the client, which sets the variable, and the service gets `--languages`. Each workflow checks that the
installed server lists `de` and `en` at `/api/languages`. The server reads the packages `on_first_use`
(`claudia_language/_later.py`): measured on this laptop with the real packages, checking both at start takes 0.24 s
(reading them in full had taken about 14 s and 360 MB at peak), and the first German spelling question 0.4 s.

