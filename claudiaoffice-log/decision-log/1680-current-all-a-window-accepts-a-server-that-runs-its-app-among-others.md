---
id: D1680
title: "A desktop window accepts a server that runs its app, alone or among others"
status: current
applies-to: all
date: 2026-11-29
round: "CODE-108, E3.12 closing (branch `code-108-multi-app-connect`); asked by the owner on 2026-11-28"
supersedes: []
superseded-by: []
---

# D1680 · A desktop window accepts a server that runs its app, alone or among others

**When a desktop window checks a server (to connect, to switch place, to add a server), it reads `/api/docs` and accepts
the server if the window's app is one the server runs: `"app": "<name>"` for a server of one app (D433), or `"app": null`
with that app in `"apps"` for a server of all three (D430). A server that runs other apps only is refused as
`wrong_app`, and the message names what the server runs ("That server runs Composes and Computes. This window is Creates —
open it there."). An answer that is neither shape, or whose `apps` holds no app this build knows, is `not_claudia`; apps
this build does not know are ignored, so a newer suite does not lock out an older window.** The window starts on its
private server without a check (D445), and switching back to it goes through the same check.

**Why.** CODE-108: the check read `"app": null` as "not a claudia server", so no window could open "Shared on this
computer" (D1622) once the service ran all three apps. The owner's goal state is that a person moves between her private
place and the shared place from any of the three apps.

**Notes.** The check stays in two twins (`clients/neutralino/src/connection.ts`, `clients/linux/.../connection.py`), tested
with the same cases. 401, 403 and 404 on `/api/docs` still go to the hello check, as before.

**Alternatives.** Ignoring `app` and accepting any claudia server: a window on a one-app server of another app would open
and then show the wrong front page (D444). Asking the server for the window's app by address: the server cannot tell a
window from a browser tab.
