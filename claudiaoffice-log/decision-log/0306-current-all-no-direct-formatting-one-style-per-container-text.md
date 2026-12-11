---
id: D306
title: "No direct formatting: the text in a container has one style; inline marks are optional, named by purpose and opt-in per slot"
status: current
applies-to: all
date: 2026-11-10
round: "Styles as facets, slots and bundles (styles round)"
supersedes: []
superseded-by: []
---

# D306 · No direct formatting: the text in a container has one style; inline marks are optional, named by purpose and opt-in per slot

**The text in a container (a paragraph, a text box, a shape's label, a cell) has exactly one style; there is no per-word or per-character formatting.** "This word only" does not exist; deviating applies to the whole container (D75, "styles first, deviate second").

**Inline marks are the one deliberate, later exception.** A *mark* is a purpose-named style (Emphasis, Strong, Code) that sets only weight, italics, decoration, font family and palette-role colours (D200) — never a size or a literal colour. Marks are created on purpose in "All styles", never through "this word only", and are opt-in per slot: composes paragraphs may offer them (later); text boxes, shape labels and cells do not. Importing a document maps bold, italic and monospace runs to marks where the slot has them and lists everything else as unmapped (D75, E9.8).

**Notes.** Written in answer to the owner's observation that direct formatting of single words is what makes documents look bad, and that LaTeX keeps content and look apart by making `\emph` the only easy exception. Supersedes the "character styles" item of E9.7, which is replaced by the purpose-named marks; marks are not part of the first implementation.

**Partly superseded** by D379 (2026-11-13): importing a spreadsheet makes provisional styles of its cells' direct formats instead of listing them as unmapped. The rule of no direct formatting stands.

**Wording, 2026-11-21:** "container" here means any part of a document that takes a style, which the glossary now calls a **slot**: every slot has one style. A **container** in the glossary is something else, an object whose content software outside claudia draws (LaTeX, Mermaid). A number format is not direct formatting (D1410).

**Superseded in part, 2026-12-11, by D2241:** marks are now **word styles**, a fourth style kind; small caps and raised/lowered join the properties a word style may set, slant and weight may be relative, and a character has at most one word style. Gone: the name "mark" and "opt-in per slot" (every composes paragraph may hold word styles, with a warning instead). Stands: no direct formatting, no "this word only", word styles made only in All styles, none in text boxes, shape labels and cells.
