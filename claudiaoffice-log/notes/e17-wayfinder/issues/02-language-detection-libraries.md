# Language detection libraries

Type: research
Status: resolved
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

Which libraries can tell the language of a single word and of short text (a sentence, a cell, a slide's text box),
German and English first, extensible to many languages including scripts without spaces? For each candidate
(e.g. lingua-py, fastText lid.176, CLD3, langdetect, langid, ICU-based approaches, plain dictionary lookup): licence
(and its fit with a GPL-near project), runtime language (Python on the server), install size and memory, accuracy on
very short input, offline use, per-word confidence scores, maintenance. What does E17.2's idea (dictionary lookup
plus a classifier of surrounding words) need that an off-the-shelf detector lacks?

## Answer

Findings: branch `research/e17-02-language-detection`, file
`claudiaoffice-log/notes/e17-wayfinder/research/02-language-detection-libraries.md` (commit `68410b8`; never merged).

- lingua-py 2.2.0 is the one clear fit: Apache-2.0 (compatible with the repo's GPL v3), runs on Python 3.14, built for
  short text, confidence per language, released in 2026. Costs: about 170 MB with all 75 languages; a fixed language
  list, so a new language means a change in the library.
- Short input is weak everywhere: lingua is right on 74% of single German words, 94% of word pairs; nobody else
  publishes single-word figures. This backs E17.2's idea of judging a word by its neighbours.
- The others are stale (CLD3, fastText archived 2024; langdetect, langid without releases) or carry model-licence
  questions (fastText lid.176 CC BY-SA 3.0; GlotLID large with its own notices; NLLB non-commercial). pycld2 has no
  wheels for Python 3.14.
- ICU does no language detection; it only matters for word boundaries in languages without spaces.
- What E17.2 needs beyond any detector: a language per word inside running text, "a correct word in a dictionary"
  as evidence, placing a misspelled word in a language, narrowing to the document's languages, splitting first,
  the same result every time with positions that map back, and adding a language as a package.
- Open: lingua's English figures, trimming lingua to two languages, sizes and licences of some smaller options.
