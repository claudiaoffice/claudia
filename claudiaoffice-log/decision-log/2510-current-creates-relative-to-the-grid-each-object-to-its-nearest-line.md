---
id: D2510
title: "Relative to the grid, each object aligns to the grid line nearest to it"
status: current
applies-to: creates
date: 2026-12-11
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-11)"
supersedes: []
superseded-by: []
---

# D2510 · Relative to the grid, each object aligns to the grid line nearest to it

**Relative to the grid, aligning moves the chosen edge or centre line of each object to the grid line nearest to it
(50 units apart, E10.15): every object its own line, not one line for all.**

* Halfway between two lines goes to the later one, as a drag snaps. Where the nearest line would put an object off the
  slide, the line on the other side is taken. An object on a line already stays.
* The preview shows a ghost for each object that moves and no line, as there is no one line; the result is said as
  "3 objects aligned at left on the grid".
* It goes by the grid whether the grid is shown or not, and whether the objects snap or not, as snapping does.
* Distributing, stacking and the size commands do as relative to the selection: the grid gives them nothing to go by.
  The distribute buttons are named "… to the selection" then, so their names say what they do.

**Notes.** Claude, 2026-12-11, while building task 6 (Taiga #933); for the owner's review with the spec. Rejected:
one line for all (the grid line nearest the anchor's edge), which is *align to the anchor* followed by a snap and
moves objects far; spacing a distribution in whole grid steps, which would break *evenly* on most selections.
