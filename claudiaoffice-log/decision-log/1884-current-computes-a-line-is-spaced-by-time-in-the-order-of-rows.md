---
id: D1884
title: "A line along dates is spaced by time and drawn in the order of the rows; other categories are one step each"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: line, area and scatter (E6.33, task #606 slice B, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1884 · A line along dates is spaced by time and drawn in the order of the rows; other categories are one step each

**Markers** (Q16) are an option of line, off. A value with no neighbour (one row, between gaps) is always a dot:
Plotly draws nothing of it otherwise.

**Spacing along X** (Q18): dates are spaced by time and labelled as the cells show them (D1872), as LibreOffice's date
axis does. Texts and numbers are one step per row, as in a bar; spacing by value is what scatter is for. A time of day
is a number (D1872): one step per row in a line, by value in a scatter; there is no axis of times (Q29).

**Dates out of order are drawn in the order of the rows** (Q19), so the line goes back; the panel says that the dates
are not in order and that sorting the table by them draws the line from left to right. LibreOffice does the same.

**Scatter's "Lines"** (Q20) is off; on, the points are joined in the order of the rows.

**Notes.** Accepted by the owner on 2026-12-04. Built: the first and last date have room beside them, and at most 12
dates are written under the axis (every second, third, … one of more).
