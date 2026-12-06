---
id: D1545
title: "The object methods take a layout id in the place of a slide id"
status: current
applies-to: creates
date: 2026-12-04
round: "E10.27 Edit this layout… and New layout…: the architecture (branch `e10-4-templates-and-layouts`; the design is in notes/creates-layout-editor-architecture.md)"
supersedes: []
superseded-by: []
---

# D1545 · The object methods take a layout id

A layout is a holder of objects like a slide (D1530). The protocol's methods that add, move, size, turn and style
objects accept a layout id where they take a slide id. The parameters keep their names (`slide`), so no client that
sends a slide id is touched.

**Notes.** Rejected: a second set of methods for layout objects, twice as many methods to keep in step for no difference
in what they do.
