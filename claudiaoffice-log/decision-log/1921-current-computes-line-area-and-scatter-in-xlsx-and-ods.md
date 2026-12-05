---
id: D1921
title: "Line, area and scatter are charts of their own in xlsx and ods; a bar's dates are no time axis"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: line, area and scatter (E6.33, task #606 slice B, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1921 · Line, area and scatter are charts of their own in xlsx and ods; a bar's dates are no time axis

**Each kind is written as the format's own chart and read back as the same definition** (Q1, Q2): xlsx `c:lineChart`
(grouping standard, `c:smooth val="0"`, without which LibreOffice draws curves), `c:areaChart` (stacked or standard)
and `c:scatterChart` ("lineMarker", `c:xVal` and `c:yVal`, two value axes, no stroke unless Lines is on); ods
`chart:class` line, area and scatter, `chart:stacked`, a scatter's X as `chart:domain`, a stroke of each line (bar's
`draw:stroke="none"` would hide it). Every kind but bar says that an empty cell leaves a gap (`c:dispBlanksAs`,
`chart:treat-empty-cells`); bar's files already said so. A value with no neighbour is a dot of its own.

**Where a program draws a missing value otherwise is no loss** (Q3): the data and the kind are in the file. LibreOffice
draws an overlapping area's gap as 0, Excel a text in a line as 0 (read, not run).

**Names at the ends of lines** are labels of the series name on each line's last value (Q4: xlsx `c:dLbl` with
`showSerName`, ods a `chart:data-point` with `chart:data-label-series`; LibreOffice draws both). Such labels on every
last value read back as the option on; where that is what the rule gives, as automatic (D1925).

**Along dates a line or an area has a time axis in the cells' number format** (xlsx `c:dateAx`, ods LibreOffice's
`chartooo:axis-type="date"`, linked to the cells' format). **A bar's category axis says it is no time axis**
(`c:auto val="0"`) and has the cells' format (Q25): LibreOffice made a time axis of a bar's dates and wrote their
numbers under it, against D1872. Its recording changed for that alone.

**Only what claudia writes is claudia's** (Q6): a line, area or scatter chart that is smoothed, 3D, stacked to 100
percent, with up-down bars, drop or high-low lines stays in the file as it is and is counted (D462, D463). A split
chart is still a loss (D1877).

**Recordings** (Q5) like bar's: `recordings/line`, `area` and `scatter` hold the figure, the xlsx, the ods and what
comes back of each case. `scripts/chart_kinds_pictures.py` draws each case by claudia and by LibreOffice, side by side,
for a person to look at; nothing is compared by pixel.

**Notes.** Accepted by the owner on 2026-12-04 with the review's defaults. Built otherwise: none. LibreOffice's xlsx,
written again after reading ours, does not say what it draws (a bar's axis stays `c:auto val="1"`), so the pictures
are the check of Q25, not that file.
