---
id: D1920
title: "A document's executor is a thin layer around a worker pool of its own, in both kinds of server"
status: current
applies-to: all
date: 2026-12-05
round: "E3.15 S5 the DocumentExecutor (grilling with the owner, 2026-12-05, rounds 1 and 2 of #739; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1920 · A document's executor is a thin layer around a worker pool of its own, in both kinds of server

**Every open document has a `DocumentExecutor`: a `WorkerPool` of one worker (its size stays a parameter, so that a
document can get more than one later) and the rules the pool does not know about: the tokens, the time limit of each
kind of job, results by their kind (D1921), and an end after a while without work. This holds where documents run in
processes of their own and in one process (the desktop, the Windows service, a server in memory): the pool every
document of a server shared goes. A job that finds no token free is refused at once with `PoolBusy`, so the codes on
the wire stay `busy` and `internal`. A worker's death fails only its job; the supervisor does not count it.**

**Notes.** Owner, 2026-12-05 (round 2 of #739, Q1, Q3, Q6, Q7): "we keep the pool, by all means"; the owner's meaning
of the DocumentExecutor was always only that every document is isolated from the others and its heavy work leaves its
loop. Turned down: removing `WorkerPool` for a process of the executor's own (round 1 Q8); a shared pool of four in one
process, because a stale view is stopped by killing its worker, which would break other documents' jobs there.
D1882 stands, and with it what it left of D134. Export, import and heavy formulas
moved in S5; packing, render and what-if outcomes move in S6.
