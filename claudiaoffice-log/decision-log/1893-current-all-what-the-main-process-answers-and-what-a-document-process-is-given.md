---
id: D1893
title: "The main process answers what the store knows; a document process starts from a plan and asks the main process for the server's fonts"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S3 (#707; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1893 · The main process answers what the store knows; a document process starts from a plan and asks the main process for the server's fonts

**The main process answers whether a document exists, the list, a lookup by uid and a file placed as it is from what
the store keeps, without a document process; only who is online comes from the open documents (their windows). A
document process starts from a plan that can be pickled (its app's store, the hub's options, the cost of hashing for a
new document, how containers are made, the shapes) and makes its own renderers when it first draws; what it holds of
the server's own (the font catalogue, the server's name, the getting of fonts, the AI desk, the tools) is sent at its
start and again when it changes. Adding a font to the server (D1057) and getting one from a font source (D1802) are
calls to the main process, whose answers carry the catalogue after the change. Until the helper of S5 (D1882) a
document process runs its heavy jobs (an import, an export, a heavy formula) in a pool of one worker of its own,
started at the first.**

**Notes.** Owner, 2026-12-04, Q4, Q5 and Q6 of #707. What the server's logins share stays in the main process: one new
document at a time, the room for it (`max_documents` over every app) and the cap on hashing passwords (SEC-03), for
which each document process asks a slot.
