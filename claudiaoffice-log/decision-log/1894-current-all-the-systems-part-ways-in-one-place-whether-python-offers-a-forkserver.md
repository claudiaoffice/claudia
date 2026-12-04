---
id: D1894
title: "The systems part ways in one place: whether Python offers a forkserver decides how document processes start, and only then is a spare kept"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S3 (#707; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1894 · The systems part ways in one place: whether Python offers a forkserver decides how document processes start, and only then is a spare kept

**How a document process starts is decided once, by what the system can do and not by its name:
`document_process.start_method` answers `forkserver` where `multiprocessing` offers one (Linux, macOS) and `spawn`
where it does not (Windows, which has no `fork()`). Everything that differs follows from that one answer and from
nothing else: the start (a fork of the frozen forkserver, or a process started from nothing that loads its app), and the
warm spare of D1890, which only a spawning server keeps. The server's start-up report says which way it runs.**

| | Linux, macOS | Windows |
|---|---|---|
| `start_method` | `forkserver` | `spawn` |
| a document process | a fork of the forkserver, which loaded the server and every app once and froze its garbage collector | a fresh Python that loads the hub and its app (the import diet keeps it small) |
| opening one | 10-44 ms (Linux), 10-17 ms (M1) | 0.5-0.7 s, hidden by the spare |
| its own memory | 8-12 MB (Linux), 25-28 MB (M1) | about 47 MB |
| the warm spare | none | one, started with the server; the next document takes it over |
| the launcher | `python -m claudia_server` (the package's `__main__` is not imported again) | `claudia-server.exe`, whose entry calls `freeze_support()` first behind a `__main__` guard |
| the memory cap (D1897) | Linux: `RLIMIT_AS` on each document process; macOS takes the limit and ignores it | none yet (a job object, once document processes run there) |
| by default (D1898) | a server with a folder; not the desktop apps | not the Windows service, until a run on a real Windows server |
| tested | every test of document processes | the spawn path and the spare, by spawning on Linux; a real Windows server in its CI |

**Notes.** Owner, 2026-12-04, Q7 of #707 ("I agree it's windows only, but we need to document this really well as
its the first major technical divergence deep in the system"). Asking for the capability instead of the system's name
keeps the two from drifting apart: a system that gains a forkserver forks, one that loses it spawns, without a second
place to change. A launcher that is a file without a `__main__` guard would start a whole server in every document
process: each new way of starting the server is to be checked for it.
