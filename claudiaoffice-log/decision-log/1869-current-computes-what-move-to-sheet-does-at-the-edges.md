---
id: D1869
title: "What Move to Sheet does at the edges: no source, no room, something in the way, the menu entry, selection and undo"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: the catalogue of chart kinds (E6.33, task #606 slice D, branch e6-33-move-to-sheet)"
supersedes: []
superseded-by: []
---

# D1869 · What Move to Sheet does at the edges

Completes D1867.

- **Gone** is only a name that no longer exists, also one that was renamed (D609). A `SQL()` result that fails at the
  moment is not gone: the cell of its query stands for its cells.
- **Which sheet when the source is gone.** The nearest to the left of the slide, slides in between not counting; with
  none, the nearest to the right. In a workbook with no sheet at all the entry is greyed with "This workbook has no
  sheet."; no sheet is made.
- **Where on that sheet.** One empty column to the right of what is written there, in row 1; A1 on an empty sheet.
- **Room** means that the whole chart can be seen in the sheet as the web client shows it (10,000 rows by 702 columns).
  Without it beside the source: one empty row below the source, as far to the left as the whole chart needs. With no
  room there either: at the source's first cell, over it.
- **In the way.** Cells: the chart floats over them, as an inserted chart does. Objects: it goes in front of them; only
  when an object hangs at exactly that cell does it step one row down and one column right until a cell is free.
- **Afterwards** the sheet has the focus and the chart is selected and in view.
- **Undo** when a colleague has since taken the slide's name, or has emptied and so removed the slide that had stayed,
  is refused in words, and nothing changes. The slide does not come back under another name.
- **The entry** is `edit.move-to-sheet`, "Move to Sheet" (German "Auf Blatt verschieben"), last in the object menu, for
  editors and owners, in a context menu of its own, "Chart on a Slide", the sister of "Chart on a Sheet"; no key yet, as
  "Move to Slide" has none (D1475), and no new condition of D1601. It is not offered for a member of an object group.
- **The history line** is "Move to sheet", in English as every history label is (UX-22).
- **A chart with several subplots** goes by the source of the first.

**Notes.** The owner accepted the twelve proposals of `move-to-sheet.review.md` on 2026-12-03, among them the mark
`@must-not-break:E6.33` on the scenario "The chart is beside its cells and is the chart it was". The last column is XFD,
but the web client shows a sheet to ZZ only, and a chart beyond it could not be seen: hence the bound on "room".
