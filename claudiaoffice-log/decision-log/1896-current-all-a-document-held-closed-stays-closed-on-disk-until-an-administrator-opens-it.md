---
id: D1896
title: "A document held closed after three deaths stays closed, across restarts of the server, until an administrator opens it again"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S4 (#708; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1896 · A document held closed after three deaths stays closed, across restarts of the server, until an administrator opens it again

**After three deaths in five minutes (D1886) the supervisor holds the document closed and writes so to the server's
state folder (`supervisor/held.json`), so that restarting the server does not open it again. A hello for it is refused
with `held` and the close code 4513 (`HELD_CLOSE`), which the apps take as final: "This document cannot be opened
right now; the administrator has been told." The log has an error line. `GET /api/admin/documents/held` lists the
documents held closed and `POST /api/admin/documents/held/{app}/{id}/reopen` opens one again, forgetting its deaths;
the page for them comes with the settings page of document processes (S8). The deaths that lead to it are counted in
memory only.**

**Notes.** Owner, 2026-12-04, Q3 of #708: "Why not on disk? Looks more reliable to me". Held in memory only, a restart
of the server would quietly open a document that crashed three times, and an administrator restarting for another reason
would never hear of it. The price: a document stays closed after an update that fixed its crash, until somebody opens
it again. A server whose documents run in its own process has no supervisor and holds none.
