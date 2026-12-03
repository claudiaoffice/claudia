---
id: D1873
title: "The ids of a table's columns live in the named range; a SQL() result's column is its name"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: editing and channels (E6.33, task #606 slice A, branch e6-33-channels)"
supersedes: []
superseded-by: []
---

# D1873 · The ids of a table's columns live in the named range; a SQL() result's column is its name

**A named range holds an id for each of its columns.** Retyping a header keeps the id; inserting or deleting columns moves
or removes it. A channel points to a table's column by that id and to anything else by position; with series in rows,
by the row's position (D1862).

**For a `SQL()` result the id is the column's name.** When that name is gone the channel is empty, the panel says so and
suggests `AS`. Nothing is guessed by position.

**Notes.** Settled by the owner on 2026-12-03. A table given other cells, columns of one name and pivot tables are open (Q12, Q15, Q16).
