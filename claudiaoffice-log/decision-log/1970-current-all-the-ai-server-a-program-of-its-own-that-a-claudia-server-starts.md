---
id: D1970
title: "The AI server: one program that runs the local model behind a REST API; a claudia server starts its own"
status: current
applies-to: all
date: 2026-12-07
round: "E3.15 S7, the AI server (grilling with the owner, 2026-12-07; #710; branch e3-15-s7-ai-server)"
supersedes: []
superseded-by: []
---

# D1970 · The AI server: one program that runs the local model behind a REST API; a claudia server starts its own

**The local model runs in the AI server: a Python program of its own (`claudia_ai.server` in `claudia-ai`, the extra
`claudia-ai[server]`) that loads the model and answers over HTTP with JSON (FastAPI). Its API is version 1 of the API
an AI server serving several claudia servers will offer (E7.1): `PUT /v1/questions/{id}` (a request with the asking
document's id, under an id the asker chooses, answered with the model's turn or an error of a named kind), `DELETE /v1/questions/{id}`, `GET
/v1/health` (loading, ready or failed, with a sentence), `GET /v1/model` (its name and its window in tokens) and `POST
/v1/tokens` (how many tokens a text is). It is written down in `docs/`.**

**A claudia server's main process spawns its own AI server, on every system alike, for as long as the administrator
has chosen the local model, and only when its documents run in processes; with `--in-process-documents` the model's
runner stays in the main process, as before. The spawned AI server listens on the loopback address only, on a port of
its choosing, and answers only requests that carry the key the main process gave it. The model folder, the device, the
longest answer and the time limit (`--ai`, `--ai-device`, `--ai-max-tokens`, `--ai-timeout`, or the AI page) are its
start arguments: saving the AI page with another starts a new AI server and lets the old one go, and a question running
on the old one stops, as when a runner is replaced today. It starts loading the model at once; questions that arrive
meanwhile wait in its queue, and a model that fails to load is told in a readable sentence on the AI page and to every
waiting question.**

**Questions go from a document process through the main process to the AI server: `LinkedRunner` and `ai_answer`
stay, and the main process's local runner is one that asks the AI server. Claude is not asked through the AI server:
its runner stays in the main process.**

**Notes.** Owner, 2026-12-07 (#710: Q1-Q3, Q6-Q8, Q10, Q15, Q18, Q9′). The owner's picture: "a python program that runs
a local AI, and a fastapi server attached, so anyone can talk to it over REST. When claudia wants to use it, claudia
spawns an instance of this AI server", on any system. Spawned, not forked from the server's forkserver: the AI server
needs `claudia_ai` and the model's library, not the kernel and the apps. JSON both ways, as the document link's rule
that the main process never unpickles what another process sends. Turned down: a direct connection from each document
process to the AI server (every document would need its address and key, and the consent and the desk would be
decided in two places); a plain socket protocol (a second protocol to replace when E7.1 comes); Claude in the AI server
(an HTTP client with no model gains nothing from a process of its own); a new package `claudia-ai-server` (E7.1's
call). Supersedes D1889 in part: its "AI host process" is this AI server, and only the local model moves there.
