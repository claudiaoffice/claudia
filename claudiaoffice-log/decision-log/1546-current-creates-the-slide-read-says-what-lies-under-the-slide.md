---
id: D1546
title: "The slide read carries under: the layout objects drawn beneath the slide"
status: current
applies-to: creates
date: 2026-12-04
round: "E10.27 Edit this layout… and New layout…: the architecture (branch `e10-4-templates-and-layouts`; the design is in notes/creates-layout-editor-architecture.md)"
supersedes: []
superseded-by: []
---

# D1546 · The slide read says what lies under the slide

The `slide` read gains a field `under`: the objects of the slide's layout that are not placeholders
(`layout_objects_of`, D1534), in painting order. The canvas, the slide show and print in the web page all draw from this
read, so they draw `under` first and the slide's own objects over it. The desktop clients show the same page.

**Notes.** Which layout objects show on a slide is the server's rule, as it already is for the exports. Rejected: a
separate read of the layout, which would take more requests and move that rule into the page.
