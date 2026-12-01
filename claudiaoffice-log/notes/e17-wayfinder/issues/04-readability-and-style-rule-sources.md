# Readability and style rule sources

Type: research
Status: resolved
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

What do the readability and style sources named in E17.1 and E17.5 actually compute, and under which licences?

- German: the HIX / Hohenheimer Verständlichkeitsindex and `yj_hixpy` (algorithm, inputs, licence), and alternatives
  (Amstad / Flesch-DE, Wiener Sachtextformel).
- English: the Hemingway app's rules as described in the freeCodeCamp article (sentence difficulty, adverbs, passive
  voice, complex words) and standard formulas (Flesch–Kincaid, etc.), with libraries such as textstat.
- Style rules: existing rule formats a power user could edit as data, e.g. Vale (YAML rules, style packages),
  proselint, write-good, LanguageTool's rule XML (German rules included); licences and whether rules can run without
  the original tool.
- Which of these need part-of-speech tagging or sentence splitting, and which libraries supply that offline for German
  and English.

## Answer

Findings: branch `research/e17-04-readability-style`, file
`claudiaoffice-log/notes/e17-wayfinder/research/04-readability-and-style-rule-sources.md` (commit `9c86f63`; never
merged).

- `yj_hixpy` is not the HIX: a 47-line MIT script with its own formula that does not run as published. The real HIX
  combines four formulas and five text measures; it is computed by closed software (TextLab) and its weights and
  benchmarks are unpublished.
- The "Hemingway algorithm" is a reconstruction: the public ARI grade, sentences of 14+ words flagged, word lists
  (adverbs, complex words, qualifiers) and a simple passive regex; the clone repo has no licence, so nothing can be
  copied from it.
- Public formulas (Amstad Flesch-DE, Wiener Sachtextformeln, LIX, RIX, Flesch–Kincaid, ARI) need only sentence, word
  and syllable counts; textstat (MIT) has them for German and English but downloads the CMU dictionary on first use
  unless it is installed beforehand.
- Editable rule formats: Vale YAML (MIT, Go binary, most data-like), proselint (BSD-3, rules in Python), write-good
  (MIT; German add-on tiny and stale), LanguageTool XML (LGPL 2.1+, ~520 German style rules, needs Java and a
  CC BY-SA word-type dictionary).
- Counts need sentence splitting only; passive voice, nominal style and nested sentences need word-type tagging or a
  parser (offline: spaCy, Stanza, NLTK Punkt, SoMaJo GPL-3+, HanTa LGPL-3+).
