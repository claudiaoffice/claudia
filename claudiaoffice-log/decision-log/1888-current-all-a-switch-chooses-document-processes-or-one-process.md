---
id: D1888
title: "A switch chooses document processes (a server) or one process (the desktop); open documents are limited"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1888 · A switch chooses document processes (a server) or one process (the desktop); open documents are limited

**`--document-processes` / `--in-process-documents` chooses. Document processes are the default for a server (a
document folder, or a host other than this computer); the desktop shells' local server keeps everything in one process.
The most documents open at once is a setting of its own (Server settings, default 50), apart from `max_documents`, which
counts the stored ones: past it, the idle document unused the longest is unloaded first, and only if none is idle is the
open refused (1013, final).**

**Notes.** Owner, 2026-12-04 (Q3', Q9). The flag was agreed as `--module-workers` while the plan still had one process
per app; it is named after what it now switches. The limit is one of memory: about 60 MB per idle document process
(D1880).

On Windows, where there is no forkserver, a server's document processes are spawned and one waits started ahead
(D1890).

Superseded in part, 2026-12-05, by D1965: the desktop shells' local server runs document processes too (Linux and macOS
at once, Windows once document processes run green on a Windows runner). What stands: the switch, and the limit of open
documents.
