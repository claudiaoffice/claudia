---
id: D1964
title: "A document's worker starts from the document's own forkserver for now; in S6 it is forked from the server's"
status: current
applies-to: all
date: 2026-12-05
round: "E3.15 S5 the DocumentExecutor (grilling with the owner, 2026-12-05, rounds 1 and 2 of #739; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1964 · A document's worker starts from the document's own forkserver for now; in S6 it is forked from the server's

**A document's worker is started the way Python starts a pool's worker in a document process: from a forkserver of the
document's own, with nothing preloaded (option a). It is handed its jobs in a thread, so that its start holds up only
the first job, not the document's people. In S6, before packing moves to the worker, the worker is forked from the
server's forkserver instead (option b, #744): the main process starts it and hands its pipe to the document process.**

**Notes.** Owner, 2026-12-05 (round 2 of #739, Q4): "Keep a, b in S6". Measured on Linux: preloading into the
document's own forkserver only moves the imports from the worker into it. The first job costs about 0.3 s for a formula
and 1 s for an export, again after each idle end, and a document with a worker holds 70-90 MB more either way. The
server's forkserver has everything loaded: 10-40 ms and 8-12 MB of its own. Packing after every so many changes would
otherwise pay the start whenever the idle end has stopped the worker.

Superseded in part, 2026-12-06, by D1966: on Linux and macOS the main process starts a document's worker from the
server's forkserver; what stands is Windows, where the document process spawns its own worker.
