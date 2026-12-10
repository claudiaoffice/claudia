---
id: D2202
title: "Move Slide: four Edit entries on Ctrl+Alt+Shift and an arrow, Home or End, and dragging a slide tab"
status: current
applies-to: creates
date: 2026-12-10
round: "E10.1 Slide model: moving and removing a slide (branch `claude/e10-1-slide-move-remove-cc6fd6`)"
supersedes: []
superseded-by: []
---

# D2202 · Move Slide: four Edit entries on Ctrl+Alt+Shift and an arrow, Home or End, and dragging a slide tab

**Agreed with the owner on 2026-12-10** (drag and the menu, and the Ctrl+Alt+Shift keys, both as proposed).

**Rule.** The Edit menu of creates has, after Delete Slide:

| Entry | Key | Shown when |
|---|---|---|
| Move Slide Left | Ctrl+Alt+Shift+Left | the slide you are on is not the first |
| Move Slide Right | Ctrl+Alt+Shift+Right | the slide you are on is not the last |
| Move Slide to Start | Ctrl+Alt+Shift+Home | the slide you are on is not the first |
| Move Slide to End | Ctrl+Alt+Shift+End | the slide you are on is not the last |

Left and right, because the slides are tabs in a row under the stage. Ctrl+Shift+Up and Down are Bring to Front and
Send to Back (D2141); Ctrl+Alt+Shift is where Delete Slide's key is (Ctrl+Alt+Shift+8). Alt+Shift alone switches the
keyboard layout on many Linux and Windows desks.

**Dragging.** An editor drags a slide tab along the row and drops it where it is to go; a mark between two tabs shows
the place while dragging. A drop where the tab already is changes nothing. A viewer cannot drag.

Each move is one step (D2201); the slide moved stays the slide shown.
