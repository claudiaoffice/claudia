# Language in imported and exported files

Type: research
Status: resolved
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

What do `.docx` and `.odt` (and `.xlsx`/`.ods`, `.pptx`/`.odp` for later) record about the language of text and about
proofing, and what does Claudia's import/export already read and write? Look at OOXML `w:lang` (val, eastAsia, bidi)
on runs and styles, `w:noProof`, the document's custom dictionaries and "ignored words"; ODF `fo:language` /
`fo:country` / `style:language-asian` on text and paragraph properties and the `noProof`-like equivalents; and the
repo's `claudia-odf-io/language.py`, `claudia-composes-io` and E9.27's paragraph-style language. Which of these a
round trip must keep so a Word or LibreOffice user sees no change.

## Answer

Findings: branch `research/e17-06-language-in-files`, file
`claudiaoffice-log/notes/e17-wayfinder/research/06-language-in-imported-and-exported-files.md` (commit `82fe099`;
never merged).

- `.docx` states a language at document default, paragraph style, character style and run, split into Latin, East
  Asian and complex script, plus a separate "don't check" flag (`w:noProof`). `.odt` has the same levels and split;
  "don't check" is only the language code `zxx`.
- Neither format carries custom dictionaries or ignored words: Word and LibreOffice keep them per user, so a list
  kept in a Claudia document would be Claudia's own data.
- Claudia keeps one language per document today, as the Latin document default (D454/D461); nothing at style or run
  level, no East Asian or complex values, no `w:noProof`.
- Round-trip losses found: editing one word in a paragraph of a kept `.docx` rewrites all its runs and drops their
  language and no-proof marks without reporting a loss (`.odt` keeps them); a style change drops the style's language
  in both formats; `zxx` (D454) conflates "unknown" with "don't check"; a fresh `.docx` states East Asian/complex
  languages as English and claims spelling was already checked. The losses were reported to the owner as bugs.
- Open: whether Word re-checks a file marked as checked; how LibreOffice converts `w:noProof` and `zxx` (needs the
  real programs); no test document has run-level language or a no-proof range yet.
