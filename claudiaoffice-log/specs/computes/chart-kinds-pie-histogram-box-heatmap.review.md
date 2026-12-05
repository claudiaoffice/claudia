# #607 pie, histogram, box, heatmap: open questions

Settled by the owner on 2026-12-05 (Q1 to Q14 of the grilling): D1940 to D1943, drafts. What is left, each with a
proposed default. "Yes" accepts the default.

**R1 · Histogram of several columns.** Minutes and Age together: bars side by side in each bin, the same bins for both?
➡️ Yes; up to eight columns, colours as in slice C.

**R2 · Histogram of dates.** Dates in Value: bins of time (days, weeks, months), the width as a duration?
➡️ Yes; automatic picks days, weeks, months or years.

**R3 · Histogram's height.** Count only, no percent or density for now?
➡️ Yes; percent later, when asked for.

**R4 · Box whiskers.** Whiskers at 1.5 times the box's height (Tukey), quartiles as Excel's "inclusive" method, so
Excel draws the same box?
➡️ Yes.

**R5 · Box of several columns.** Age and Minutes together: one box per column, side by side within each group?
➡️ Yes.

**R6 · Box's mean.** A mark for the mean too?
➡️ No; the median only. An option later.

**R7 · Heatmap's data.** The table as it stands: first column the row names, header the column names, the rest values?
A long table (row, column, value) later.
➡️ Yes.

**R8 · Values in heatmap cells.** On by default, turned off by itself above 100 cells?
➡️ Yes; text dark or light by the cell's colour.

**R9 · Pie labels.** Name and percent on a slice of 5 % or more, the rest in the legend only?
➡️ Yes.

**R10 · "Other" in German.** „Andere“?
➡️ Yes.

**R11 · Split by for pie and heatmap.** Not offered (one pie, one table)?
➡️ Yes; box and histogram offer it as every kind does.

**R12 · Box and histogram colours.** A histogram's bars take the colour of their column's name cell (slice C); a box
takes its group's name cell, as a pie slice does (Q5)?
➡️ Yes.

**R13 · Pictures on slides.** A chart on a slide of computes goes out as a picture the same way?
➡️ Yes; the window draws whatever chart is in the document, also on slides not shown.

**R14 · Charts the window has not drawn.** A heatmap on a sheet nobody opened in this window: the window draws it for
the export, out of sight?
➡️ Yes; the export waits for it, up to 10 seconds per chart, then reports a loss.

**R15 · Print and PDF.** Unchanged: they draw as the window does, all four kinds.
➡️ Yes.

**R16 · Histogram in ods.** The counted bins have no cells, so the bar chart holds its own numbers (the chart's own
table), and does not follow the sheet when opened in LibreOffice?
➡️ Yes; the export says so under "Parts of charts".
