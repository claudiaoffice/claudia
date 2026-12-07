---
id: D1966
title: "The main process starts every document's worker from the server's forkserver, and owns it"
status: current
applies-to: all
date: 2026-12-06
round: "E3.15 S6 #744, how a document's worker starts (questions of #815 with the owner, 2026-12-06; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1966 · The main process starts every document's worker from the server's forkserver, and owns it

**Where document processes are forked from the server's forkserver (Linux, macOS), a document's worker is too, and the
main process starts it: the document process asks for one over its link, and the main process forks it from its
forkserver, which has the hub and every app loaded already. The forkserver's key never leaves the main process. The
worker then connects to its document process directly, with a key the document process made for it, and the jobs go
between the two of them; the main process carries none, so it still reads nothing but JSON from a document process. The
main process knows every worker: it starts it with the document's memory cap (D1886), which the worker sets before its
first job, and ends it when its document process ends or dies. A worker also ends itself as soon as its connection to
its document closes, so that no job outlives its document. The worker's jobs run in a loop of the server's own instead
of a `ProcessPoolExecutor`, which can only run processes it started itself. The forkserver does not load the office
formats; an export's worker loads them for itself. On Windows, which has no forkserver, a document process spawns its
own worker as before (D1964).**

**Notes.** Owner, 2026-12-06 (#815): Q1 "ii it is", over (i), where each document process would have been given the
forkserver's key and asked the forkserver itself through private parts of Python's `multiprocessing`. That would have
kept `ProcessPoolExecutor`, with less code; (ii) keeps the key in the main process, so nothing in a document process can
start a process outside its cap and the supervisor's sight, and it lets the main process count, show (S8) and end every
worker. Q2-Q5: yes. Measured with a prototype on Linux: a worker forked from the server's forkserver starts its first
job in about 10 ms with 4.9 MB of its own, against 299 ms and 29.7 MB, plus 5 MB for a forkserver of the document's own.
A worker running a job outlived its killed document process before (still alive after 5 s, nobody left to stop it at
its time limit). Preloading the formats (Q4) would have made an export's first job about 10 ms instead of 0.5-0.9 s and
the first document of a server about 0.5 s slower to open. Supersedes D1964 in part: on Linux and macOS a document's
worker no longer starts from a forkserver of the document's own.
