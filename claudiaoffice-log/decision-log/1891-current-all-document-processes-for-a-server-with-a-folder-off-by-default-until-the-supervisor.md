---
id: D1891
title: "Document processes only for a server that keeps its documents in a folder; one process stays the default until the supervisor"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S3 (#707; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1891 · Document processes only for a server that keeps its documents in a folder; one process stays the default until the supervisor

**Only a server that keeps its documents in a folder (`--dir`, `--plain-dir`) runs them in processes of their own; a
server whose documents are in memory keeps one process, and `--document-processes` without a folder is refused at the
start. S3 ships with one process still the default: `--document-processes` turns document processes on, and the
default of D1888 (document processes for a server) takes effect with S4, once the supervisor restarts a document that
dies, stops crash loops and caps each process's memory (D1886).**

**Notes.** Owner, 2026-12-04, Q1 and Q2 of #707 (yes to both recommendations). A server in memory loses every
document with any crash of its own, so a process per document buys it nothing. Without the supervisor a document
process that dies only closes its windows (1011) and the next login starts a new one; that is less than the default
should promise.
