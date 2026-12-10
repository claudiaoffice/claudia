---
id: D2504
title: "Same width, height or size takes the anchor's, or the largest in the selection"
status: current
applies-to: creates
date: 2026-12-10
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-10)"
supersedes: []
superseded-by: []
---

# D2504 · Same width, height or size takes the anchor's, or the largest in the selection

**The arrange bar's *Same width*, *Same height* and *Same size* give every selected object the width, the height or
both of the anchor. Relative to the selection, and relative to the slide too, they take the largest: the widest width
and the tallest height in the selection, each on its own.**

* Each object keeps its top-left corner; it grows or shrinks to the right and down.
* The size is the object's own frame, not the box around a turned object's outline: a turned box gets the same width as
  the anchor, not the same footprint.
* An object that keeps its proportions (a picture) takes the width asked, and its height follows; for *Same height*
  it takes the height, and its width follows. For *Same size* it takes the width.
* A group scales with its members, as when it is resized by hand (D1746); members of one group are resized in one go,
  and their group is refitted once around them.

**Notes.** Claude, 2026-12-10, while building task 4 (Taiga #931); for the owner's review with the spec. The story
asks for "as large as the anchor (or the largest, relative to the selection)". Making the objects as large as the slide
is *Stretch* and *Fill* (task 5), so relative to the slide these buttons do what they do relative to the selection
rather than fill the slide. Rejected: taking the largest by area for *Same size* (an object both widest and tallest may
not exist; width and height each on their own always do).
