---
id: D2501
title: "An arrange command is refused whole when someone else holds one of its objects"
status: current
applies-to: creates
date: 2026-12-10
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-10)"
supersedes: []
superseded-by: []
---

# D2501 · An arrange command is refused whole when someone else holds one of its objects

**An arrange command (align, distribute, same size, stack, dock, fill, stretch, swap) that would move or resize an
object another person holds (D82) is refused as a whole: nothing moves, and the person is told which object is held
and by whom.** It is not carried out for the other objects with the held one left out of line.

**Notes.** The owner, 2026-12-10. A selection leaves out what a colleague holds when it is made (`selectFree` in
`SlideCanvas.vue`), so this guards the moment between selecting and applying, and the server checks it again when the
command arrives. Half an alignment is worse than none: the slide would look arranged while one object is not, and
nobody would know why. The same rule is the starting point for a linked move in E10.39.
