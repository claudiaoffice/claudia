---
id: D1942
title: "A chart a format cannot hold goes into the file as a picture the window draws"
status: current
applies-to: computes
date: 2026-12-05
round: "Charts: pie, histogram, box and heatmap (E6.33, task #607, branch e6-33-pie-histogram-box-heatmap)"
supersedes: []
superseded-by: []
---

# D1942 · A chart a format cannot hold goes into the file as a picture the window draws

**The window sends the picture with the export**: the chart as it draws it, in light mode whatever the window shows, as
a PNG at twice its size on the screen, so it stays sharp in print (Q1, Q13). The server needs no browser of its own.
Where a window is open, this replaces D1877's "a reported loss" for a kind with no chart of its own in a format.

**With no window** (an export through the server alone), such a chart stays a reported loss (Q1).

**The export says which charts became pictures**, under "Parts of charts": they are no longer charts when the file is
opened again (D1941).

**Notes.** Settled by the owner on 2026-12-05 (grilling of #607, Q1, Q10, Q13). The other way weighed: a headless
browser or Kaleido on the server (about 150 MB, a process per export; D1920).
