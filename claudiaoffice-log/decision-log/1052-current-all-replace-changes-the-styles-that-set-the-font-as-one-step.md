---
id: D1052
title: "Replace… changes the first family of the styles that set the font, as one step; a name that is not here may be typed"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1052 · Replace… changes the first family of the styles that set the font, as one step; a name that is not here may be typed

**Settled by the owner on 2026-11-30 (E3.13 slice i, `mockups/fonts-10-replace-and-notice.svg` B).** Replace… on a row of
Fonts… changes every style that **sets** the font; the styles based on them follow without a change of their own.
Only the **first family** of each style's `font-family` changes: `'Segoe UI', Arial, sans-serif` becomes
`Inter, Arial, sans-serif`, the later fall-backs stay. It is **one step**, undone as one, whose history line counts the
styles: "Segoe UI replaced by Inter in 1 style". A name that is not here may be typed: the document then asks for it
and it is *missing*. From then on the document asks for the new font, and exports write its name. It is a deliberate
edit, not a stand-in. Only editors and owners have it.

**Where.** `claudia_core.plan_replace_font(book, family, by)` plans it as a named `Batch` of `ChangeStyle` steps (as
`plan_delete_style` does for a deletion), from `StyleBook.font_usage()` (D1055); the server method `replace_font`
runs it, and the step that first asks for the new font pins it inside the same history line (D1043).

**Why no command of its own.** A `Batch` with a name already is one history line and one undo, and each `ChangeStyle`
in it already knows how to meet a colleague's change of the same style; a `ReplaceFont` command would repeat both.
