---
id: D1844
title: "Language through docx and odt: run, paragraph and style languages map onto stated languages"
status: current
applies-to: all
date: 2026-12-02
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1844 · Language through docx and odt: run, paragraph and style languages map onto stated languages

**Import: the file's default becomes the document language; a paragraph whose words share one language other than
the document's gets it stated on the paragraph; differing words get it on the words; `w:noProof` and `zxx` become "no
language"; a Word or ODF style's language is set on the paragraphs or words that use the style, and the import report
says so. Export: the document language becomes the file default; a paragraph's or words' language becomes `w:lang` on
the runs (docx) or `fo:language` in an automatic style (odt); "no language" becomes `w:noProof` / `zxx`; Word's slot
is chosen by the text's script (`w:val`, `w:eastAsia`, `w:bidi`).** A kept file keeps its untouched parts exactly as
they were, so an untouched style keeps its language.

**Notes.** The one loss: language stated through styles comes back stated per paragraph; Word and LibreOffice show
the same result. Needs CODE-145 and CODE-147 fixed first; fixes CODE-146. The document-specific dictionary travels
only in .claudia files (D1845). Detail: tickets "Word language vs paragraph language" and research "Language in
imported and exported files".
