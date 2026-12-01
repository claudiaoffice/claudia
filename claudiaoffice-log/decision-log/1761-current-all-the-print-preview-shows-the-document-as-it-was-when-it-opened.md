---
id: D1761
title: "The print preview shows the document as it was when it was opened; only her own page setup lays it out again"
status: current
applies-to: all
date: 2026-12-01
round: "UX-103: the print preview narrows the menus and keeps its pages (branch ux-103-print-preview-menus)"
supersedes: []
superseded-by: []
---

# D1761 · The print preview shows the document as it was when it was opened; only her own page setup lays it out again

**When A opens the print preview, its pages are frozen at the document as it is then.** Another person's change, B's,
does not reach A's pages; what A prints or saves as PDF is what A sees. When A closes the preview, her document view
shows B's changes; when she opens the preview again, the pages show them too.

**A's own page setup, layout, language and sheet setups still lay the frozen content out again**, and still go to the
document for everybody (D917). B's change of the page setup does not reach A's preview either: the preview keeps what A
had and chose.

**The preview says when the document moved:** "The document has changed since you opened this preview. Close and
reopen to see it.", in its `role=status` region, so a screen reader announces it. Moved means: a step arrived after the
preview opened that someone else made. Her own steps (all she can make while the preview is open, D1762) are not. A
viewer is told no steps (D1261) and cannot change how a document prints: for her, any new revision is someone else's.

**How (the print sources, `lib/print/source.ts`, `lib/print/frozen.ts`):** `PrintSource.freeze()`, called by the preview
when it opens, takes a copy of what the pages are made from: the paragraphs, styles and lists of a text, the slide
document and its pictures of a presentation, and the page, language and print setups of each; `layOut` reads the copy.
A workbook is copied as it is first laid out for each choice of the bar (this sheet, the selection, the workbook), with
its chart pictures; her sheet setups are put on the copy each time. `moved()` compares the steps since the freeze.

**Notes.** Agreed with the owner 2026-12-01 (UX-103). A workbook choice first made after B's change (the whole workbook,
asked for only after B typed) is laid out from the session as it is then: the copy is taken when it is first needed,
not of every sheet when the preview opens, which would load every cell of a large workbook for a preview that may
show one sheet. In composes, the text's objects (text
boxes, shapes, pictures) are fetched once, right after the freeze (`prepare`), as before: a change of another person
in that moment can reach the pages, and the preview then says the document moved. The copy is let go when the
preview closes (`thaw()`).
