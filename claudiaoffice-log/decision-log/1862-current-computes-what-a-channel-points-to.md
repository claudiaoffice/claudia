---
id: D1862
title: "A channel points to a table's column by its id, and to any other cells by position"
status: current
applies-to: computes
date: 2026-12-02
round: "Charts: the catalogue of chart kinds (E6.33, task #605, branch e6-33-charts)"
supersedes: []
superseded-by: []
---

# D1862 · A channel points to a table's column by its id, and to any other cells by position

**In a table, a channel holds the stable id of a column; in any other range, the position of the column in the source.**
A range with "First row is a header" is still read by position. With series in rows a channel holds the position of the
row, for a table too. The person always sees the header or the row's label, where there is one. A channel whose column
was deleted is empty and the panel says so, as a chart of a deleted name is (D609).

**A concept that may own a colour is a named range or a column of a table**, known by its id, never by its header text.

**Notes.** Settled by the owner on 2026-12-02 (grilling Q11, Q12, Q15). Column ids, overriding a channel, the colour of
a concept, and positions and ranges that follow inserted and deleted columns and rows are #606; in #605 every list of
channels is empty. Not chosen: header text, because two unrelated "Total" columns would be one concept and retyping a
header would break a chart (D602).

**Superseded in part, 2026-12-04, by D1878:** there are no concepts; a series takes the background of its name cell.

**Built on, 2026-12-03, by D1873 and D1874:** where the ids of columns live, `SQL()` results, and ranges that follow.
