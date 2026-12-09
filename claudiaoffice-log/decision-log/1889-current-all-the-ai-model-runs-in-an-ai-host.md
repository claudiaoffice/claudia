---
id: D1889
title: "The language model runs in an AI host process; documents hold a client"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1889 · The language model runs in an AI host process; documents hold a client

**The AI participant of a document stays in the document's process: it reads, chats and calls methods there, with
roles, limits and locks as anybody (E3.6). Only its engine is remote: an `AsyncEngine` that asks an AI host process,
which holds the one loaded model and speaks the protocol a separate AI server will speak (E7.1). A crash or an
out-of-memory kill of the model then takes down neither the main process nor a document.**

**Notes.** Owner, 2026-12-04 (Q5, Q5'): "in the medium term I really want to offload the AI to a separate AI server
that serves any claudia app that asks it; at some point we need to implement ways that queries to the AI do not queue up
because there is not enough capacity." Capacity and queueing belong to E7.1; until then the host refuses fast, as
`Ai.max_waiting` does. Turned down: a model in every document process (memory times the open documents).

Superseded in part, 2026-12-07, by D1970: the AI host process is the AI server, a program of its own with a REST
API that a claudia server starts; only the local model moves there, and Claude's runner stays in the main process.
What stands: the ai participant and its engine stay in the document, a crash of the model takes down no document, and
capacity and queueing belong to E7.1.
