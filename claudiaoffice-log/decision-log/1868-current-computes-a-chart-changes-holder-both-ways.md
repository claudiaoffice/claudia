---
id: D1868
title: "A chart changes holder between a sheet and a slide both ways, by a chart step"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: the catalogue of chart kinds (E6.33, task #606 slice D, branch e6-33-move-to-sheet)"
supersedes: []
superseded-by: []
---

# D1868 · A chart changes holder between a sheet and a slide both ways, by a chart step

**A chart may move from a sheet to a slide and from a slide to a sheet. Nothing else changes holder: no other kind of
object, and no chart from one sheet to another or from one slide to another.** The move off a slide is one `Batch` built
in `chart_steps` (D1472) together with the removal of a slide left empty; the wire's `move_object` goes on keeping an
object on its own tab.

**Notes.** Follows from D1867. Supersedes D1471 in part: "computes allows a sheet → slide move only".
`WorkbookModel.may_change_holder` has let a chart go both ways since E6.31, since the undo of "Move to Slide" is a move
back, so the rule of the model stays and only its words change. Checked 2026-12-03 by running the commands: a bare
`MoveObject` off a slide leaves an empty slide, which is why the step must bring the removal.
