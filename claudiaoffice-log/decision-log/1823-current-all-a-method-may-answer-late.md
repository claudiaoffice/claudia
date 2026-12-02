---
id: D1823
title: "A method registered with late=True answers late: the connection awaits its work and answers other requests meanwhile; what leaves is recorded when it reaches the window"
status: current
applies-to: all
date: 2026-12-02
round: "One office format interface; import and export on the worker pool (E3.17, branch e3-17-office-formats)"
supersedes: []
superseded-by: []
---

# D1823 · A method registered with late=True answers late: the connection awaits its work and answers other requests meanwhile; what leaves is recorded when it reaches the window

**Settled by the owner on 2026-12-01 (grilling Q2 (a), Q11, Q12, A4).**

* **On the wire nothing changes but the time.** `MethodTable.method(..., late=True)` declares it; the method returns a
  `protocol.Later`; `Connection.handle` awaits its work in a task and sends the answer to the request's id when it
  is done, refused as a sync method's would be. `describe` says `late` of every method. The web app matches answers
  by id and has no timeout, so neither the web app nor the desktop clients change. `export_office` is the first.
* **Turned down:** the export as an HTTP download (a route of its own with its own sign-in, every client changed);
  worth it only if large files over the WebSocket become a problem.
* **The exit record (D1271)** of a late answer is written when the file is handed to the window; a window that is
  gone by then gets nothing, so nothing left the document and nothing is recorded.
* **Not the DocumentExecutor (A1 of E3.15):** an export changes nothing, so it needs no check against the revision; that
  design stays open for E3.15.
