---
id: D2503
title: "Distributing keeps the outer objects, or the anchor, in place"
status: current
applies-to: creates
date: 2026-12-10
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-10)"
supersedes: []
superseded-by: []
---

# D2503 · Distributing keeps the outer objects, or the anchor, in place

**The arrange bar distributes the selection across (left to right) or down (top to bottom), in the order the objects
lie: by their left edge across, by their top edge down. Only that direction changes.**

* **Evenly**, relative to the anchor or the selection: the first and the last object stay, and the ones between move
  so that all the gaps are the same. Relative to the slide: the first goes to the slide's edge, the last to the
  opposite edge, the rest evenly between.
* **With a fixed gap** typed in slide units: relative to the anchor, the anchor stays and the others line up before and
  after it with that gap; relative to the selection, the first object stays; relative to the slide, the row is centred
  on the slide.
* Gaps are whole slide units; when they cannot all be the same, the first gaps are one unit wider.
* When the objects are wider than the room between the outer ones, the gaps come out negative and the objects overlap,
  as in PowerPoint: what is shown in the preview is what happens.

**Notes.** Claude, 2026-12-10, while building task 3 (Taiga #930); for the owner's review with the spec. Evenly
follows PowerPoint's Distribute Horizontally and Vertically, including "Align to Slide". The anchor staying for a fixed
gap follows D2502: the anchor is the object already in place. Rejected: ordering by centre (an object much wider than
its neighbours would sort differently from what the eye reads as its place).
