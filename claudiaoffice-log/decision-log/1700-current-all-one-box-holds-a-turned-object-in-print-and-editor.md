---
id: D1700
title: "One function says which box holds a turned object, for print and for the editor alike"
status: current
applies-to: all
date: 2026-11-30
round: "Rotation drawn and printed alike (E10.31; UX-51, CODE-115 to CODE-118; branch `rotation-drawn`); agreed with the owner on 2026-11-30"
supersedes: []
superseded-by: []
---

# D1700 · One function says which box holds a turned object, for print and for the editor alike

**The box that holds a turned object (its frame turned about its centre, rounded out to whole units) is computed by
one function of the layout library, `turnedBounds(frame, rotation)` in `layout/src/display/turning.ts`, from the same
integer table of sines as the display list (`angles.ts`, D910).** The web's `turning.ts` re-exports `turnedExtent`
from there instead of keeping its own table, so print, the print preview and the editor measure the same box.

**The server keeps its own copy** (`claudia_core.turning.turned_extent`), because it judges a slide's outline itself
(D1022). A test of the layout library reads the Python table and its cases and fails when the two differ in one digit.

**Notes.** Before this there were three tables of sines (web, layout, server); the web's and the server's were pinned
by hand-worked cases only. The box is symmetric about the frame's true centre and rounded outwards, so it never holds
less than what is drawn.
