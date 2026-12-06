---
id: D1885
title: "Commands stay on the document's loop, unless they meet a heavy function"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1885 · Commands stay on the document's loop, unless they meet a heavy function

**A command is applied on its document's loop, as now; only the calls of heavy functions inside it leave (D1884).
With D1880 a long command freezes its own document and no other; the watchdog (D1886) logs one that takes longer than
5 seconds.**

**Notes.** Owner, 2026-12-04 (Q2'): "for now let's keep commands on the loop as long as they are not heavy
functions." PERF-07 (a structure edit recalculates every formula, about 12 s at 100k formulas) is still open; whether
fixing it is enough is to be measured, not assumed. Moving commands off the loop would need the document's state in two
places, a design of its own.
