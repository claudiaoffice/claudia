---
id: D1882
title: "Each document has one helper process for its heavy jobs; the main process hands out tokens"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1882 · Each document has one helper process for its heavy jobs; the main process hands out tokens

**A document's heavy jobs (heavy formula calls, export, import, render, rasterising, packing, what-if outcomes) run
in one helper process of that document, one after the other. The helper is started for the first job, from the
forkserver with the app's kernel loaded, and ends after 60 seconds without work. How many jobs run at once on the whole
server is bounded by tokens the main process hands out; a job that gets none is refused at once, as `PoolBusy` is
(D1316). The helper has the memory cap of D1886; when it dies, that one job fails and the document goes on. This is the
DocumentExecutor of A1 (`notes/bug-eater-queue.md`), with D2010–D2015 for its journal and D1883 for its results.**

**Notes.** Owner, 2026-12-04 (Q2', Q12). Supersedes D134 in part: what stands is that the pool's code lives in
`claudia-server` and that a process can start, stop and recover its own workers without asking another; what goes is one
`WorkerPool` per server process shared by every document. D1316's bound stands, now as tokens. Turned down: one pool
service for the whole server (each job copied twice, one more shared thing that can fail), and sending jobs through the
main process (also two copies, and the main process would carry document content). What it costs: a long export of one
document delays that document's own renders. On the desktop (D1888) the helper is a child of the one process.
