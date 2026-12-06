---
id: D1861
title: "A chart is a title, a legend and a list of subplots (format 2)"
status: current
applies-to: computes
date: 2026-12-02
round: "Charts: the catalogue of chart kinds (E6.33, task #605, branch e6-33-charts)"
supersedes: []
superseded-by: []
---

# D1861 · A chart is a title, a legend and a list of subplots (format 2)

**A `ChartSpec` of format 2 holds its title, whether it has a legend, and a list of subplots.** A subplot has its source
(a range, or a named range or table; `series_in`; `header_row`), its kind, its channels (empty: inferred from the kind
and the shape of the source), its options, checked against the catalogue (D1860), and its axis titles. Gridlines are an
option of a subplot, since not every kind has them. The list has exactly one subplot until subplots are built.

**Notes.** Settled by the owner on 2026-12-02 (grilling Q5, Q6, Q13). Documents of format 1 are not upgraded
(pre-release, as D1430 and D1476). "Subplot" and not "panel", which is a part of the window. Not chosen: several charts
arranged together, which share neither legend nor title.

**Superseded in part, 2026-12-03, by D1875:** format 3 replaces format 2, with channels and three states of an axis title.
The title, the legend and the list of subplots stand.
