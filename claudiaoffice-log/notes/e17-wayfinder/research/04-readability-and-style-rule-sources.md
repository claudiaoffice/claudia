# Research 04: readability and style rule sources

Ticket: [04 Readability and style rule sources](../issues/04-readability-and-style-rule-sources.md) · Map: [E17](../map.md)
Researched: 2026-12-01. Repositories were read at the commit named next to them; web pages as of that day.

## Summary

- `yj_hixpy` (named in E17.1) is not the Hohenheim HIX. It is a 47-line MIT script with its own made-up formula,
  and as published it does not run (syntax error, undefined variable). The real HIX is computed by closed software
  and its weights are not published.
- The "Hemingway algorithm" from the freeCodeCamp article is a reverse-engineered guess. Its grade is the public
  Automated Readability Index (ARI); the rest is word lists and two regex heuristics. The clone's repository has no
  licence, so its code and word lists cannot be copied.
- Public German formulas (Amstad Flesch-DE, the four Wiener Sachtextformeln, LIX, gSMOG) are simple counts. textstat
  (MIT) implements most of them for German and English.
- Editable rule formats exist: Vale YAML (MIT), proselint Python checks (BSD-3), write-good JS modules (MIT, German
  extension `schreib-gut`), LanguageTool XML (LGPL 2.1+, about 520 German style rules). Only LanguageTool ships a
  substantial German style rule set.
- Counts need only sentence splitting and syllable counting. Passive voice, nominal style and nested sentences
  get better with POS tagging or parsing. Offline options for both languages: spaCy (MIT models), Stanza (Apache-2.0
  models), NLTK Punkt, SoMaJo (GPL-3+), HanTa (LGPL-3+).

## 1. German readability

### HIX (Hohenheimer Verständlichkeitsindex): the real one

- Inputs: four formulas (Amstad, 1st Wiener Sachtextformel, SMOG, LIX) and five text parameters: average sentence
  length, average word length, share of words over six characters, share of nested sentences (Schachtelsätze), share
  of sentences over 20 words. Source: Uni Hohenheim, Wahlprogramm-Check 2009, appendix
  (https://komm.uni-hohenheim.de/fileadmin/einrichtungen/komm/PDFs/Komm/Wahlprogramm-Check/Wahlprogramm-Check_2009_Btg-Wahl.pdf).
  Brettschneider's 2017 slides list the same nine inputs
  (https://www.ravensburg.dhbw.de/fileadmin/Ravensburg/Dokumente_Bilder_Contentbereich/ZEK/DHBW_RV_ZEK_Brettschneider_2017-04-28.pdf).
- Method: each value is mapped to 0–10 against benchmark texts (Bild politics articles = easy, political science
  dissertation abstracts = hard). The formula scores are averaged, the parameter scores are averaged, and the two
  averages are added. Output: 0 (not understandable) to 20 (fully understandable). (Same 2009 PDF.)
- Not published: the benchmark values and the mapping to 0–10. So the HIX cannot be reproduced exactly from public
  sources (2009 PDF; neither source gives weights).
- Software: TextLab, by CommunicationLab Ulm with Uni Hohenheim (2009 PDF). Commercial; no open implementation found.

### `yj_hixpy` (https://github.com/yjeanrenaud/yj_hixpy, commit b2d6f9f, 2024-03-19)

- Licence: MIT (https://github.com/yjeanrenaud/yj_hixpy/blob/main/LICENSE).
- What it computes (https://github.com/yjeanrenaud/yj_hixpy/blob/main/yj_hixpy.py):
  - sentences: split on `.`, `!`, `?`; words: split on whitespace; syllables: number of vowel letters per word
    (so "ei", "au" count as two);
  - "foreign words": a suffix list, but every suffix starts with `-`, so `endswith` never matches;
  - result: `30 × (words per sentence ÷ syllables per word) + 3.1291 − 50 × foreign-word share`.
- This formula uses none of the HIX inputs above and is not clamped to 0–20, despite the README's claim. Longer
  sentences raise the score, which is backwards for an understandability index.
- It does not run: `python -m py_compile` reports an IndentationError at line 45 (checked locally), and
  `total_foreign_words` is never initialised.
- Takeaway: the repo is useful as a name and a pointer to the HIX literature, not as an algorithm.

### Public German formulas (all need only sentences, words and syllables or letters)

| Formula | Computes | Output | Source |
|---|---|---|---|
| Flesch-DE (Amstad) | 180 − words/sentence − 58.5 × syllables/word | 0–100, higher = easier | RATTE docs (https://www.uni-r.de/assets/sprache-literatur-kultur/germanistik-did/ratte_dokumentation.pdf); textstat `de` config (https://github.com/textstat/textstat/blob/main/textstat/backend/utils/constants.py) |
| Wiener Sachtextformel 1–4 | weighted MS (% words ≥3 syllables), SL (words/sentence), IW (% words >6 letters), ES (% one-syllable words) | school grade ~4–15 | textstat (https://github.com/textstat/textstat/blob/main/textstat/backend/metrics/_wiener_sachtextformel.py); RATTE docs for variant 4 |
| LIX | words/sentence + 100 × long words/words | ~15–80 | textstat `_lix.py`; RATTE docs |
| RIX | long words ÷ sentences | ratio | textstat `_rix.py` |
| gSMOG | √(words ≥3 syllables × 30 ÷ sentences) − 2 | school grade | RATTE docs |

textstat repo read at commit 5679e7c (2026-10-26).

## 2. English readability

### Hemingway, as reverse-engineered in the freeCodeCamp article

Source: https://www.freecodecamp.org/news/https-medium-com-samwcoding-deconstructing-the-hemingway-app-8098e22d878d
and the author's clone, https://github.com/SamWSoftware/Projects/tree/master/hemingway (index.js, read 2026-12-01).

- Splitting: paragraphs at line breaks; sentences at ". "; words at spaces.
- Grade: `round(4.71 × letters/words + 0.5 × words/sentences − 21.43)`, floored at 0. This is ARI (same constants as
  textstat, https://github.com/textstat/textstat/blob/main/textstat/backend/metrics/_automated_readability_index.py).
- Hard / very hard sentence: at least 14 words and a grade of 10–13 (hard) or 14+ (very hard). The article's prose
  gives slightly different bands than its code (article).
- Adverbs: words ending in "-ly", minus an exception list (172 entries in the clone).
- Passive voice: a form of "to be" followed by a word ending in "-ed". Irregular participles ("was written") are missed.
- Complex words: a phrase list with simpler alternatives (195 entries, e.g. "accelerate" → "speed up").
- Qualifiers: a phrase list (37 entries, e.g. "I think").
- Licence: the article names none; the clone repo has no LICENSE file (checked), so default copyright applies.
  The official Hemingway Editor is closed; the article is a guess at its rules, not a specification.
- NLP needs: none beyond regex splitting. Quality is limited by that (abbreviations break sentences, passive misses).

### Standard English formulas

textstat (MIT, https://github.com/textstat/textstat) implements Flesch Reading Ease (206.835 − 1.015 × words/sentence
− 84.6 × syllables/word), Flesch–Kincaid grade (0.39 × words/sentence + 11.8 × syllables/word − 15.59), ARI,
Coleman–Liau, Gunning Fog, SMOG, Dale–Chall, Spache, Linsear Write, LIX/RIX and others (`textstat/backend/metrics/`).

How textstat counts, which matters for both languages:
- Sentences: regex on `.!?`; fragments of two words or fewer are not counted (`_count_sentences.py`).
- Syllables: CMU Pronouncing Dictionary for English words in it, else Pyphen hyphenation points + 1 (`_count_syllables.py`).
- Runtime download: if NLTK's `cmudict` is missing, textstat calls `nltk.download` on first use
  (`utils/_get_cmudict.py`). This must be pre-installed, or the server makes an outside call while someone writes.
- Dependencies: Pyphen, NLTK (`requirements.txt`).

## 3. Editable style rule formats

### Vale (https://github.com/errata-ai/vale, commit 2c36829, 2026-11-30)

- Licence: MIT (repo LICENSE). Written in Go; a separate executable, not a library for Python.
- Format: a style is a folder of YAML files, one rule per file, enabled per project with `BasedOnStyles`
  (https://docs.vale.sh/topics/styles).
- Rule types: existence, substitution, occurrence, repetition, consistency, conditional, capitalization, metric,
  readability, spelling (Hunspell), sequence (POS tags), script (Tengo programs) (same page).
- Readability rule metrics: SMOG, Gunning Fog, Coleman–Liau, Flesch–Kincaid, Automated Readability; averaged and
  compared with a grade limit (`internal/check/readability.go`). English formulas only.
- POS tagging: `sequence` uses the built-in tagger of the Go library `prose`, which is English and Penn tags; other
  languages are said to be tagged with universal tags, and a rule can name a custom word→tag dictionary
  (https://docs.vale.sh/checks/sequence; `internal/check/upos.go`). Which German tagger, if any, is built in was not
  found.
- Packages: Vale Hub lists 37, including ports of proselint and write-good, `Readability`, `PlainLanguage`; none
  in German (https://vale.sh/hub/). `vale sync` downloads packages, which fits "fetch at install time".
- Running rules without Vale: existence, substitution and occurrence rules are a token or regex list plus a message,
  so a small interpreter could read them (inference from the format, not tested). Sequence, script and
  spelling rules need Vale's tagger, Tengo, or Hunspell.

### proselint (https://github.com/amperser/proselint, commit dbed789, 2026-06-22)

- Licence: BSD-3-Clause (`LICENSE.md`). Python ≥3.10, depends only on `google-re2` (`pyproject.toml`).
- Format: each check is a Python module that builds a `Check` with a type (e.g. `Existence`), a phrase tuple and a
  message (e.g. `proselint/checks/hedging.py`). Data-like, but code, not a data file.
- Content: English only; groups such as clichés, hedging, redundancy, weasel words, typography, archaisms.
- No POS tagging; regex matching.

### write-good (https://github.com/btford/write-good, commit 6940b03, 2025-03-10)

- Licence: MIT. Node.js. Checks: weasel words, lexical illusions, "so" at sentence start, "there is", passive,
  adverbs, wordy phrases, clichés, E-Prime (off by default). Each check is a small npm module (`write-good.js`).
- Extensions: a language pack is a Node module exposing a check object (README). German pack `schreib-gut`
  (https://github.com/TimKam/schreib-gut, MIT, last commit 2017-10-29) only adds two lists: `too-wordy-german`
  (MIT, https://www.npmjs.com/package/too-wordy-german) and `weasel-words-german`.
- No POS tagging; regex and word lists.

### LanguageTool (https://github.com/languagetool-org/languagetool, commit ab09e13, 2026-12-01)

- Licence: LGPL 2.1+ (`COPYING.txt`; https://en.wikipedia.org/wiki/LanguageTool). Java. A self-hosted HTTP server is
  supported (https://languagetool.org/dev).
- Format: XML pattern rules: `<rule>` with a `<pattern>` of `<token>` elements (word, regex or `postag`),
  `<antipattern>`, `<message>`, `<suggestion>`, and `<example>` sentences used as tests
  (https://dev.languagetool.org/development-overview). Rules for a language live in `rules/xx/grammar.xml`
  (https://dev.languagetool.org/developing-robust-rules).
- German: `rules/de/style.xml` (~480 KB, ~520 rules; categories Stil, Umgangssprache, Redundanz, gender-neutral
  language, recommended spelling) and `grammar.xml` (~5 MB). About 290 lines in `style.xml` use `postag`.
- German style checks that are Java, not XML: long sentences, passive sentences, filler words, "man" sentences, modal
  verbs, repeated sentence starts, overused nouns/verbs/adjectives (`languagetool-language-modules/de/src/main/java/org/languagetool/rules/de/`).
- POS data: German tags come from `german-pos-dict`, a Morfologik dictionary exported from Morphy, licensed
  CC BY-SA 4.0 (https://github.com/languagetool-org/german-pos-dict, LICENSE and README).
- Running rules without LanguageTool: the XML depends on LanguageTool's tagset, tokenizer, disambiguator and Java
  filters. Reusing it elsewhere means reimplementing the matcher and mapping its tags (inference).

## 4. NLP prerequisites

| Check | Sentence split | Syllables | POS tags | Parse |
|---|---|---|---|---|
| Flesch, Wiener, LIX, RIX, SMOG, ARI, FK | yes | most | – | – |
| Hemingway hard sentences | yes | – (letters) | – | – |
| Adverbs / passive (Hemingway, write-good) | yes | – | better with | – |
| Word / phrase lists (proselint, Vale existence) | – | – | – | – |
| HIX nested sentences, LT passive / Nominalstil | yes | yes | yes | helpful |

Offline libraries (all run locally once models are installed):

| Library | Languages | Does | Licence (code / models) | Source |
|---|---|---|---|---|
| spaCy + `de_core_news_*` / `en_core_web_*` | de, en | tokens, sentences, POS (STTS / UPOS), morphology, parse | MIT / MIT; TIGER corpus used under a commercial licence held by Explosion | https://huggingface.co/spacy/de_core_news_sm/tree/main ; https://huggingface.co/spacy/de_dep_news_trf/raw/main/LICENSES_SOURCES |
| Stanza | de, en, many | same, neural | Apache-2.0 models; German lemma data partly CC BY-SA 4.0 | https://huggingface.co/stanfordnlp/stanza-de |
| NLTK Punkt (`punkt_tab`) | de, en, 17 more | sentences only, unsupervised | data licence not stated in index | https://www.nltk.org/api/nltk.tokenize.punkt ; nltk_data `index.xml` |
| SoMaJo | de, en | tokens, sentences (rule-based) | GPL-3.0+ | https://pypi.org/project/SoMaJo/ |
| HanTa | de, en, nl | POS, lemma (HMM) | LGPL-3.0+ (1.2.x yanked for "wrong license") | https://pypi.org/project/HanTa/ |
| Pyphen | many | hyphenation points (syllable proxy) | GPL-2+/LGPL-2.1+/MPL-1.1; dictionaries from LibreOffice | https://pypi.org/project/Pyphen/ |
| CMUdict | en | syllables via phonemes | unrestricted use | nltk_data `index.xml` |
| german-pos-dict | de | POS lookup (Morfologik, Java) | CC BY-SA 4.0 | https://github.com/languagetool-org/german-pos-dict |

Syllables in German: no pronouncing dictionary like CMUdict was found. The options are vowel-group counting
(RATTE's approach, from its docs) or hyphenation points. German hyphenation rules do not split off one letter at a
word's edge, so hyphenation points may undercount syllables (inference, not measured).

## What this means for the decision

Facts and trade-offs only; the owner decides.

- E17.1's "HIX as implemented in yj_hixpy" cannot be taken literally: the script is broken and not the HIX. The
  choices are: (a) a public formula (Amstad, Wiener, LIX) with known meaning; (b) an "HIX-like" composite of the
  published inputs with our own benchmarks. That would be our index, not the HIX, and the name may raise
  trademark or expectation questions. (c) Ask Uni Hohenheim / CommunicationLab about the weights.
- "Hemingway" for English likewise means ARI + ≥14-word gate + adverb/passive/complex-word/qualifier lists. ARI is
  public. The word lists must be written or taken from a licensed source (proselint BSD-3, write-good MIT, Vale
  packages), not from the clone, which has no licence.
- Readability is mostly language-neutral arithmetic over counts; only the formula constants, syllable counter and
  thresholds are per language. Style rules are almost wholly per language.
- Licence fit: MIT / BSD / Apache code (textstat, Vale, proselint, write-good, spaCy, Stanza) mixes easily with any
  GPL-near choice. LanguageTool (LGPL 2.1+) can be linked or run as a separate service. German POS data
  (CC BY-SA 4.0) and SoMaJo (GPL-3+) add share-alike or copyleft duties to whatever bundles them.
- Power-user editing: Vale YAML is the most data-like, documented format, but Vale is a Go binary with English-first
  NLP. A Claudia reader for a subset (existence, substitution, occurrence) would keep rules portable to Vale (not
  tested). LanguageTool XML has the only large German style rule set, but it needs LanguageTool's Java runtime and
  tagger. Its XML is also the most verbose to edit by hand.
- Install-time only: textstat's CMUdict download, NLTK data, spaCy/Stanza models and Vale packages all fetch on first
  use or on `sync`. Each must be pinned into the install or update step to keep the "no outside call while writing"
  rule.
- POS tagging is the main cost line: without it, passive and nominal style stay regex heuristics. With spaCy
  small models, a German or English model is a ~15 MB wheel (de_core_news_sm). The transformer models are much larger.
- None of the sources handles languages written without spaces between words. Word and sentence counts would need
  a tokenizer for that language (matches the map's note).

## Open uncertainties

- The current HIX may have changed since the 2009/2017 descriptions (e.g. foreign words); no newer primary
  description was found.
- Whether the Hemingway Editor really uses ARI and these thresholds today: only the reverse-engineering article
  says so.
- Vale's non-English POS tagging: the docs mention universal tags for other languages but do not name the tagger
  or its languages; the source was only skimmed.
- Exact licences of the NLTK `punkt_tab` data and of the LibreOffice German hyphenation dictionary used by Pyphen.
- spaCy `de_core_news_sm` training sources: only the transformer model's `LICENSES_SOURCES` was read; the small
  model was not.
- Accuracy of each syllable method against German text was not measured.
- Not checked: the licences of the individual Vale Hub packages (the hub page lists none).
