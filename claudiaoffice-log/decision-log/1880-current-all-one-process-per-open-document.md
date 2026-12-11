---
id: D1880
title: "On a server, every open document runs in a process of its own"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: [D436]
superseded-by: []
---

# D1880 · On a server, every open document runs in a process of its own

**On a server, every open document runs in its own process, behind the main process. The main process keeps the
sockets, the web app, the administration, the fonts, the hyphenation patterns, the supervisor and the count of open
documents; the document's process keeps its hub, its journal, its people and its keys. A crash, an out-of-memory kill or
a hang then costs one document, not the server. When an idle document is unloaded its process ends, and its memory goes
back to the system.**

**Notes.** Owner, 2026-12-04 (Q3): "why not one worker per document? If a single computation (starting in one doc) can
freeze the server, the same would happen if we split by app, and all open computes docs freeze from a computation in one
of them." D436 had one long-lived process per app (module); a process per app isolates apps from each other, not
documents, which is what the story asks for. D16 already treats a document as state served from one thread, so a
document is the natural boundary.

Supersedes D436. What D436 said still stands in this form: the work is done in two parts (heavy jobs off the loop, then
processes), logins happen where the document lives (D1881), a supervisor restarts what dies (D1886), and the desktop
keeps everything in one process (D1888). D430 is untouched: one server, the apps as modules.

Costs, measured on 2026-12-04 on the owner's machine: `import claudia_server.hub` takes 1.5 s and 117 MB, because it
loads all three apps, FastAPI and the readers and writers; one app's kernel is 26–32 MB. So a document process imports
only its app, the core and the hub, and is started from a forkserver that has them loaded already. The first slice
measures against two budgets: at most 60 MB for an idle document process, at most 150 ms to open a document. If they are
missed, this decision is reopened before anything else is built on it.
