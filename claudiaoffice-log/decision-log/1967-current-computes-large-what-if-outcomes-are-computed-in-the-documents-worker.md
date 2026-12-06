---
id: D1967
title: "Large what-if outcomes are computed in the document's worker, from their component alone, and land as a view"
status: current
applies-to: computes
date: 2026-12-06
round: "E3.15 S6, outcomes, render and packing off the loop (questions of #857 with the owner, 2026-12-06; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1967 · Large what-if outcomes are computed in the document's worker, from their component alone, and land as a view

**A component of what-if outcomes (D295) whose work is small is still computed inside the command, as before, so that
a small model shows its outcomes with the edit. Its work is the combinations it runs times its cells, the estimate the
outcomes already make before they run; the bound is what fits in about 50 ms (about 11,000 cell computations), and a
component that took longer than 50 ms on the loop goes to the worker from then on. A larger component is computed in
the document's worker as a view (D1883, D1961): only the component goes there, its input cells and every cell that
reads them with their formulas, and the values they read from outside it frozen, as for a heavy formula (D1884). The
answer lands only if what it read is unchanged; it updates the summaries and goes out in the ordinary `cells` event,
with no new event, no log entry and no change to the protocol. Meanwhile the cell shows its value at the first
alternatives, as before, and its last summary stays until the new one lands, with no mark yet (D1314 has its own
round). The table of one cell's outcomes (`outcome_table`) is computed in the worker as a snapshot and answered later,
as an export is.**

**Notes.** Owner, 2026-12-06 (#857, Q1 b, Q2-Q5 yes). PERF-10: three inputs of 30 alternatives each and 1,000 formulas
reading them took 9.0-9.5 s per edit on the loop (2,000 sampled combinations x 1,000 cells, about 4.5 us each).
Turned down: the whole workbook rebuilt in the worker every time (its cost grows with the workbook, not the inputs);
an `outcomes` event with a revision, as PERF-10 proposed (views land by their inputs since D1961).
