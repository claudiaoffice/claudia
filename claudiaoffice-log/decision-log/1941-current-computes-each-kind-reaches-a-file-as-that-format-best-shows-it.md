---
id: D1941
title: "Each of the four kinds reaches xlsx and ods as that format best shows it"
status: current
applies-to: computes
date: 2026-12-05
round: "Charts: pie, histogram, box and heatmap (E6.33, task #607, branch e6-33-pie-histogram-box-heatmap)"
supersedes: []
superseded-by: []
---

# D1941 · Each of the four kinds reaches xlsx and ods as that format best shows it

| Kind | xlsx | ods |
|---|---|---|
| pie, donut | a pie or doughnut chart of its own | the same |
| histogram | Excel's histogram (the newer chart format), with the bin width written into it, also when automatic (Q2, Q11) | a bar chart of the counted bins, no gap between bars, holding its own numbers (Q2) |
| box | Excel's box and whisker chart (Q9) | a picture (D1942) |
| heatmap | a picture | a picture |

**Excel's newer charts carry a fallback** that programs which cannot draw them show in their place: the picture of the
chart (D1942), or Excel's own sentence when no picture was sent (Q10). LibreOffice shows that fallback.

**Reading back** gives the same kinds: a pie or donut, Excel's histogram with its bin width, Excel's box chart. The bar
chart of an ods histogram comes back as a bar chart, and the import says so. A picture comes back as a picture (Q12).

**Notes.** Settled by the owner on 2026-12-05 (grilling of #607, Q2, Q9 to Q12, Q14). Q2 was proposed as a bar chart in
both formats; the owner chose Excel's histogram for xlsx and the bar chart for LibreOffice.

**Found while building** (2026-12-05): a chart of the model reads cells, so the bar chart of an ods histogram, which
holds its own numbers, comes back as no chart; the import says so as it does of any chart the model does not draw.
Excel's histogram counts: one shown as percent or density is written as counts, and the export says so (`shown-as`).
A width that is what claudia works out for those values comes back automatic. Not checked in Excel itself, which is
not at hand: that Excel's first bin starts where claudia's does (Excel starts at the smallest value; only the width
and the closed side are written), that it draws several columns of one histogram, and that it opens the chartEx part
without the style and colour parts Excel writes beside it.

**The owner's choice after the build** (2026-12-05): LibreOffice 26.2 does not show the fallback; it reads Excel's
histogram and box chart itself and draws a line through the raw values. Asked whether to write a bar chart of the bins
and a picture into xlsx instead, the owner kept Excel's own charts: Excel draws them as they are, and the export says
that LibreOffice draws them as lines (`newer`). The fallback stays for programs that know neither.
