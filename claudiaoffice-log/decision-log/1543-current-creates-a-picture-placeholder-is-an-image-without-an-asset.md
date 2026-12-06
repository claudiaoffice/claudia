---
id: D1543
title: "A picture placeholder is an image object without an asset, and nothing draws it in a presentation"
status: current
applies-to: creates
date: 2026-12-04
round: "E10.27 Edit this layout… and New layout…: the architecture (branch `e10-4-templates-and-layouts`; the design is in notes/creates-layout-editor-architecture.md)"
supersedes: []
superseded-by: []
---

# D1543 · A picture placeholder is an image without an asset

A picture placeholder is an image object whose `ref` is `None`. The canvas draws its dashed frame and hint (D1542) only
in the layout editor; the drawing of a slide, the slide show, print and the exports skip it. `is_empty` is true for an
image without an asset, so "empty means nothing a person put there" holds for every kind.

**Notes.** Rejected: a rectangle shape standing in for the picture, which would draw a box where nothing was put. Every
reader of images has to be checked for a missing asset; that is the first step of the work.
