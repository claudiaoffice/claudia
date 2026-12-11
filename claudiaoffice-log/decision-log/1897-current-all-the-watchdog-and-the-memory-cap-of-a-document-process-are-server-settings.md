---
id: D1897
title: "The watchdog asks every second whether a document's loop answers; it and the memory cap of a document process are server settings"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S4 (#708; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1897 · The watchdog asks every second whether a document's loop answers; it and the memory cap of a document process are server settings

**The main process sends every document process a beat once a second, answered from the document's own event loop.
One that has not answered for `stall_log_seconds` (5) is logged, and the process writes where its loop is stuck to the
log (`faulthandler`, armed from the loop); one that has not answered for `stall_kill_seconds` (120) is killed, which
is a death (D1895). A process that is letting go of its document is left to the 60 s it has for that. A crash writes
every thread's stack to the log. Each document process is held to `memory_mib` (4096) of address space with
`RLIMIT_AS`, set before it opens its document and inherited by its worker; the 2 GiB cap on reading one file (D2017)
stays inside it; 0 is no limit. The cap holds on Linux only (macOS takes the limit and ignores it, Windows has none:
D1894). The three are server settings, `PUT /api/admin/settings/processes` and `--watchdog-log`,
`--watchdog-kill`, `--document-memory`; the page comes with S8. A change of the watchdog counts at the next beat, a
change of the memory for the processes started after it.**

**Notes.** Owner, 2026-12-04, Q4 and Q5 of #708 (yes to the recommendations). The cap is on address space, not on
what is used: a document process maps the forkserver's pages and its threads' stacks, about 420 MB with nothing open
(measured 2026-12-04, Linux), so 4 GiB leaves a large document room. A job object would cap a process on Windows; it is
left for when document processes run there (D1898).
