---
id: D1867
title: "Move to Sheet puts a chart on a slide beside its source, in one step"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: the catalogue of chart kinds (E6.33, task #606 slice D, branch e6-33-move-to-sheet)"
supersedes: []
superseded-by: []
---

# D1867 · Move to Sheet puts a chart on a slide beside its source, in one step

**The object menu of a chart on a slide offers "Move to Sheet", the counterpart of "Move to Slide" (D1472, D1475).**

- **Where.** On the sheet of its source, one empty column to the right of the source's cells, level with their first
  row. If the source is gone: on the nearest sheet to the left of the slide.
- **How.** 480 × 300, the size an inserted chart has. The sheet is shown afterwards. The place and size the chart may
  once have had on a sheet are not remembered.
- **One undo step.** The chart keeps its name and what it reads. A slide left empty goes with it (D1472), and undo
  brings it back; a slide with other objects stays.

**Notes.** Settled by the owner on 2026-12-03; answers UX-119. What these answers leave open is in
`specs/computes/move-to-sheet.review.md`, and is added here once answered. Only a name can be "gone": a sheet that a
chart's range is on cannot be removed (`RemoveSheet`).
