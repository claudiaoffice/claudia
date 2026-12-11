# Word language vs paragraph language

Type: grilling
Status: resolved
Blocked by: 02, 06, 08
Map: [E17 Writing tools](../map.md)

## Question

How does the language a tool detects for a word relate to the language a paragraph style states (E9.27, D912/D915)?
Which wins when they disagree; is a detected language ever written into the document (so hyphenation and export
follow it), or only used by the tools; can a person mark a word or stretch as "English" or "not to be checked"; and
what does that become on export (`w:lang`, `fo:language`, no-proof)? Work through E17.2's three examples ("meine Adress",
"my adress", "bye und take care" inside German).

## Answer

Resolved with the owner on 2026-12-02. Glossary gained **Language**.

- **Language is apart from Style**, like Number format: a person states it for the whole document (the base, D915),
  for a paragraph (later a computes cell or range, a creates text box), or for a few words; the most specific
  statement wins. A Style never states a language. "No language" means never checked; it differs from "no language
  stated" (unknown), which D454's use of `zxx` mixes up today.
- **The detector's output is used by the glasses only**: never stored, never changes hyphenation, the PDF or an export.
  It takes the stated languages (document, paragraph, words) as its prior and moves a word to another language only
  on evidence (that language's dictionary, its neighbours). E17.2's examples: "meine Adress" → German, misspelled,
  alternative "Adresse"; "my adress" → the same in English; "bye und take care" in German → English, no gloss; a word
  correct in both languages keeps the stated language.
- When the detector is sure a paragraph is in another language than stated, the spelling glasses leave one paragraph
  gloss ("This paragraph seems to be English") with the alternative "Set its language to English", an ordinary edit.
- **docx / odt:** import: the file default → document language; a paragraph whose words share one language other than
  the document's → paragraph language; differing words → words' language; `w:noProof` / `zxx` → no language; a Word or
  ODF style's language → set on the paragraphs (or words) using that style, and the import report says so. Export:
  document language → file default; paragraph and words → `w:lang` on runs (docx) or `fo:language` in automatic
  styles (odt); no language → `w:noProof` / `zxx`; Word's slot chosen by script (`w:val`, `w:eastAsia`, `w:bidi`),
  which fixes CODE-146. Kept files keep untouched parts as they were, which needs CODE-145 and CODE-147 fixed first.
  The one loss: language stated through styles comes back stated per paragraph (same result in Word and LibreOffice).
- For the stories (at the destination): E9.27 changes from "language per paragraph style" to "language per
  paragraph"; D915's note gets a line pointing here. Where a person states a language (menu, context menu) is part of
  How glosses look in composes.
