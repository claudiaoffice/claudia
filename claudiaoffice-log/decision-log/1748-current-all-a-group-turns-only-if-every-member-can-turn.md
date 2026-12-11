---
id: D1748
title: "A group turns only if every member can turn; a turned group cannot take a chart or a table"
status: current
applies-to: all
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1748 · A group turns only if every member can turn; a turned group cannot take a chart or a table

**A chart and a table do not turn (D1021, D1224), so a group that holds one, at any depth, does not turn:** it has no turn handle, Rotate and Rotate by… are not offered (D1600), the turn key says "A group with a chart does not turn." ("…with a table…"), and the server refuses the same. **A turned group cannot take a chart or a table:** a drop, a paste or an import that would put one into a group turned at any level is refused ("A turned group cannot hold a chart.", "…a table."; turn it upright first). Grouping a chart with a turned object is allowed: the group starts upright and the object keeps its turn; when the chart leaves, the turn handle returns at the group's angle. One check on the server (`check_group`) refuses every path; the web hides the handle and the entries from the same rule.

**Notes.** Approved by the owner 2026-12-01, after his point that charts cannot be rotated; holds for every app's object layer. The wording was proposed and accepted with `groups.review.md`.
