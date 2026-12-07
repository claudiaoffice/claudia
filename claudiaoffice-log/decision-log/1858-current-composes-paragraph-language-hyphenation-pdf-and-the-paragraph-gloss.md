---
id: D1858
title: "Stated languages in composes: paragraphs are hyphenated by theirs, a few words are not hyphenated, the PDF keeps the document's; the paragraph gloss comes with E17.7"
status: current
applies-to: composes
date: 2026-12-06
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1858 · Stated languages in composes: paragraphs are hyphenated by theirs, a few words are not hyphenated, the PDF keeps the document's; the paragraph gloss comes with E17.7

**A paragraph stated in a language is hyphenated by that language's patterns. A few words stated in a language other
than their paragraph's are not hyphenated at all, until a later story hyphenates each stretch by its own language.
The PDF goes on saying only the document's language (`/Lang` of the catalog); a paragraph's or a few words' language
reaches the PDF with tagged PDF. The paragraph gloss ("This paragraph seems to be English", with "Set its language to
English") is built with E17.7. Format ▸ Language ▸ This Paragraph… and These Words… list the languages the server
has a package for, and No language.** Document… keeps offering every language the print preview offers. The two lists
are page popovers opened by one entry each, as Apply Style… is: the menu definition has no data-driven entries.

**Notes.** The owner's answers of 2026-12-06 to the questions before the specs of E17.7 (branch
`e17-7-paragraph-language`). The layout lays out a paragraph with one hyphenator; hyphenating a stretch inside it by
another language's patterns needs runs inside the paragraph's layout, a larger change than E17.7's acceptance is
worth now. Not hyphenating such words is the safe default: a wrong break is worse than none. Stating a language
inside a PDF needs a structure tree (tagged PDF), which is also what BITV asks of the PDF; it is its own story. A
quotation in a language without a package can be stated once its package is installed; until then its words are
read in the paragraph's language. Chosen over: each stretch hyphenated by its own language now; tagging the PDF in
E17.7; the paragraph gloss as a story of its own; listing the document's languages first and "Other…"; every
language. Changes E17.7's acceptance in these points (hyphenation of a quotation inside a paragraph). Detail:
`notes/e17-7-architecture.md`.
