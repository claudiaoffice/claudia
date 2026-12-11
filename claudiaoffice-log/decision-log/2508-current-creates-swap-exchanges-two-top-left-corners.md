---
id: D2508
title: "Swap exchanges two objects' places by their top-left corners"
status: current
applies-to: creates
date: 2026-12-11
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-11)"
supersedes: []
superseded-by: []
---

# D2508 · Swap exchanges two objects' places by their top-left corners

**The arrange bar's *Swap* exchanges the places of exactly two selected objects: each goes where the top-left corner
of the other's box lay. Their sizes and their stacking order stay.**

* With more or fewer than two selected the button is there but does nothing, and says so: "Swap needs exactly two
  objects".
* The box is the one around the outline, as for aligning, so a turned object swaps by what is seen.
* "Relative to" makes no difference.

**Notes.** Claude, 2026-12-11, while building task 5 (Taiga #932); for the owner's review with the spec. Efficient
Elements swaps by a chosen corner or edge and can swap the stacking order too. On slides objects sit in rows and
columns that share their tops and left edges, which the top-left corner keeps. Rejected for now: choosing the corner
or the centre, and swapping the stacking order (Format ▸ Arrange and its stack order are E10.33's).
