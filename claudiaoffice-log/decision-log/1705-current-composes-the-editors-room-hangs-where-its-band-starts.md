---
id: D1705
title: "The editor hangs the room an object takes in the paragraph where its band starts"
status: current
applies-to: composes
date: 2026-11-30
round: "Rotation drawn and printed alike (E10.31; UX-51, CODE-115 to CODE-118; branch `rotation-drawn`); agreed with the owner on 2026-11-30"
supersedes: []
superseded-by: []
---

# D1705 · The editor hangs the room an object takes in the paragraph where its band starts

**Changes D1068.** The invisible box that makes the editor's lines go round an object hangs in the paragraph in
which the object's band starts (the last paragraph that starts at or above it), not always in the paragraph the
object hangs from; `measureFloats` says which, and the editor puts the box there. It floats from that paragraph's
top, as tall as the band reaches, and is shaped (`shape-outside: inset(…)`) so that only the band takes room: the
lines above the band, in the same paragraph, stay where they are.

**This lifts D1068's limit 2**: an object in the middle of a paragraph no longer pushes the lines before it down, and
a band may start above the paragraph its object hangs from (D1704). Where two boxes meet in one
paragraph, the later one is shortened from the top by what the browser moved it down, so the two still cover the
two bands. One limit stays: a float takes room from one side of a line (D1068, limit 1).

**Notes.** `shape-outside` is in every browser claudia supports (Chromium, Firefox, WebKit).
