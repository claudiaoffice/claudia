---
id: D1854
title: "One About dialog for every client, the page's; it lists the language data of the server"
status: current
applies-to: all
date: 2026-12-06
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1854 · One About dialog for every client, the page's; it lists the language data of the server

**Help ▸ About opens the page's About dialog (`AboutDialog.vue`) in every client: a browser tab, and the Windows,
macOS and Linux clients, whose menus hand the action to the page. The Linux client has no About dialog of its own any
more. The dialog shows the app, the three links of D28 (Website, Report an Issue, Legal) and a section that opens,
"Data and licences": for each language package the server has, every source of its data with a link and its licence
(`GET /api/languages`), and a link to the list of the libraries Claudia uses (`docs/third-party.md`, made from the
lock files by `scripts/third_party.py` and checked by a test).** About is a page action whose key the shell binds
(Ctrl+Shift+F1); like every page action it waits for the page, so it is greyed out while no page is shown (the server
cannot be reached).

**Notes.** The owner's choice of 2026-12-06 (E17.9): with data from the server in the dialog, two copies kept alike by
hand (the web dialog and the Linux client's GTK one, D28) could no longer be kept alike. Supersedes D28 in part: the
Linux client's own dialog, `manifest.about_links()` and the `.about-link` style are gone; one dialog shared by all
apps, with each app's logo and the three links, stands.
