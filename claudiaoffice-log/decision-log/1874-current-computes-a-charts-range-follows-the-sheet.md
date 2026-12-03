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

**Notes.** Settled by the owner on 2026-12-03. Positions that channels hold move with it (D1862). Undo past a colleague's change of the chart is open (Q17).
