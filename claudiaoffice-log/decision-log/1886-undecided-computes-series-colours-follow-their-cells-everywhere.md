---
id: D1886
title: "Series colours follow their cells everywhere at once: the screen, every window, the files, the panel"
status: undecided
applies-to: computes
date: 2026-12-04
round: "Charts: series colours from name cells (E6.33, task #606 slice C, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1886 · Series colours follow their cells everywhere at once: the screen, every window, the files, the panel

**Draft, waiting for review.** What the owner's answers of 2026-12-04 settle; the rest is asked in
`specs/computes/chart-series-colours.review.md`.

**A change of a style's background, or of the style of a name cell, recolours every open chart at once, in every
window.** Nothing is stored for it (D1878).

**xlsx and ods get the colours as they are drawn**, with the hatch or dash of a clash and the dark outline of a colour
hard to see. Read back, the colours come from the cells again; the colours in the file are ignored and are no reported
loss.

**The panel says two things only** (D1878): that two series have the same background from two styles, and that a colour
has a contrast under 3 to white. No swatches, no list of where each colour comes from.

**Notes.** Read, not run: the web client already asks for a chart's figure again on the `styles` and `cell_styles`
events, and a palette change sends the styles again; the open panel's preview does not yet (review Q22).
