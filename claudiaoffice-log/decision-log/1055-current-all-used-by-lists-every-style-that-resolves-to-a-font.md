---
id: D1055
title: "Used by lists every style that resolves to a font, hidden ones too, and says which sets it and which inherit it"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1055 · Used by lists every style that resolves to a font, hidden ones too, and says which sets it and which inherit it

**Settled by the owner on 2026-11-30 (E3.13 slice i, `mockups/fonts-10-replace-and-notice.svg` C).** The Used by column
of Fonts… names every paragraph style whose resolved first family is the font: the styles that set it and those that
only inherit it, hidden ones and ones nothing has too. Each says "sets Inter" or "based on Body text", and each name
opens Edit… for that style (All Styles… with its editor open). Creates and computes have no text style of their own:
their paragraph styles are those of text boxes, shapes and cells, and only a paragraph style can hold a font (D312).

**Where.** `claudia_core.StyleBook.font_usage()`, once for every client (a second walk in a client would drift);
`StyleBook.font_families()`, what a document asks the server for (D1306), is now its keys. `fonts_in_document` gives
each row `used_by` as `{style, name, sets, based_on}`.

**Also in the rows.** A *missing* font's `stand_in` is now the font of its style's list it is drawn in (the next family
the server has, or the font of its generic family), so the row can say "Inter: widths differ"; `stays_on_server` marks
a font of a *This server* collection.
