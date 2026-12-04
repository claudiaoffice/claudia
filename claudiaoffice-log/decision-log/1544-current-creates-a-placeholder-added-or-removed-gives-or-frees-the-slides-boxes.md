---
id: D1544
title: "A placeholder added to a layout gives each following slide an empty box; one removed frees the boxes where they stand"
status: current
applies-to: creates
date: 2026-12-04
round: "E10.27 Edit this layout… and New layout…: the architecture (branch `e10-4-templates-and-layouts`; the design is in notes/creates-layout-editor-architecture.md)"
supersedes: []
superseded-by: []
---

# D1544 · Adding or removing a placeholder gives or frees the slides' boxes

Adding a placeholder to a layout, or making an object of the layout one, gives every slide that follows the layout an
empty box bound to it (D1531). Removing a placeholder, or unmarking it, frees the slides' boxes: a box that holds something
stays where it stands as a free object with what it holds, and an empty box goes, as it does when a change on a slide
removes a placeholder for every slide (E10.5). Both are plans (`layout_plans.py`) that build one batch, so one Undo takes
the whole step back.

**Notes.** It is the least surprising reading of "changes apply to all slides at once", what the other office programs
do, and the same as what happens to the slides of a deleted layout (D1533, D1535). Rejected: giving boxes only to slides
made afterwards, which would leave old slides without a place the layout now has.
