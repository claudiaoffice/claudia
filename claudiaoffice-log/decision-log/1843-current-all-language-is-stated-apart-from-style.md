---
id: D1843
title: "A language is stated apart from style: for the document, a paragraph or cell, or a few words"
status: current
applies-to: all
date: 2026-12-02
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1843 · A language is stated apart from style: for the document, a paragraph or cell, or a few words

**A person states what a text is written in for the whole document (the base, D915), for a paragraph (later a
computes cell or range, a creates text box), or for a few words; the most specific statement wins. A Style never
states a language, just as it never holds a Number format. "No language" means never checked, and differs from "no
language stated" (unknown).** The language the detector finds for a word is used by the glasses only: it is never
stored and never changes hyphenation, the PDF or an export. When the detector is sure a paragraph is in another
language than stated, the spelling glasses leave one paragraph gloss with the alternative "Set its language to …".
The entries sit at Format ▸ Language (Document… / This paragraph / These words / No language) and in the context menu
as "Language of these words".

**Notes.** Changes the plan of E9.27 ("language per paragraph style") and D915's note, which left a language per
paragraph style for later. D454 uses `zxx` for "unknown"; "no language" now takes `zxx` and `w:noProof` on export
(D1844). Glossary: Language. Detail: ticket "Word language vs paragraph language".
