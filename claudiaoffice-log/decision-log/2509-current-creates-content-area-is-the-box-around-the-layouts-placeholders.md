---
id: D2509
title: "The content area is the box around the placeholders of the slide's layout"
status: current
applies-to: creates
date: 2026-12-11
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-11)"
supersedes: []
superseded-by: []
---

# D2509 · The content area is the box around the placeholders of the slide's layout

**Relative to the content area, the arrange bar takes the box around the outlines of the placeholders of the layout
the slide follows, and uses it as it uses the slide: aligning goes to its edges and centre lines, distributing evenly
goes from edge to edge of it, a fixed gap and a stack are centred in it.**

* A layout has no margins of its own; its placeholders are where its template puts the content, so their box is the
  margins the template gives. It follows the layout as it is edited, and another layout when the slide changes layout.
* A layout without placeholders (the basic one) has no content area: the bar then goes by the slide.
* While the objects line up with the content area, it is outlined, dashed, on the slide.
* Same width, height or size, dock, fill, stretch and swap do as relative to the slide (D2504–D2508).

**Notes.** Claude, 2026-12-11, while building task 6 (Taiga #933); for the owner's review with the spec. Rejected: a
margin stored with each layout or template (nothing holds one yet, and the pptx and odp files read in have none); the
box around the placeholders of every layout of the deck (one margin for all slides, but the slide's own layout is
what a person sees under it). A layout with only a title gives the title's box, which is narrow at the bottom; if that
proves a nuisance, the next step is the box around every layout's placeholders.
