---
id: D1926
title: "Series colours follow their cells everywhere at once: the screen, every window, the files, the panel"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: series colours from name cells (E6.33, task #606 slice C, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1926 · Series colours follow their cells everywhere at once: the screen, every window, the files, the panel

**A change of a style's background, or of the style of a name cell, recolours every open chart at once, in every
window, and the preview of an open chart panel.** Nothing is stored for it (D1878), so an undo, a deleted style and a
redaction need nothing of their own: the chart follows what the cells are. A deleted style's cells take the style the
deletion leaves them ("… (kept)" is a person's style and keeps the colour; a built-in one colours nothing).

**xlsx and ods get the colours as they are drawn**, with the marks and the dark outline of D1928. Read back, the colours
come from the cells again; the colours in the file are ignored and are no reported loss. Print is as the screen, marks
and outlines included, with no grey mode. The chart stays on white in dark mode and is drawn as in light mode; styles
never change by themselves.

**The panel says two things only** (D1878), and nothing else shows where a colour comes from: no swatches, no list.
"Profit has the same colour as Cost and is hatched." (dashed for a line, "drawn in another shape" for scatter; German
„Gewinn hat dieselbe Farbe wie Kosten und ist schraffiert.“) and "Cost is hard to see on white." („Kosten ist auf Weiß
schwer zu sehen.“). The legend shows each series as drawn; pointing at a value says its name and value, no colour.

**Notes.** Settled by the owner on 2026-12-04 (answers 6 to 8, then "yes to all" for the review's Q5 to Q7 and Q16 to
Q22). The web client asks for a chart's figure again on the `styles` and `cell_styles` events; a palette change sends
the styles again.
