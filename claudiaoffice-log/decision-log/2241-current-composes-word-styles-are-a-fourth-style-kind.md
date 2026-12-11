---
id: D2241
title: "A word style is a style of a fourth kind, put on some words of a composes paragraph; a character has at most one"
status: current
applies-to: composes
date: 2026-12-11
round: "Word styles (grilling of 2026-12-11; E9.35; branch claude/inline-marks-concept-f334da)"
supersedes: []
superseded-by: []
---

# D2241 · A word style is a style of a fourth kind, put on some words of a composes paragraph; a character has at most one

**A word style is a named style, defined by its purpose like every other style, of a fourth style kind beside paragraph,
box and outline.** It holds only part of the text facet: weight, slant, decoration, font family, small caps
(`font-variant`), raised and lowered (`vertical-align: super/sub`, at the typesetter's own sizes) and palette colours
(D200). Never a size, a literal colour, letter-spacing or a background. **Slant and weight may be relative** ("the
opposite slant", "one step bolder"), so a word style stands out from the paragraph around it whatever that paragraph's
style is, as `\emph` does in LaTeX; every other value is fixed.

**Styled words** — a stretch of a paragraph that takes one word style — are a slot of their own (glossary), so D304
holds unchanged: they read only the word-style part of the text facet, the paragraph's slot reads the rest. **A
character has at most one word style**; word styles never stack. Bold italic is a word style of its own (say "Strong
emphasis"), made on purpose or by an import, never by putting Strong on Emphasis. Styled words are not authorship: they
are kept beside it, on the runs, as the language of a few words is (E17.7), so that they follow every edit, split,
join and undo the way authorship does.

**Where.** Every composes paragraph may hold word styles; the style editor warns when a word style would look the same
as a paragraph style it can sit in (Strong in an already bold heading). Text boxes, shape labels and cells have none
(D306).

**Built-ins.** Emphasis (relative slant), Strong (bolder), Code (monospace), Foreign word, Small caps, Raised, Lowered
and Link (accent colour and underline; links themselves are a later story, the look is built now). Built-ins are never
deleted, only hidden. There is no Underline word style: underline belongs to Link.

**Making and keeping few.** A new word style is made only in All styles, never from a selection; there is no "this
word only" (D306). Past **six** word styles in use in a document (built-ins counted, Link and unused ones not), All
styles and the "to name" list say that documents read better with few word styles, list the least used and offer
"Merge into…". Deleting a word style in use asks for a replacement, "None" allowed (D226).

**In CSS** (`CSS_VERSION` 5): small caps are `font-variant-caps: small-caps`, raised and lowered
`font-variant-position: super` and `sub` (``vertical-align`` is a cell box's already), all in the text facet, so a
paragraph style may set them too; the opposite slant is `font-style: opposite`, which only a word style may ask for and
which is made `italic` or `normal` against the paragraph before any CSS reaches a browser, as a palette role is
(D200); one step bolder is CSS's own `font-weight: bolder`. The slot `paragraph."styled words"` takes word styles
only, and a word style fits no other slot.

**Notes.** Supersedes D306 in part: D306's *marks* are word styles, and small caps and raised/lowered join the
properties it allowed; the rest of D306 stands. "Mark" and "markup" were rejected as names: "markup" is the repo's word
for file markup and Word's name for tracked changes, and "mark" sits next to the glossary's **Marker**. Relative slant
and weight were chosen over fixed values so that Emphasis inside an italic Quote stays visible. Stacking was rejected
because it is where crowded looks come from, and one style per character mirrors one style per slot. A per-paragraph-
style allow-list of word styles was rejected for the cheaper warning. Links, footnotes, formulas, citations and
references are not word styles: they say what words are or point to, and are fields or objects (D2186, E9.30).
Keeping the word style on the runs (amended 2026-12-11, with the owner) was chosen over a list of styled stretches of
its own because the runs already follow every edit, split, join, undo and replica, which a second list would have to
repeat and could drift from; the glossary's **Run** stays "who wrote it", since that is what a run is, whatever else
is kept beside it.
