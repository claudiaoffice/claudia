# Research 02: Language detection libraries

Ticket: [02 Language detection libraries](../issues/02-language-detection-libraries.md) · Map: [E17 Writing tools](../map.md)
Researched: 2026-12-01 · Story: E17.2 (language detector)

Question in short: which libraries can say what language a single word or a short text is in (German and English
first, more later, including scripts without spaces), and what E17.2's idea (dictionary lookup plus a classifier of
the surrounding words) needs beyond an off-the-shelf detector.

Context from the repo: the root `LICENSE` is GPL v3, and every Python package in the repo declares
`requires-python = ">=3.14"`. So "fits the licence" below means "can be combined with GPL v3", and "fits the server"
means "installs on CPython 3.14".

## Comparison

| Candidate | Licence (GPL v3 fit) | Runs as | Size on disk / memory | Languages | Short input (1 word) | Confidence per call | Maintained |
|---|---|---|---|---|---|---|---|
| lingua-py 2.x | Apache 2.0 (fits v3) | Rust core, Python wheel, 3.12-3.14 | wheel about 170 MB, all models inside; "a few dozen MB" RAM | 75 | German single words 74.2 % (own benchmark) | yes, per language, sums to 1 | yes, 2.2.0 March 2026 |
| fastText + lid.176 | code MIT; model CC BY-SA 3.0 (see notes) | C++ with Python binding | 126 MB (`.bin`) or 917 kB (`.ftz`) | 176 | not published by the authors | yes, top-k with probability | repo archived March 2024 |
| fastText + GlotLID | "apache-2.0-plus-notices" | same as fastText | 1.4-1.7 GB per model file | about 2,000+ | not analysed in the paper | yes, top-k | active research model |
| fastText + NLLB LID (lid218e) | CC BY-NC 4.0 (does not fit) | same as fastText | not stated | 217 | not stated | yes | n/a |
| CLD3 (gcld3 / pycld3) | Apache 2.0 (fits v3) | C++ with protobuf | not stated (model ships in the package) | about 101 (107 codes) | not published | probability, is_reliable, proportion | archived June 2024; last PyPI wheels 2020-21, Python up to 3.9 |
| CLD2 (pycld2) | Apache 2.0 (fits v3) | C++ extension | not stated | 165+ | gives up on short text unless `bestEffort` | percent and score per language, byte spans | bindings 0.42, March 2025, wheels to 3.13 |
| langdetect | Apache 2.0 per PyPI (fits v3) | pure Python | not stated | 55 | unstable on short text, non-deterministic unless seeded | yes, top languages with probability | last release May 2021 |
| langid.py | BSD (fits v2 and v3) | pure Python + numpy | not stated | 97 | not published | normalised 0-1, or raw score | last release April 2016 |
| simplemma detector | not verified | pure Python | dictionaries in package | its lemmatiser languages | counts known words only | share of known tokens per language | see notes |
| ICU | Unicode licence | C/C++ (PyICU) | n/a | n/a | no language identifier | n/a | yes |
| Plain dictionary lookup (Hunspell files, spylls) | per dictionary; spylls MPL 2.0 or MIT (page unclear) | pure Python | per dictionary | any with a Hunspell dictionary | exact: word is or is not in the list | none built in | spylls last release Jan 2022 |

## Per candidate

### lingua-py
- Apache 2.0; since 2.0 a Python binding to a Rust core; the pure-Python 1.x line lives on in a separate branch
  ([GitHub](https://github.com/pemistahl/lingua-py)).
- 75 languages; latest 2.2.0 (9 March 2026), needs Python 3.12 or later, classifiers include 3.14; each wheel is
  about 170 MB ([PyPI](https://pypi.org/project/lingua-language-detector)).
- Built for short text: uses n-grams of length 1 to 5 plus a rule-based filter, because trigram-only detectors
  get too few n-grams from one word ([GitHub](https://github.com/pemistahl/lingua-py)).
- Own benchmark for German: 74.2 % on single words (average 9 characters), 93.9 % on word pairs, 99.7 % on
  sentences ([PyPI](https://pypi.org/project/lingua-language-detector)). English figures and the per-detector
  comparison are in plots and external tables that this research could not extract as text.
- Memory: models stored as finite-state transducers, "a few dozen megabytes" at runtime with all models loaded.
  A low-accuracy mode loads fewer models; accuracy below 120 characters then drops markedly
  ([PyPI](https://pypi.org/project/lingua-language-detector)).
- API: confidence values for every candidate language (sum 1.0); a minimum relative distance that makes it return
  "unknown" when the top two are close (which happens often on short text); and an experimental
  `detect_multiple_languages_of()` returning single-language sections with start and end indices
  ([GitHub](https://github.com/pemistahl/lingua-py)).
- The detector is built from a chosen subset of the bundled languages ([GitHub](https://github.com/pemistahl/lingua-py)).
- Adding a language: the Rust crate has `LanguageModelFilesWriter`, which writes model files from a UTF-8 corpus,
  but its `language` argument is the crate's fixed `Language` enum
  ([docs.rs](https://docs.rs/lingua/1.6.1/lingua/struct.LanguageModelFilesWriter.html)). A language outside the 75
  would need a change to the library itself.
- Chinese and Japanese are in the language list; the README does not say how words are segmented
  ([PyPI](https://pypi.org/project/lingua-language-detector)).

### fastText with lid.176
- Code is MIT; the repository was archived on 19 March 2024 ([Wikipedia](https://en.wikipedia.org/wiki/FastText)).
  The `fasttext` PyPI package is 0.9.3 (June 2024) with a single prebuilt wheel (macOS ARM, CPython 3.9), so
  Linux and Python 3.14 mean building from source ([PyPI](https://pypi.org/project/fasttext)).
  `fasttext-predict` (MIT, predict-only, no numpy, wheels under about 1.4 MB, classifiers up to 3.13) is a
  smaller alternative ([PyPI](https://pypi.org/project/fasttext-predict)).
- lid.176 recognises 176 languages; `.bin` is 126 MB, `.ftz` 917 kB and slightly less accurate; both are under
  CC BY-SA 3.0, trained on Wikipedia, Tatoeba and SETimes
  ([fasttext.cc](https://fasttext.cc/docs/en/language-identification)).
- Licence fit: the FSF lists CC BY-SA **4.0** as one-way compatible with GPL v3 and advises against CC licences
  for software; it says nothing on 3.0 ([gnu.org](https://www.gnu.org/l/license-list.html)). Shipping the model as
  a separate data file under its own licence is the usual way round this; whether that suffices is a legal call.
- No published figures for single-word accuracy from the authors.

### GlotLID and NLLB's LID (other fastText models)
- GlotLID is a fastText model covering 1,665 languages in v1 and over 2,000 labels from v3 (April 2024); the
  paper reports it beats CLD3, lid.176, OpenLID and NLLB on the balance of F1 and false positives, and supports a
  confidence threshold for "undetermined" ([arXiv 2310.16248](https://arxiv.org/html/2310.16248v3)).
  The paper drops the shortest 35 % of one test set, so it says little about single words (same source).
- Model files are 1.38-1.69 GB each; licence tag "apache-2.0-plus-notices"
  ([Hugging Face](https://huggingface.co/cis-lmu/glotlid/tree/main)). The notices were not read here.
- Meta's NLLB LID (217 languages) is CC BY-NC 4.0 ([Hugging Face](https://huggingface.co/facebook/fasttext-language-identification));
  the FSF classes NC licences as non-free and GPL-incompatible ([gnu.org](https://www.gnu.org/l/license-list.html)).

### CLD3
- Apache 2.0; a small neural network over hashed character n-grams; about 107 output codes
  ([GitHub](https://github.com/google/cld3), [Chromium mirror](https://chromium.googlesource.com/external/github.com/google/cld3/+show/refs/heads/master/README.md)).
  Its CRAN binding calls the algorithm "still experimental" ([CRAN](https://cloud.r-project.org/web/packages/cld3/index.html)).
- The GitHub repository was archived on 15 June 2024 ([GitHub](https://github.com/google/cld3)).
- Python: official `gcld3` 3.0.13 dates from August 2020 and needs protobuf and `protoc` to build
  ([PyPI](https://pypi.org/project/gcld3/3.0.1), [setup.py](https://chromium.googlesource.com/external/github.com/google/cld3/+/refs/heads/master/setup.py));
  `pycld3` (last release 2021, Python 3.6-3.9) is archived and returns language, probability, is_reliable and
  proportion, plus a top-n call for mixed text ([PyPI](https://pypi.org/project/pycld3/)).

### CLD2 (pycld2)
- Apache 2.0 (Chromium's licence); 165+ languages; 0.42 released 28 March 2025 with wheels for CPython 3.6-3.13
  ([PyPI](https://pypi.org/project/pycld2)).
- `detect()` returns is_reliable and per-language details; `returnVectors=True` gives byte offset and length per
  language span in mixed text (about twice as slow); short text yields "unknown" unless `bestEffort=True`; hints for
  expected language are accepted ([PyPI](https://pypi.org/project/pycld2)).

### langdetect
- Python port of Nakatani Shuyo's Java language-detection; 55 languages; 1.0.9 (May 2021); `detect_langs()`
  gives probabilities; non-deterministic on short or ambiguous text unless `DetectorFactory.seed` is set
  ([PyPI](https://pypi.org/project/langdetect)).

### langid.py
- BSD; naive Bayes over byte n-grams; 97 languages; 1.1.6 (April 2016); `set_languages()` restricts the candidate
  set; can be retrained on your own corpus, but the training tools are Python 2 only
  ([PyPI](https://pypi.org/project/langid/1.1.5/)). BSD is compatible with GPL v2 and v3
  ([gnu.org](https://www.gnu.org/l/license-list.html)).

### simplemma's dictionary detector
- Looks each token up in per-language lemma dictionaries and reports the share of tokens each language knows, plus
  an "unk" share; `main_language()` returns a language only if it beats the runner-up
  ([docs](https://adbar.github.io/simplemma/reference/language_detector)). It is the closest off-the-shelf thing to
  E17.2's "dictionary first" step, but it counts coverage, not context. Licence and size not verified here.

### ICU
- ICU has no language identifier. Charset detection can return a language guess as a side result, but ICU itself
  warns not to use it where reliable detection is needed and wants a few hundred bytes of input
  ([ICU user guide](https://sites.google.com/site/icuprojectuserguide/conversion/detection)).
- ICU matters for the other half of the problem: its word break iterator uses dictionaries for Thai, Lao, Khmer,
  and a shared Chinese/Japanese dictionary, i.e. it finds word boundaries in scripts without spaces
  ([ICU break rules](https://unicode-org.github.io/icu/userguide/boundaryanalysis/break-rules)).

### Plain dictionary lookup
- Hunspell dictionaries answer "is this exact word valid in language X" and give suggestions; `spylls` is a
  pure-Python Hunspell port with `lookup()` and `suggest()`, last released January 2022, classifiers to Python 3.9,
  licence shown as both MPL 2.0 and MIT on its page ([PyPI](https://pypi.org/project/spylls)). MPL 2.0 is
  compatible with GPL via its "Larger Work" clause ([gnu.org](https://www.gnu.org/l/license-list.html)).
- Dictionary licences vary per language and are a question for the spell-checker research, not this one.

## What this means for the decision

Facts and trade-offs only; the owner decides.

- **Licence.** lingua, CLD2, CLD3, langdetect, langid, fastText code and spylls all combine with GPL v3. The
  model files are the risk: lid.176 is CC BY-SA 3.0 (no FSF statement), GlotLID carries extra notices, NLLB's
  model is non-commercial and ruled out.
- **Python 3.14.** Only lingua 2.x declares 3.14 today. pycld2 and fasttext-predict stop at 3.13 in their
  classifiers; gcld3, pycld3, fasttext and spylls would need source builds or forks; langdetect and langid are
  pure Python but old.
- **Short input.** Only lingua publishes single-word numbers (German 74 %). That means roughly one in four single
  words is mislabelled when judged alone. Every detector improves sharply with two words or more (lingua: 94 %).
  This supports E17.2's own idea: label a word from the words around it, not from the word alone.
- **Size.** lingua ships all 75 languages in one 170 MB wheel and cannot drop languages from the install;
  lid.176 `.ftz` is under 1 MB; GlotLID is 1.4-1.7 GB. A per-language package (map: "what a language brings") is
  easiest with a dictionary approach and hardest with lingua's fixed language set.
- **Maintenance.** CLD3 and fastText are archived; langdetect and langid have had no release for years; lingua
  and pycld2 are the only ones with 2025-26 releases.
- **Offline.** All candidates run fully offline once installed; none calls out at detection time. Models are
  either inside the wheel (lingua, CLD2, CLD3, langdetect, langid) or a separate file fetched at install
  (fastText models), which fits "fetched only when an administrator installs or updates".

### What E17.2 needs that an off-the-shelf detector lacks
1. **Per-word labels inside running text.** Detectors label a whole string. Only lingua (experimental) and CLD2
   (byte spans) split mixed text, and neither promises word granularity.
2. **Dictionary membership as evidence.** Example 3 ("bye und take care" inside German) needs "this word is a
   correct English word" to win over "the surrounding text is German". No detector consults a spelling dictionary.
3. **Attributing a misspelling.** Example 1 ("Adress" in German text) needs "not in any dictionary, so take the
   context's language and look for a near match there". Detectors have no notion of "unknown word".
4. **Restricting to the document's languages.** lingua (subset at build time), langid (`set_languages`) and CLD2
   (hints) can narrow candidates; the others cannot. E17.2 will want the set from the document or user settings.
5. **Word boundaries for scripts without spaces.** No detector segments text into words; ICU's break iterator
   does. The annotator needs segmentation before any per-word step.
6. **Stable, deterministic output and character offsets** that map back to Words and runs in the document model
   (langdetect is random unless seeded; CLD2 reports byte, not character, offsets).
7. **An extension point per language** (power-user Annotators, new language packages). Detectors with a fixed
   language list (lingua's enum, CLD2/CLD3 compiled-in models) do not offer it; dictionaries and retrainable models
   (langid, fastText) do.

## Open uncertainties
- English single-word accuracy for lingua and all single-word figures for fastText, GlotLID, CLD2 and CLD3 were not
  found as text in primary sources; a small local benchmark on German/English words would settle it.
- Whether shipping lid.176 (CC BY-SA 3.0) or GlotLID ("plus notices") as a separate data file is acceptable next to
  GPL v3 code; the GlotLID notices were not read.
- Whether lingua's 170 MB wheel can be trimmed to German and English for the installers; no documented option found.
- langdetect's PyPI page shows "Apache Software License (MIT)"; the repository's licence file was not reached.
- simplemma's licence, size and dictionary sources were not verified.
- Memory and latency of each option on the NAS-class server were not measured.
