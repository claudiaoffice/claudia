---
id: D1874
title: "A chart's range follows inserted and deleted rows and columns like a formula"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: editing and channels (E6.33, task #606 slice A, branch e6-33-channels)"
supersedes: []
superseded-by: []
---

# D1874 · A chart's range follows inserted and deleted rows and columns like a formula

**A chart's range moves, grows and shrinks with the edits of its sheet.** When all its cells are deleted the chart is empty
and says so. Undo restores exactly what it read.

`test_a_charts_range_does_not_follow_a_structural_edit` pinned the opposite (E6.6) and turns round.

**Notes.** Settled by the owner on 2026-12-03; the rest accepted 2026-12-04. Positions that channels hold move with it (D1862).
Undoing a deletion gives a chart back what it read and keeps everything else a colleague has said of it; a chart the
colleague gave other cells, or other channels, keeps those. Undoing a change of a chart after a colleague's edit gives the
old cells where they are now. Where that cannot be said (the undone chart points to rows of a table, whose cells only the
document knows) the undo is refused rather than show another row. A sheet a chart reads is not removed; the refusal names
the chart (UX-120), and one whose cells are gone no longer holds its sheet.
