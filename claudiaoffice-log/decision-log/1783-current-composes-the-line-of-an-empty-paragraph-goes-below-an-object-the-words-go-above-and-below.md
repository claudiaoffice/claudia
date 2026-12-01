---
id: D1783
title: "The line of an empty paragraph goes below an object the words go above and below"
status: current
applies-to: composes
date: 2026-12-01
round: "UX-104: writing on after whatever ends a composes text (branch ux-104-end-of-text)"
supersedes: []
superseded-by: []
---

# D1783 · The line of an empty paragraph goes below an object the words go above and below

**Decided 2026-12-01** (the owner, UX-104 and question 8 of its review).

An empty paragraph that an object hangs from with the wrap *above and below* (D1061) has its line, and so the caret,
below the object, where its first word will be. Before, the line (a `<br>` 0 px wide) fitted beside the float of the
object (D1068) and the caret was drawn at the object's top-left corner, under it (BITV 2.4.7: the focus must be
visible). With the wrap *around*, the line stays beside the object, where words would be.

**How.** The empty paragraph holds a line holder 1 px wide after its floats, which cannot fit beside a float as wide
as the paragraph; the caret of an empty paragraph is put after its floats.
