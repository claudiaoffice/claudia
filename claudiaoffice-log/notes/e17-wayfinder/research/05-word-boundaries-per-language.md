# Research 05: word boundaries per language

Ticket: [05 Word boundaries per language](../issues/05-word-boundaries-per-language.md) · Map: [E17](../map.md)
Researched 2026-12-01. Web facts cite their URL; repo facts cite `path:line` at the commit this file is added in.
Probes marked *(probe)* were run locally (Node 22.23.5, ICU 78.3, Unicode 17.0; CPython `re`), not taken from docs.

## 1. The generic mechanism

### UAX #29 default word boundaries (rule-based, no dictionary)
Source: UAX #29 rev. 44, sections 4 and 4.1 — https://www.unicode.org/reports/tr29/tr29-44.html
(the current-version URL redirected in a loop; rev. 37 at https://www.unicode.org/reports/tr29/tr29-37.html agrees
on the points below; the Unicode 17.0 test file is https://www.unicode.org/Public/17.0.0/ucd/auxiliary/WordBreakTest.html).

- Every character gets a `Word_Break` property value; rules WB1–WB999 decide break / no break between neighbours.
  The output is a *segmentation of the whole text*: words, but also runs of spaces and single punctuation marks.
  A consumer must filter out the non-word segments (the report's own figure ignores whitespace/punctuation segments).
- WB5: no break between letters (ALetter, Hebrew_Letter). WB6/WB7: no break across one MidLetter, MidNumLet or
  Single_Quote *between letters*. WB8–WB12: digits stay together, also across MidNum / MidNumLet between digits.
  WB13/13a/13b: Katakana runs; ExtendNumLet (connector punctuation, e.g. `_`) glues letters/digits.
- Class membership that matters for German/English: MidLetter = colon, middle dot (U+00B7) and a few others;
  MidNumLet = full stop, U+2018, U+2019, …; Single_Quote = U+0027; MidNum = comma, semicolon (Infix_Numeric).
  U+002D HYPHEN-MINUS is in none of them: hyphens are deliberately kept out of the default word.
- The report says the defaults are not adequate for scripts written without spaces (South-East Asian, East Asian):
  characters with Line_Break CB, SA or XX get Word_Break values by criteria outside the annex, and reliable
  boundaries need dictionary lookup or other mechanisms. Implementations may and should tailor per locale
  (add or remove boundaries), deferring to CLDR where available. Selection and whole-word search may want
  different tailorings.

### ICU (dictionary-based break iterators) and PyICU
- ICU's word rules are rule files plus a `$dictionary` character class: runs of such characters are handed to a
  dictionary (or other) engine that places boundaries inside them. Rules carry a status number, read with
  `getRuleStatus()`/`getRuleStatusVec()`; custom rule sets in the same syntax are allowed.
  https://unicode-org.github.io/icu/userguide/boundaryanalysis/break-rules
- Word statuses are ranges: NONE 0–99 (spaces, punctuation), NUMBER 100–199, LETTER 200–299, KANA 300–399,
  IDEO 400–499. Callers should test the range, not a value. (`ubrk.h`, mirror:
  https://mitra.stanford.edu/kundaje/marinovg/oak/anaconda3/include/unicode/ubrk.h)
- Version dependence is documented: the status of dictionary breaks changed in ICU 79 (before it, all were
  word-like), and some rule-syntax behaviour is announced as subject to change (break-rules page above).
- PyICU 2.17 (Oct 2026), MIT licence, source distribution only: building needs ICU headers via pkg-config, and
  C++17 for ICU ≥ 75. ICU strings are UTF-16 (`UnicodeString`); the page does not say how offsets map to Python
  code points. https://pypi.org/project/pyicu  — ICU itself is under the Unicode licence (not verified here).
- Usage: `BreakIterator.createWordInstance(Locale(tag))`, `setText`, iterate boundaries, filter by rule status.

### Browser: `Intl.Segmenter` (ECMA-402)
- `new Intl.Segmenter(locale, {granularity: "word"})`; `segment(text)` yields `{segment, index, input,
  isWordLike}`; widely available across browsers since April 2024.
  https://developer.mozilla.org/docs/Web/JavaScript/Reference/Global_Objects/Intl/Segmenter
- The spec makes *both* the boundaries and `isWordLike` implementation-dependent (Annex A); it points to UAX #29
  defaults and recommends CLDR tailorings; segments of only spaces/punctuation are generally not word-like.
  https://tc39.es/proposal-intl-segmenter/  → two browsers (or two ICU versions) may segment differently.

### Pure-Python / pure-JS options (no dictionary)
- `uniseg` 0.10.1 (Jan 2026, MIT): pure-Python UAX #29 grapheme/word/sentence and UAX #14 line breaks, Unicode
  16.0, first to pass all Unicode break tests at 0.9.0; rule-based only, no dictionaries; some customisation hooks.
  https://pypi.org/project/uniseg/
- `regex` (already a dependency of claudia-search, `packages/claudia-search/pyproject.toml:6-7`): the `WORD` flag
  `(?w)` makes `\b`/`\B` default Unicode word boundaries (TR29); splitting at zero-width `\b` needs `V1`.
  https://github.com/micbou/regex (mirror of mrab-regex; licence not on that page, the repo comment says
  Apache-2.0 AND CNRI-Python). Not probed: no venv with `regex` in this worktree.

## 2. Behaviour on the cases the ticket names
*(probe)* `Intl.Segmenter("de")`, word-like segments in brackets, versus CPython `re` `\w+` (what the server uses):

| Input | Segmenter (UAX #29 + ICU 78) | Python `\w+` | JS `/\w/u` (client Ctrl+Backspace) |
|---|---|---|---|
| `Donaudampfschiff` | [Donaudampfschiff] | 1 word | 1 word |
| `E-Mail-Adresse` | [E] - [Mail] - [Adresse] | E, Mail, Adresse | same |
| `geht’s` / `l’objectif` | [geht’s] / [l’objectif] (one word each) | geht, s / l, objectif | same |
| `z.B.` / `usw.` | [z.B] . / [usw] . | z, B / usw | same |
| `3,14` / `1.000` | [3,14] / [1.000] | 3, 14 / 1, 000 | same |
| `2024-12-01` | [2024] - [12] - [01] | 2024, 12, 01 | same |
| `x²` | [x] ² (² not word-like) | `x²` one word | x only |
| `Größe` | one word | one word | **G, e** — ü/ö/ß are not `\w` |

What follows from UAX #29 and the table:
- **German compounds:** one word. No generic segmenter splits compounds; that needs a dictionary/decompounder
  (a spelling or hyphenation concern, not a boundary concern).
- **Hyphens:** always a boundary by default; `E-Mail` is three segments. Treating it as one word is a tailoring
  (UAX #29 shows hyphens added to MidLetter for some languages) or a layer on top.
- **Apostrophes:** U+2019 and U+0027 between letters join (WB6/7), so `geht’s` is one word and French elision is
  *not* split by default (the report notes a tailoring for that). Leading/trailing apostrophes are separate.
- **Abbreviations:** the inner full stop joins (`z.B`), the final one is separate punctuation; the word segmenter
  cannot know an abbreviation ends with its dot (sentence rules need tailoring for `Mr.` too).
- **Numbers:** decimal and thousands separators stay inside a number between digits; `3 456` with a space splits
  unless tailored (UAX #29 example of space in MidNum).

## 3. What a per-language word splitter needs as its interface (facts gathered, not a design)
- Input: the paragraph text **and a language tag** (BCP 47), because boundaries are locale-tailored and
  dictionary engines are chosen by script/language. The repo already has a normalised tag per document
  (`packages/claudia-core/src/claudia_core/language.py:1-12`); layout styles carry one per paragraph style
  (`layout/src/text/style.ts:46-47`).
- Output: an ordered list of segments covering the text, each `(start, end, kind)` where kind distinguishes word /
  number / other (ICU's status ranges, `isWordLike`). Consumers (spelling, counting, zones, search) filter by kind.
- Offsets in one agreed unit. Python counts code points, JS and ICU count UTF-16 units; the client already converts
  at the wire (`web/app/lib/paragraphs.ts:268-277`).
- A language without spaces needs a data dependency (dictionary or model) behind the same interface; ICU does this
  internally via `$dictionary`; rule-only libraries (uniseg, `regex`, `\w`) cannot.
- A version identity (Unicode/ICU/rules/dictionary version), since results change across versions (ICU 79 note).

## 4. How the repo splits words today
Four different definitions, none of them UAX #29 word boundaries, none language-aware:

1. **Layout line breaking (client):** `layout/src/text/paragraph.ts:273-328` — break opportunities come from the
   `linebreak` npm package (UAX #14, `layout/package.json:21`, v1.1.0, Unicode 13 per https://npmjs.com/package/linebreak);
   an *item* is the text between two line-break opportunities minus trailing spaces/tabs (`:289-292`). Hyphenation
   points are looked up only for runs matching `LETTERS = /\p{L}[\p{L}\p{M}]*/gu` (`:195`, `:314-324`) through the
   language's TeX patterns (`layout/src/text/hyphenate.ts:75-80`). `E-Mail-` breaks after each hyphen (UAX #14), not
   by UAX #29. The layout never uses `Intl` (no match in `layout/src`), which keeps it deterministic across browsers.
2. **Server cursor zone (D11):** `packages/claudia-composes/src/claudia_composes/region.py:54-70` — `\w+` (Python,
   Unicode): letters, digits, underscore; splits at apostrophes, hyphens, `.` and `,` in numbers. Used by
   `look`/`hold` (`packages/claudia-server/src/claudia_server/composes.py:529-552`).
3. **Client word steps and count:** `web/app/lib/paragraphs.ts:246-259` — `wordStart`/`wordEnd` use JS `/\w/u`,
   which is ASCII-only, so umlauts and ß end a "word" (bug-like; see table). Used for Ctrl+Backspace/Delete and the
   pending-word cut (`web/app/lib/text-session.ts:825,860,868`). `countWords` (`paragraphs.ts:262-266`) uses
   `[\p{L}\p{N}][\p{L}\p{N}'’-]*`, i.e. a third rule: hyphenated and apostrophe words count as one.
4. **Search whole word:** `packages/claudia-search/src/claudia_search/engine.py:372-375` — `(?<!\w)…(?!\w)` with `re`.
   AI word edits locate quoted text by plain substring (`packages/claudia-server/src/claudia_server/composes_words.py:56-67`).

### Where a server-side splitter and the client layout could disagree
- Layout "items" are line-break units (UAX #14), not words (UAX #29): `E-Mail-Adresse` is three items with hyphens
  attached; a UAX #29 splitter gives three words without them; `\w+` gives the same three. Hyphenation only sees
  letter runs, so a spelling mark and a hyphenation point already use different notions.
- Any marker drawn by the client from server offsets (e.g. a spelling underline) only needs offsets, not the
  client's word notion, provided units are converted. Disagreement arises only if the client re-derives words.
- Unicode versions differ already: `linebreak` = Unicode 13, Node/ICU here = 17.0, uniseg = 16.0; Python's `re`
  follows the interpreter's Unicode database. Browser `Intl.Segmenter` is implementation-dependent.
- Today's four rules disagree with each other on apostrophes, hyphens, numbers and non-ASCII letters (table above).

## 5. What this means for the decision (facts and trade-offs, no decision)
- Server-side splitter, rule-only (uniseg or `regex (?w)`): pure Python, no native build, deterministic for a
  pinned version; covers German/English per UAX #29; a language without spaces needs a second engine plugged in.
- Server-side ICU (PyICU): one engine with dictionaries and locale tailorings; native build and ICU version pinning
  (results change across ICU versions); UTF-16 offsets to convert.
- Client-side `Intl.Segmenter`: free and dictionary-capable, but implementation-dependent per spec, so two clients
  may disagree; conflicts with the writing tools running on the server and with the layout's determinism stance.
- UAX #29 defaults differ from what users may expect in German: `E-Mail` is three words, `z.B.` loses its final dot,
  `geht’s` is one word. Spelling dictionaries usually list such forms whole, so a layer above the segmenter (or a
  tailoring) may be needed per tool; word count may want yet another rule (today's `countWords` keeps hyphens).
- Unifying on one splitter would also touch the existing zone (`region.py`), search whole-word and client word steps;
  leaving them is possible, but then "word" means different things in different features.
- The client `/\w/u` behaviour on umlauts is a defect independent of E17 (candidate bug, size 3: small).

## 6. Open uncertainties
- Whether ICU (and so `Intl.Segmenter`) has any German-specific word tailoring: the probe with `de` matched the
  UAX #29 defaults on all cases above; not checked against CLDR data.
- How `linebreak` 1.1.0 treats SA (Thai-like) runs: UAX #14 resolves SA without a dictionary, likely to no breaks
  inside the run; README does not say. Matters for layout of a no-space language, not for word splitting.
- `regex (?w)` was not probed (not installed in this worktree); its exact treatment of `z.B.`, `3,14` unverified.
- PyICU offset units across the Python boundary, ICU's licence text, and wheel availability on Windows/macOS for
  the desktop-bundled server were not verified.
- Whether a dictionary-capable pure-Python segmenter exists that fits the licensing; none found in this pass.
