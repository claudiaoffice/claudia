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

**Notes.** Settled by the owner on 2026-12-03; the rest accepted 2026-12-04. Every named range has ids for its columns, only a
table's are used. A table given other cells keeps the id of a column that is still on the same column of the same sheet; no
id is used twice, and none is found by a header. The ids read "#1", so that none is the name of a column of a query. Columns
of one name in a result, without regard to case, cannot be chosen; automatic draws them. Purposes of columns go with them.

**A chart points to its name by the id of the name**, so it survives a new name; a name that is deleted and made anew is
another one. Supersedes D609 in part.
