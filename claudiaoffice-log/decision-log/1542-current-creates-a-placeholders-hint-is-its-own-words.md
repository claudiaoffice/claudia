---
id: D1542
title: "A text placeholder's hint is its own words; a picture placeholder's hint is a fixed word"
status: current
applies-to: creates
date: 2026-12-04
round: "E10.27 Edit this layout… and New layout…: the architecture (branch `e10-4-templates-and-layouts`; the design is in notes/creates-layout-editor-architecture.md)"
supersedes: []
superseded-by: []
---

# D1542 · A placeholder's hint is its own words

The hint of a text placeholder ("Click to add text") is the text the layout's placeholder holds. The slide's bound copy
(D1531) starts empty, so only the layout shows the hint. Making a text box a placeholder therefore changes one thing,
its purpose (D1532). A picture placeholder has no words: its hint is a fixed word by kind ("Picture", in the person's
language), and the panel has no hint field for it.

**Notes.** Rejected: a `hint` field on `SlideAnchor`, a change of the document format, with an export-format step, for one
line of text.
