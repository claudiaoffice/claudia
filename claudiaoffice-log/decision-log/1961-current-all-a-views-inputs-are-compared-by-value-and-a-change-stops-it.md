---
id: D1961
title: "A view is compared by the values it read; only the newest request of a kind runs, and a change stops it"
status: current
applies-to: all
date: 2026-12-05
round: "E3.15 S5 the DocumentExecutor (grilling with the owner, 2026-12-05, rounds 1 and 2 of #739; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1961 · A view is compared by the values it read; only the newest request of a kind runs, and a change stops it

**A view (a heavy formula; outcomes and render in S6) lands only if what it read is unchanged, compared by value, not
by the document's revision: in a document where people type, an answer compared by revision may never land. A request
for a view first waits a moment for further changes (`JobSettings.wait_seconds`, 0.3 s), and of each kind and cell only
the newest one waits. A change while a view runs stops its worker when what it read differs, since a person's function
cannot be interrupted from inside; the next job starts a new worker. A snapshot (export, import, pack) is never
stopped.**

**Notes.** Owner, 2026-12-05: round 1 Q5 (inputs, not the revision; cancel when the inputs change) and round 2 Q5
(kill on change, wait 300 ms, the wait a setting). What it costs: a restart of the worker, 10-50 ms on Linux and about
half a second where processes are spawned. Refines D1883.
