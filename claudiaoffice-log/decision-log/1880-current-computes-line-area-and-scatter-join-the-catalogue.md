---
id: D1880
title: "Line, area and scatter join the catalogue; line and area leave a gap where a value is missing"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: line, area and scatter (E6.33, task #606 slice B, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1880 · Line, area and scatter join the catalogue; line and area leave a gap where a value is missing

**Line, area and scatter are three entries of the catalogue (D1860)**, after bar, each with channels and a `draw` on
the reader and binder of D1870, and no code of their own for split (D1871), dates (D1872) or channels that follow a
table (D1873). Each passes the conformance suite (D1866). Line and area are for "Show change over time", scatter for
"Show how two measures relate"; the panel shows them in the order Bar, Line, Area, Scatter (Q26).

**The missing-value rule of line and area is a gap; bar keeps 0** (D1870): an empty cell, a text or an error has no
point, a truth value is 1 or 0 as in a bar. Names at the ends of lines are an option of the line kind, on from two
series (D1878, D1885). Dates read as the sheet shows them in all three (D1872). None of them uses a WebGL trace.

**A kind with no chart of its own in a format is a reported loss for now** (D1877, Q7); line, area and scatter all
have one, so slice B makes no pictures. A picture on the server needs either the client's SVG sent with the export or a
headless browser (or Kaleido, about 150 MB, a process per export) on the server: a story of its own (#607).

**Not in slice B** (Q28): error bars, bubble size, labels of points, logarithmic axes, a second Y axis, joining a line
across a gap. Each later, when asked for.

**Notes.** Settled by the owner by 2026-12-04 (handoff of slice B); his answer to the review of
`chart-kinds-line-area-scatter.feature`, "yes to all", accepted the 29 proposed defaults, which are D1880 to D1885.
The mock-up is `notes/mockups/computes-line-area-scatter.svg`. Two lines of one colour told apart by a dash (Q27) waits
for the build of D1878; its scenario is pending.
