---
id: D1120
title: "The scrapbook panel opens over History & Chat, at the dock's width"
status: current
applies-to: all
date: 2026-12-06
round: "Workflow: the scrapbook's first version (second round)"
supersedes: []
superseded-by: []
---

# D1120 · The scrapbook panel opens over History & Chat, at the dock's width

**The floating scrapbook panel (D1117) opens on the right, exactly over the History & Chat dock: as wide as the dock
(340), from under the toolbar to the status bar.** The page and the pin flags in its margin are never covered when it
opens. Closing it shows History & Chat as it was. It can still be moved and remembers where it was put, as Search &
replace does. With History & Chat hidden it opens in the same place, at the right edge of the window.

**Notes.** Decided by the owner on 2026-12-06, from four options: over History & Chat; moving the page aside when the
panel opens; giving the page less room on both sides; or going back to a dock. A panel on the left, under the menu bar,
covered the page at every width tried (260, 320, 380). The designs are the Penpot pages "E16 Scrapbook panel" (left,
the widths tried) and "E16 Scrapbook panel, right" (this decision).

**Search & replace stays a panel of its own, where it opens today** (owner, 2026-12-06): `SearchPanel.vue` puts it
16 px to the left of the dock, so with both open it sits beside the scrapbook, not on top of it. One panel with two tabs
(screen R4) was not chosen. Drawn with this decision but not decided by it:

- A counter in the panel's header of what waits for the person in History & Chat while the panel covers it ("1 in
  chat"); clicking it closes the panel.
- How much of a narrow window's page the panel covers when History & Chat is hidden.
