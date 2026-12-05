---
id: D1115
title: "Menu entries and keys of the workflow feature"
status: undecided
applies-to: all
date: 2026-11-18
round: "Workflow: focus, corkboard, scrapbook and the private notes (first round)"
supersedes: []
superseded-by: []
---

# D1115 · Menu entries and keys of the workflow feature

**Proposal, the same in all three apps: View ▸ Corkboard Ctrl+Alt+K; View ▸ Scrapbook Ctrl+Alt+B; View ▸ Focus mode Ctrl+Alt+F; Tools ▸ Quiet ai and chat Ctrl+Alt+Y; Tools ▸ Session intent… Ctrl+Alt+I; Edit ▸ Jot to scrapbook… Ctrl+Alt+J; Edit ▸ Pin to selection Ctrl+Alt+P; Edit ▸ Mark as open point Ctrl+Alt+R; Next open point F8, previous Shift+F8.** Ctrl+Alt was chosen to stay clear of the browser, of GNOME's Ctrl+Alt+T, and of the AltGr combinations of German and Polish keyboards. Every entry is translated through gettext and works without colour alone (BITV).

**Notes.** Undecided until tried on all three clients; the desktop menus (GTK, Neutralino) need the entries in the same commit as the web app's.

On 2026-12-05 the owner agreed to use these keys for the first scrapbook. Two of them are already taken in the menu manifest, though: Ctrl+Alt+B is Insert ▸ Text Box and Ctrl+Alt+P is View ▸ Page View. View ▸ Scrapbook and Edit ▸ Pin to selection therefore need other keys; this stays undecided until the owner picks them. Every Ctrl+Alt and Ctrl+Shift+Alt key with S or P is taken as well (Download, Share…, Page View, Continue Previous List). Ctrl+S and Ctrl+P are Save and Print. Of the Ctrl+Alt letters, only J is free under the manifest's rules: E, M and Q are AltGr letters on a German keyboard, and L and T belong to the desktop. Ctrl+Shift+Alt+O is not free: D1617 gives it to Tools ▸ Bibliography…. D1617 also gave View ▸ Scrapbook Ctrl+Shift+Alt+6 (and Quiet mode 4, Corkboard 5), which replaces this proposal's Ctrl+Alt+B for the scrapbook. Superseded in part, 2026-12-05, by D1119: the scrapbook's three entries are Ctrl+Shift+Alt+6, Ctrl+Alt+J and Alt+P; the other entries stay proposals.
