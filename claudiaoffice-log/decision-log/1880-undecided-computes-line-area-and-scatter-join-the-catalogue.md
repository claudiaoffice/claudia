---
id: D1880
title: "Line, area and scatter join the catalogue; line and area leave a gap where a value is missing"
status: undecided
applies-to: computes
date: 2026-12-04
round: "Charts: line, area and scatter (E6.33, task #606 slice B, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1880 · Line, area and scatter join the catalogue; line and area leave a gap where a value is missing

**Draft, waiting for review.** What the settled points already decide; everything else is asked in
`specs/computes/chart-kinds-line-area-scatter.review.md`.

**Line, area and scatter are three entries of the catalogue (D1860)**, each with channels and a `draw` on the reader and
binder of D1870, and no code of their own for split (D1871), dates (D1872) or channels that follow a table (D1873). Each
passes the conformance suite (D1866).

**The missing-value rule of line and area is a gap; bar keeps 0** (D1870). Names at the ends of lines are an option of
the line kind, on from two series (D1878). Dates read as the sheet shows them in all three (D1872). None of them uses a
WebGL trace (D1870 notes).

**Notes.** Settled by the owner by 2026-12-04 (handoff of slice B). The mock-up is
`notes/mockups/computes-line-area-scatter.svg`.
