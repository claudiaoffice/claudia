---
id: D2507
title: "Fill reaches the anchor's near edge, Stretch its far edge"
status: current
applies-to: creates
date: 2026-12-11
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-11)"
supersedes: []
superseded-by: []
---

# D2507 · Fill reaches the anchor's near edge, Stretch its far edge

**The arrange bar's *Fill* and *Stretch*, across or down, make each selected object larger towards the anchor, its
other edge kept. *Fill* takes it up to the anchor's near edge, closing the gap; *Stretch* takes it to the anchor's far
edge, so that it spans the anchor too. The anchor does not change.**

* *Fill* leaves an object that already overlaps the anchor in that direction as it is. *Stretch* makes any object span
  both itself and the anchor, so one overlapping it grows on whichever side it falls short.
* Only the one direction changes, as for *Same width* and *Same height* (D2504): an object that keeps its proportions
  (a picture) takes the new width, or height, and the other side follows from its top or left edge.
* A turned object (any turn but upside down) is left as it is: its own frame does not run along the slide. A group
  scales with its members (D1746).
* Fill and stretch always reach the anchor, whatever "relative to" says; while one is previewed the pins show it.

**Notes.** Claude, 2026-12-11, while building task 5 (Taiga #932); approved by the owner on 2026-12-11. From
Efficient Elements: "Fill the gap up to the master", "Stretch to the master's far edge". Filling to the slide's
or the content area's edges was not added: relative to them, fill and stretch still reach the anchor (D2509, D2510).
Rejected: four buttons each, one per side (the side each object lies on says where it grows).
