---
id: D1871
title: "Split by is one optional channel, done in the binder for every kind"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: editing and channels (E6.33, task #606 slice A, branch e6-33-channels)"
supersedes: []
superseded-by: []
---

# D1871 · Split by is one optional channel, done in the binder for every kind

**"Split by" makes one series of each value of a column**, for data with one row for each observation. It is one optional
channel, done in the binder, so no kind has code for it. It excludes several value columns.

**Notes.** Settled by the owner on 2026-12-03; the rest accepted 2026-12-04. All series of a split have the same categories, in
the order they first appear; a combination that does not occur goes by the rule for missing values. An empty cell makes the
series "(empty)". A split makes at most 64 series, as many as look different (D1864): more is refused in words, and a chart
that is there says it. The series are coloured by position (D1878).
