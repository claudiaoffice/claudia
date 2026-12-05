---
id: D1923
title: "An area chart is stacked unless a person says otherwise; in a stack a missing value is 0"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: line, area and scatter (E6.33, task #606 slice B, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1923 · An area chart is stacked unless a person says otherwise; in a stack a missing value is 0

**Area has the option "Stacked", on** (Q14): overlapping areas hide each other. Off, they overlap and can be seen
through.

**A gap in a stacked area is 0** (Q15): its band is 0 thick there, as Plotly and LibreOffice draw it, and the panel
says that an empty cell counts as 0 in a stacked area. Overlapping, a gap is a real gap: each run of values is an area
of its own (Plotly would fill across the gap), with one entry in the legend for them all.

**A line or an area of one row is a dot for each series** (Q17).

**Notes.** Accepted by the owner on 2026-12-04.
