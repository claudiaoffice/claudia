---
id: D1940
title: "Pie, histogram, box and heatmap join the catalogue, each by its purpose and data"
status: current
applies-to: computes
date: 2026-12-05
round: "Charts: pie, histogram, box and heatmap (E6.33, task #607, branch e6-33-pie-histogram-box-heatmap)"
supersedes: []
superseded-by: []
---

# D1940 · Pie, histogram, box and heatmap join the catalogue, each by its purpose and data

**Four entries of the catalogue (D1860)**, on the reader and binder of D1870, each with channels, options and a `draw`,
and each passing the conformance suite (D1866). Pie is for "Show parts of a whole", histogram and box for "See a
distribution", heatmap for "Compare categories" beside bar (Q8).

**Pie** takes one column of values; the categories name its slices, in the order of the rows, clockwise from the top. A
second value column is refused in words. A value that is not a positive number gives no slice, and the panel says how
many rows had none (Q4). An option "Hole" makes it a donut, off by default (Q14).

**Histogram** counts the values of a column in bins of one width: automatic, or a width of one's own; the axis shows the
edges of the bins (Q3). A cell that is not a number is not counted, and the panel says how many.

**Box** takes raw values grouped by a column, one box per group in the order of the rows; a value beyond a whisker is a
dot. Split by makes one chart per value as for every kind (D1871). Quartiles given ready-made come later (Q7).

**Heatmap** colours the cells of a table by their value (D1943); a missing value is no colour, not 0.

**Notes.** Settled by the owner on 2026-12-05 (grilling of #607, Q3, Q4, Q7, Q8, Q14). The open questions are in
`specs/computes/chart-kinds-pie-histogram-box-heatmap.review.md`.
