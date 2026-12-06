---
id: D2102
title: "A note's place in computes is a sheet's range, in creates an object or a slide; sharing follows pasting"
status: current
applies-to: all
date: 2026-12-06
round: "E16.7 Scrapbook (branch e16-7-scrapbook-panel)"
supersedes: []
superseded-by: []
---

# D2102 · A note's place in computes is a sheet's range, in creates an object or a slide; sharing follows pasting

1. **In computes a note is pinned to the cells selected**, kept as the sheet and the range in A1 form ("Sheet1!B2:C4").
   The sheet is kept by its id, so renaming it keeps the pin.
2. **The range keeps its address** when rows or columns are inserted above or before it; it does not follow the cells.
   Following them needs the named-range machinery and comes later.
3. **In creates a note is pinned to the object selected**, or, with nothing selected, to the slide on show. Words
   selected in a text box pin the box.
4. **No flags in computes and creates** in this version; the ring on a note's row and Go find its places. composes
   shows them in the margin.
5. **Sharing in computes** puts the text in from the selected cell, a line to a row and a tab to a column, as a paste
   does, and a picture at that cell as Insert ▸ Image does. With a slide on show in computes, a picture goes onto the
   slide, and text is refused with "Select a cell to share the note into."
6. **Sharing in creates** makes a new text box with the note's words on the slide on show, in one step; a picture is
   placed as Insert ▸ Image does.

**Notes.** The owner accepted the six proposed answers of the review of
`specs/workflow/scrapbook-in-sheets-and-slides.feature` on 2026-12-06. With D1108 (a place is an element and, if any, a
quote) and D1923 (sharing is a copy, as an ordinary edit).
