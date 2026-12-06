---
id: D1898
title: "Document processes are the default for a server with a folder; the desktop apps and the Windows service keep one process"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S4 (#708; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1898 · Document processes are the default for a server with a folder; the desktop apps and the Windows service keep one process

**With the supervisor built, a server that keeps its documents in a folder (`--dir`, `--plain-dir`) runs each open one in
a process of its own unless it is told `--in-process-documents`, as D1888 and D1891 planned; a server of documents in
memory keeps one process. The desktop apps' own server (Neutralino, GTK) passes `--in-process-documents` (D1888), and
so does the Windows service's template, until document processes have run on a real Windows server.**

**Notes.** Owner, 2026-12-04, Q7 of #708 (yes to the recommendation). The Windows path is tested by spawning on Linux
(D1894), which is not the same as Windows; a service a person installs on their own computer is the last place to find
out. Docker and a plain `python -m claudia_server --dir` get document processes.

Superseded in part, 2026-12-05, by D1965: the desktop apps and the Windows service run document processes too (Windows
once document processes run green on a Windows runner). What stands: document processes are the default for a server
with a folder, and a server of documents in memory keeps one process (as a test and development mode).
