---
id: D1884
title: "A formula that defers is computed whole, off the loop"
status: current
applies-to: computes
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1884 · A formula that defers is computed whole, off the loop

**When a heavy call defers (D1314), every range the formula reads is frozen, not only the heavy call's arguments, and
the whole formula is computed in the document's helper (D1882). The answer lands through `ApplyCalculated` as before, and
by D1883. A heavy call inside a larger expression (`=HEAVY(A1:A5)+1`) is then resolved too; until now it stayed deferred
and its cell kept what it showed before.**

**Notes.** Owner, 2026-12-04: "I'd like to also have UserFunctions with Heavy marker being moved into the workerpool"
(Q2', Q11). Supersedes D1314 in part: only its restriction to calls that are the whole formula goes; the deferral, the
frozen snapshot and `ApplyCalculated` stand. The "calculating" mark D1314 left out still needs its own round, screens
first. No function shipped with claudia is marked heavy; only a person's own functions are.
