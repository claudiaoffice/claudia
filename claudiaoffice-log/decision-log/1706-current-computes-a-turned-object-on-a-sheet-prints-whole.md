---
id: D1706
title: "On a sheet the box that holds a turned object decides what prints; the frame is what is drawn"
status: current
applies-to: computes
date: 2026-11-30
round: "Rotation drawn and printed alike (E10.31; UX-51, CODE-115 to CODE-118; branch `rotation-drawn`); agreed with the owner on 2026-11-30"
supersedes: []
superseded-by: []
---

# D1706 · On a sheet the box that holds a turned object decides what prints; the frame is what is drawn

**Computes' print keeps two rectangles of every object: its frame, from which it is drawn and turned, and the box
that holds it turned (D1700), which decides the used range, whether a page has something on it, and which pages the
object is drawn on.** Where a page cut runs through the box, each page shows its part of the object, turned. A box
that reaches above row 1 or left of column A is cut at the sheet's edge, with no note: the printed part starts at A1
(owner, 2026-11-30, architecture question 2).

**Notes.** CODE-118: the frame alone decided all of it, so a turned picture's corner below its frame was cut flat.
