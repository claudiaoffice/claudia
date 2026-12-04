---
id: D1882
title: "A scatter chart sets X, numbers or dates, against Y; each row is a point of its own"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: line, area and scatter (E6.33, task #606 slice B, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1882 · A scatter chart sets X, numbers or dates, against Y; each row is a point of its own

**Channels** (Q8): line and area have bar's Category and Value, so that changing the kind keeps a choice; scatter has
X and Y, and a bar's Value becomes its Y and back.

**Scatter's X is numbers or dates, never texts** (Q9): a text column is not offered. Automatic: the first column if it
holds numbers or dates, else the first column of numbers; Y takes the other columns of numbers. "Sales" gives X Amount,
Y Costs. This departs from D207 for scatter only. Several Y columns are several series over the same X (Q13).

**A row with a text, an error or an empty cell in X or in Y has no point**, and the panel says how many rows have none
(Q10). Rows that share an X are normal and nothing is said of them; for line and area, as for bar, rows that share a
category are drawn as they are and the panel names the pivot table (Q12).

**Split by applies to all three** (Q11, D1871). Line and area join the categories as bar does, a missing pair being a
gap; in a scatter chart each series has only its own rows, nothing is joined.

**Notes.** Accepted by the owner on 2026-12-04. Built: the binder knows how a kind's leading channel lies
(`ChannelDef.along`: steps, time, values) and where each category lies (`Bound.places`); a channel names the one of
other kinds it takes over (`same_as`).
