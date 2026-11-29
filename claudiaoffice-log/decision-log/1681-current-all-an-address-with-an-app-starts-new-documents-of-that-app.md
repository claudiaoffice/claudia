---
id: D1681
title: "A browser tab opened with ?app= starts new documents of that app"
status: current
applies-to: all
date: 2026-11-29
round: "CODE-108, E3.12 closing (branch `code-108-multi-app-connect`); asked by the owner on 2026-11-28"
supersedes: []
superseded-by: []
---

# D1681 · A browser tab opened with `?app=` starts new documents of that app

**On a server of several apps, the front page opened as `/?app=composes`, `?app=computes` or `?app=creates` offers that
app's kind (text, spreadsheet, presentation) already chosen in the new-document dialog. The person can still pick another
kind. An `?app=` that names no app (unknown, empty, other case) is the page for every app, as without it.** The list
still shows all apps unless the address filters it (as D443 says), and the tab keeps showing all apps with the place's
name as its headline (D444). Desktop windows are unchanged: their own app is the window's app (D444).

**Why.** With one server for all apps (E3.12) the browser scripts and the three bookmarks `/?app=…` no longer reach a page
of one app; they reach the page of the suite, which asked for the kind every time (D443). People who bookmark an address
with an app mean that app, and so do the E2E scripts.

**Changes D443**: "asks for the kind every time" now holds only where the address names no app.

**Alternatives.** Keeping the question every time: every bookmarked address needs one click more, and the scripts a helper.
Filtering the list by the app too: the person would not find her other documents in that tab (D444).
