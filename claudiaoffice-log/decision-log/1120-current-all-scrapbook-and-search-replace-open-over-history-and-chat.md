---
id: D1120
title: "The scrapbook and Search & replace open over History & Chat, at the dock's width"
status: current
applies-to: all
date: 2026-12-06
round: "Workflow: the scrapbook's first version (second round)"
supersedes: []
superseded-by: []
---

# D1120 · The scrapbook and Search & replace open over History & Chat, at the dock's width

**The floating scrapbook panel (D1117) and the Search & replace panel open in the same place: on the right, exactly
over the History & Chat dock, as wide as the dock (340), from under the toolbar to the status bar.** The page and the
pin flags in its margin are never covered when either opens. Closing a panel shows History & Chat as it was. Each can
still be moved and remembers where it was put. With History & Chat hidden, each opens in the same place, at the right
edge of the window. They stay two panels; neither shows a count of what waits in History & Chat. **When both are
open, the one opened last lies on top of the other, moved 24 px left and down, so the edge of the one underneath
shows;** clicking that edge, or opening it again (Ctrl+F, Ctrl+Shift+Alt+6, or its menu entry), brings it to the
front.

**Notes.** Decided by the owner on 2026-12-06. Of four options for the scrapbook (over History & Chat; moving the page
aside when the panel opens; giving the page less room on both sides; back to a dock) this was chosen, because a panel
on the left, under the menu bar, covered the page at every width tried (260, 320, 380). The owner then put Search &
replace in the same place, which settles how much of the page either covers. This supersedes in part D282, which put
Search & replace at the right of the document area, over the document (`SearchPanel.vue`: 16 px left of the dock). Not
chosen: one panel with two tabs, Search & replace and Scrapbook; a counter in the panel's header of what waits in
History & Chat.

How both look when open was chosen from the Penpot page "E16 Scrapbook and Search & replace" (S4): the panel opened
last is the one the person wants at that moment, and each keeps its full height. Not chosen: side by side, which covers
the page (S2), and the dock's column shared, each half as tall (S3). Proposed, not decided: moving the one on top down
only, not left, so that nothing covers the page, with the edge of the one underneath tall enough to show its title.

The designs are the Penpot pages "E16 Scrapbook panel" (left, the widths tried), "E16 Scrapbook panel, right" and "E16
Scrapbook and Search & replace".
