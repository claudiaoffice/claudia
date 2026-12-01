# Language in imported and exported files

Type: research
Status: claimed
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

What do `.docx` and `.odt` (and `.xlsx`/`.ods`, `.pptx`/`.odp` for later) record about the language of text and about
proofing, and what does Claudia's import/export already read and write? Look at OOXML `w:lang` (val, eastAsia, bidi)
on runs and styles, `w:noProof`, the document's custom dictionaries and "ignored words"; ODF `fo:language` /
`fo:country` / `style:language-asian` on text and paragraph properties and the `noProof`-like equivalents; and the
repo's `claudia-odf-io/language.py`, `claudia-composes-io` and E9.27's paragraph-style language. Which of these a
round trip must keep so a Word or LibreOffice user sees no change.
