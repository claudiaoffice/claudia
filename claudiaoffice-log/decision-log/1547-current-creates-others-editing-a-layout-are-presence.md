---
id: D1547
title: "Who else edits a layout is presence, with the layout's id as the region"
status: current
applies-to: creates
date: 2026-12-04
round: "E10.27 Edit this layout… and New layout…: the architecture (branch `e10-4-templates-and-layouts`; the design is in notes/creates-layout-editor-architecture.md)"
supersedes: []
superseded-by: []
---

# D1547 · Others editing a layout are presence

The band of the layout editor says how many others are there ("1 other here"). It counts the people whose presence has
the layout's id as its region, through the existing `presence` method. Nobody locks a layout; object locks come with E10.6.

**Notes.** Rejected: a mechanism of its own for layouts; presence already says where people are.
