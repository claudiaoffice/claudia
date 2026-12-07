---
id: D1963
title: "The main process never waits on a document process"
status: current
applies-to: all
date: 2026-12-05
round: "E3.15 S5 the DocumentExecutor (grilling with the owner, 2026-12-05, rounds 1 and 2 of #739; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1963 · The main process never waits on a document process

**Nothing the main process does for one document may hold up the others. It writes to a document's link from a thread
of its own, through a queue of at most 32 MB; a link whose queue is full refuses (`LinkFull`) and the window that sent
is closed. Making room for a document waits at most 10 s for an idle one to end, then stops it. The fonts a document
adds to the server are written in a thread. A document process hands a job to its worker pool in a thread, because a
pool starts its processes there.**

**Notes.** Owner, 2026-12-05 (round 2 of #739, Q2), after a review of what one document could still hold up: a full
pipe to a document stuck in C code that holds the GIL would have stopped the main loop, every document and the watchdog
with it. Still open, for S7, S8 or a story of their own: the local AI model in the main process, frames without
backpressure, the host's memory as a whole.
