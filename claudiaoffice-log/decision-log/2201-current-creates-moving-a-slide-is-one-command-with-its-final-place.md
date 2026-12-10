---
id: D2201
title: "Moving a slide is one command that carries the slide's final place"
status: current
applies-to: creates
date: 2026-12-10
round: "E10.1 Slide model: moving and removing a slide (branch `claude/e10-1-slide-move-remove-cc6fd6`)"
supersedes: []
superseded-by: []
---

# D2201 · Moving a slide is one command that carries the slide's final place

**Rule.** `creates.MoveSlide(id, at)` puts the slide `id` at place `at` (counted from 0) in the order of the
presentation; the other slides keep their order. Its inverse is `MoveSlide(id, <the place it had>)`, so a move is one
step in the history and one undo. `at` is the final place, not a distance, as every command carries final values: a
replay, a colleague's view and an undo all end the same way. A place outside the presentation, an unknown slide or a
move to the place the slide already has is refused (a move that changes nothing is not a step of the history).

What follows the order follows a move by itself: slide numbers, numbered slide titles and an agenda (the structure
version changes, as when a slide comes or goes), and the slides list of every view (`SlidesChanged`).

**Working together.** Undoing my move is refused when a colleague moved or removed the same slide after me (my undo
would overwrite their order, or the slide is gone); a colleague's work on other slides does not stop it. The server's
`move_slide` refuses a place the presentation does not have at the time of the request.

**Removing a slide** stays as it was built in E10.5 (`remove_slide`, D1536): the slide with everything on it, its notes
and planned time, in one step; a presentation keeps at least one slide.
