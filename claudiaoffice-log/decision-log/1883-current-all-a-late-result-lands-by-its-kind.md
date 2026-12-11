---
id: D1883
title: "A heavy job's result lands by its kind: a snapshot always, a view only if its inputs are unchanged"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1883 · A heavy job's result lands by its kind: a snapshot always, a view only if its inputs are unchanged

**A snapshot job (pack, export) is valid for the revision it was made at and always lands: a pack covers revision R,
and the journal keeps what came after R. A view job (a heavy formula call, what-if outcomes, a render) lands only if
its inputs are unchanged since it was started; otherwise its result is dropped, and of each kind only the newest request
is computed again, so five quick edits cause one computation, not five.**

**Notes.** Owner, 2026-12-04 (Q13). This is the "results checked against the revision before they land" of A1. The
heavy formula calls already behave so (D1314: `discard_heavy` retries the formula); outcomes and renders follow.
