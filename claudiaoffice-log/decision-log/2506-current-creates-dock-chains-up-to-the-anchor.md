---
id: D2506
title: "Dock moves the objects along until they touch the anchor, the nearest first"
status: current
applies-to: creates
date: 2026-12-11
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-11)"
supersedes: []
superseded-by: []
---

# D2506 · Dock moves the objects along until they touch the anchor, the nearest first

**The arrange bar's *Dock across* and *Dock down* move each selected object along, towards the anchor, until it
touches: those before the anchor (their centre left of or above its centre) end at its near edge, those after it
start at its far edge. Several on one side line up behind each other, the nearest touching the anchor and the next
touching that one, in the order they lay.**

* The anchor does not move, and nothing moves the other way: docking across keeps each object's height on the slide.
* Dock always docks to the anchor, whatever "relative to" says; while it is previewed, the pins show which object that
  is.
* Objects touch by the box around their outline. An object overlapping the anchor is pushed out to its side.
* A line of docked objects that would run off the slide is refused whole, saying that objects stay on the slide: the
  anchor does not move to make room.

**Notes.** Claude, 2026-12-11, while building task 5 (Taiga #932); for the owner's review with the spec. Efficient
Elements' Dock moves the objects "until touching the master". Docking each on its own would pile several on one side
on top of each other; chaining them keeps all of them visible and in the order they lay. Rejected: four buttons, one
for each side of the anchor (the side each object lies on already says where it goes, and the bar is wide enough).
