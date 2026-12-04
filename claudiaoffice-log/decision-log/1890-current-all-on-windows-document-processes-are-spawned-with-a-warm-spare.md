---
id: D1890
title: "On Windows a document process is spawned, from a server that imports little, with one started ahead as a warm spare"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S1 (#705; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1890 · On Windows a document process is spawned, from a server that imports little, with one started ahead as a warm spare

**Windows has no `fork()`, so there is no forkserver (D1880's way of starting a document process): each document
process and each helper (D1882) is a fresh Python that imports what it needs. A Windows server still runs a process
per open document, as D1888 says for every server, and keeps one document process started ahead and idle: an opening
document takes it over, and the next spare starts behind it. What a process imports is kept small on every system: a
document process loads its own app, not the web server, not the readers and writers of office files, not the other
apps, not the renderers and not the search patterns, until something asks for them (the import diet, rounds 1 and
2), held by `tests/test_document_process_imports.py`.**

**Notes.** Owner, 2026-12-04 (#705): "Why not have no 3?", then yes to option 3 (document processes, a warm spare,
and the diet's second round), against keeping a Windows server's documents in one process.

Measured the same day (`implementation-notes/e3-15-crash-isolation.md`): on GitHub's `windows-latest` a spawned
document process took 1.37–1.41 s and 92 MB before the diet, 0.69–0.72 s and 49 MB after round 1; twenty at once
11.0 s and 1.7 GB, then 5.3 s and 0.9 GB; after round 2 0.50–0.72 s and 47 MB, twenty at once 3.8 s (part of that
is a faster runner: Linux's spawn row of the same run was faster too). That meets the memory budget (60 MB) and misses the one for opening
(150 ms), which the spare is for. The helpers have no spare: on Windows, the desktop included, the first heavy job
after a helper's idle minute waits for one start, which the diet shortens.

On Linux and macOS the forkserver stays (Linux 10–12 MB and 12–44 ms; the owner's M1 25–28 MB and 10–17 ms); the
diet shortens its one start and the main server's (1.55 → 1.0 s).
