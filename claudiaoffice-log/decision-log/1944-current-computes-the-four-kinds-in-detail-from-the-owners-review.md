---
id: D1944
title: "Pie, histogram, box and heatmap in detail: bins and heights, whiskers, labels, pictures nobody looked at"
status: current
applies-to: computes
date: 2026-12-05
round: "Charts: pie, histogram, box and heatmap (E6.33, task #607, branch e6-33-pie-histogram-box-heatmap)"
supersedes: []
superseded-by: []
---

# D1944 · Pie, histogram, box and heatmap in detail: bins and heights, whiskers, labels, pictures nobody looked at

**Histogram.** Several columns share the bins, their bars side by side in each bin, up to eight, coloured as series are
(D1926) (R1). Dates are counted in bins of time, days to years, the width a duration (R2). "Show as" is Count, Percent
or Density, Count by default (R3; the owner asked for percent and density now). In ods the bar chart of the bins holds
its own numbers and does not follow the sheet; the export says so (R16).

**Box.** Quartiles by Excel's inclusive method and whiskers at 1.5 times the box's height (Tukey), so Excel draws the
same box (R4). Several columns give one box each, side by side within each group (R5). No mark for the mean (R6). A box
takes its group's colour as a pie slice does; a histogram's bars take their column's (R12).

**Heatmap.** The table as it stands: the first column names the rows, the header the columns (R7). Values in the cells
are on, and off by themselves above 100 cells; their text dark or light by the cell's colour (R8).

**Pie.** Name and percent on a slice of 10 % or more, the others in the legend only (R9; 5 % was proposed). "Other" is
„Andere“ in German (R10). Pie and heatmap offer no Split by (R11).

**Pictures (D1942).** Charts on slides go out as pictures the same way (R13). The window draws every chart the export
needs, also those it has not shown: the server sends the figure, and Plotly draws it in an element never shown, as
printing does (D1008); the export waits up to 10 seconds per chart, then reports it as a loss (R14). Print and PDF are
unchanged (R15).

**Notes.** The owner's review of 2026-12-05 (R1 to R16; changes in R3 and R9). The owner asked how "out of sight" works,
taking drawing to be the server's: the server works out the figure, but turning it into a picture is Plotly's, which
runs in the browser only.
