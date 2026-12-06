# E17.2 Language detector: architecture

Story E17.2, decisions D1843, D1848 and D1856 (the owner's answers before the specs, 2026-12-06), specs
`specs/server/language-detector.feature`. It stands on E17.9's packages (`claudia-language`): the detector reads a
language through the package's parts and nothing else (D1846).

**Built so far (2026-12-06; slices 1 to 3):** `detect.py` (with the types in `_detection.py` and the shared evidence in
`_evidence.py`), `_viterbi.py`, `_baselines.py`, `_letters.py`, `letters.tsv` and `scripts` in the build, `bench.py`
with `bench/e17-2-examples.txt`, `mixed.txt` and `single-words.txt`, and CI's job "Language detector bench". Where the
build differs from the plan below:

* Three simple detectors came with the first (`stated`, `dictionary`, `letters`), so the bench always shows what
  `claudia` adds over each kind of evidence alone; the owner asked for approaches to be easy to switch and compare.
  A variant of `claudia` is a subclass that sets `name`, `version` and `weights` (one line in a detectors file).
* `Weights.absent` (−3): a word the stated language's dictionary lacks while another installed dictionary has it.
  Without it one English word inside a German sentence with no punctuation around it ("meine neue car ist") stayed
  German: two switches cost more than the dictionary gave.
* The German additions take "na": igerman98 lacks it, and "Na dann" was English (sodium).
* Measured on the real packages (this laptop): the build makes `letters.tsv` of 58 KB (German) and 46 KB (English) in
  the same 9 s; a sentence takes 1–2 ms once the dictionaries are read (the first question reads them, about 0.6 s).
  The bench, 175 words: `claudia` 100%, `dictionary` 98.0%, `stated` 78.6%, `letters` 75.0%; `claudia` without letter
  patterns 97.5%.

**Built in slice 4 (2026-12-06):** `LanguageService.read_words(text, stated)`, `WritingSettings.detector` in the server
settings (`writing` in the settings file and the public settings), the detectors of `STATE_DIR/detectors` loaded at
start, and the banner line "language detectors: claudia (in use), …" with every file left out. As planned; the
settings are read through a getter, as the font settings are, so the admin page's change (slice 5) applies to the
next text read.

**Built in slice 5 (2026-12-06):** `PUT /api/admin/settings/writing` and the settings view's `detectors`
(`admin_api.py`), `AdminWriting.vue` as Server settings ▸ Writing tools (a radio group of the detectors with their
versions, the files left out, who changed it), its German words. Checked in the browser on a server with the real
packages, three detector variants and a broken file: the list, Apply, "Last changed by", and the choice kept in the
settings file and after a reload. The route is `/api/admin/settings/writing`, not `/api/admin/writing` as planned, next
to the other settings.

## Where the code lives

| Where | What | Uses |
|---|---|---|
| `claudia_language/detect.py` | the public types (`Stated`, `WordLanguage`, `Detection`), the `Detector` protocol, `read_words()` (split, then detect), `load_detectors(folder)` | `parts.py`, `package.py` |
| `claudia_language/_viterbi.py` | `ClaudiaDetector`, the first detector (name `claudia`) | `_letters.py`, the packages' dictionaries |
| `claudia_language/_letters.py` | `LetterModel`: letter-triple log odds of one language, read from `letters.tsv`; `count_letters(words)` for the build | — |
| `claudia_language/build.py` | writes `letters.tsv` into every package from its dictionary's words | `_letters.py` |
| `claudia_language/bench.py`, `bench/*.txt` | the test bench: `python -m claudia_language bench DIR [--detectors DIR]` | `detect.py` |
| `claudia_server/languages.py` | `LanguageService.read_words(text, stated)`: the chosen detector, read from the settings at every call; the banner lines of the detectors | `claudia-language`, `server_settings.py` |
| `claudia_server/server_settings.py` | `LanguageSettings.detector` (default `claudia`) | — |
| `claudia_server/admin_api.py` | `GET/PUT /api/admin/writing`: the detectors the server has and the one in use | `languages.py` |
| `web/app/components/AdminWriting.vue` | Server settings ▸ Writing tools: a list of the detectors, Apply, who changed it | `adminApi` |
| `.github/workflows/ci.yml` | job "Language detector bench": builds the packages (sources cached), runs the bench | — |

## Types

```python
NO_LANGUAGE = "zxx"   # stated: never checked (D1843); differs from None, "not stated"

@dataclass(frozen=True)
class Stated:
    """What a person stated a stretch of text is written in (D1843): the base for all of it, and the more specific
    statements over parts of it (a paragraph's, a few words'; E17.7). ``None`` is "not stated"."""
    base: str | None
    spans: tuple[tuple[int, int, str], ...] = ()      # (start, end, tag or NO_LANGUAGE), most specific last
    def at(self, start: int, end: int) -> str | None   # the most specific statement over a word

@dataclass(frozen=True)
class WordLanguage:
    start: int; end: int          # code points of the text, as Segment (E17.9)
    language: str | None          # a package's tag ("de", "en"); None: no language (stated, or none fits)
    confidence: float             # 0..1, how sure the detector is of `language`

@dataclass(frozen=True)
class Detection:
    words: tuple[WordLanguage, ...]     # one per word segment, in order; numbers and "other" are not here
    detector: str                       # name and version, e.g. "claudia 1"
    missing: tuple[str, ...]            # stated languages the server has no package for ("en")

class Detector(Protocol):
    name: str
    version: str
    def detect(self, text: str, words: Sequence[Segment], stated: Stated, languages: Languages) -> list[WordLanguage]

def read_words(text: str, stated: Stated, languages: Languages, detector: Detector) -> Detection
```

`read_words` splits the text with the splitter of the stated base language's package (the Unicode rules when it has
none), hands the word segments to the detector, and fixes what no detector may change: a word stated as
`NO_LANGUAGE` has no language, and a word is never given a language the server has no package for. The result is a
value; nothing is kept, nothing reaches the document (D1843).

## The first detector (`claudia`)

A hidden Markov model over the words of one stretch, one state per installed language plus *unknown*:

* **Emission** of a word for a language, as log odds added up:
  * **script**: the share of the word's letters in a script the language's package writes (`package.json` gains
    `"scripts": ["Latn"]`; a package without it is taken as Latin). A word of no installed script scores high for
    *unknown* (Москва). High weight, never a hard rule: a Latin word in a Cyrillic stretch can still be English.
  * **dictionary**: the word is right in the language (`Dictionary.is_right`, any of its regional dictionaries): a
    strong bonus; capitalisation is checked as the dictionary does, so German nouns count.
  * **letters**: the mean log odds of the word's letter triples (with word-boundary marks) under the language's
    `LetterModel`, against a uniform background. This is what places a misspelled word ("Adress", "adress"): it is
    right nowhere, but its letters lean.
* **Start odds** from the stated language over each word (`Stated.at`): a bonus for the stated language, none for
  the others; a word with nothing stated has none.
* **Transitions**: a fixed penalty for switching language between two neighbouring words, smaller across a sentence
  end or a quotation mark. This keeps "Hand" and "also" in the stated language and lets "bye und take care" switch.
* **Decoding**: Viterbi gives each word its language; forward-backward gives the posterior of that language as the
  confidence. Ties go to the stated language. The weights are constants in `_viterbi.py`, tuned on the test bench;
  `version` rises when they change, so a glasses' cache keyed by it is never stale.

Cost: linear in words × languages² (two or three languages); a paragraph of 150 words takes a few milliseconds plus
the dictionary look-ups, which E17.9 measured at 23 ms for 150 German words.

## Letter patterns in the package (D1856)

`letters.tsv` holds, per letter triple of the language, its log probability, counted at build time from the words of
the package's dictionaries (the `.dic` stems with the additions, lower-cased, with `^` and `$` as word ends),
add-one smoothed, the rarest triples dropped so the file stays under about 300 KB. It is an optional part: a package
built before is read as before, and the detector scores its words without letters. The package `version` changes;
the format stays 1.

## Other detectors (D1848, D1856)

`load_detectors(folder)` imports each `*.py` in `STATE_DIR/detectors` (sorted, hidden files skipped) under a module
name of its own and takes every class in it that has `name`, `version` and `detect` and can be made without
arguments. A file that raises on import, or a name already taken, is left out with the reason. The built-in
`claudia` is always there. The code runs in the server process with the server's rights: whoever controls the
server's folder controls its detectors (D38). Loaded at start; a new file needs a restart.

## The switch (D1856)

`LanguageSettings.detector` in the server settings, `claudia` by default. `LanguageService` looks it up at every
`read_words`, so a change applies to the next text read, with no restart; a name the server no longer has (a file
removed) falls back to `claudia` and the banner says so. The admin page lists `name` and `version` of every detector
and who changed the setting when, like the Security section.

## The test bench (D1856)

`packages/claudia-language/bench/*.txt`: one sentence per line, each word followed by its right language, e.g.

```
de	meine/de neue/de Adress/de ist/de in/de Berlin/de
de	„Na/de dann“,/de meinte/de Klaus,/de „bye/en und/de take/en care.“/en
```

(the first field is the stated base; a word's punctuation is not part of it). `python -m claudia_language bench DIR`
reads the packages in `DIR`, runs every detector (the built-in and those of `--detectors`), and prints per detector
right / total words and per file. It exits non-zero when `claudia` misses a word of `bench/e17-2-examples.txt`, the
story's examples. CI's job builds the packages with `build/language-sources` cached by the lock's hash, so a pull
request costs about a minute.

## Slices

1. **Types and the first detector on test packages:** `detect.py`, `_viterbi.py`, `_letters.py` (letters counted
   from the test packages' dictionaries in memory); the scenarios that need no real data.
2. **Letters in the build:** `letters.tsv` and `scripts` in `package.json`; the build test.
3. **The test bench and its CI job:** the examples on the real packages; tune the weights until they all pass.
4. **The server:** `LanguageService.read_words`, the detectors folder and its banner, `LanguageSettings.detector`.
5. **Server settings ▸ Writing tools:** the admin route and page; the switch scenario.

## Not in this story

The glasses that read the detection (E17.3 and later, through E17.6's contract); stating a paragraph's or a few
words' language (E17.7: `Stated` takes them already); the paragraph gloss "This paragraph seems to be English"
(E17.3); a language written without spaces (a package's own splitter, D1846).
