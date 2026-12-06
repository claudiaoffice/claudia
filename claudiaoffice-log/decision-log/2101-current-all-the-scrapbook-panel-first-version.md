---
id: D2101
title: "The scrapbook panel's first version: removing with Undo, adding pictures, folders, Pin on the Mac"
status: current
applies-to: all
date: 2026-12-06
round: "E16.7 Scrapbook (branch e16-7-scrapbook-panel)"
supersedes: []
superseded-by: []
---

# D2101 · The scrapbook panel's first version: removing with Undo, adding pictures, folders, Pin on the Mac

**What the panel does in its first version (D1117, D1120), beyond what those decisions say:**

1. **Removing a note** happens at once; the panel shows "Note removed · Undo" for 10 seconds, and Undo puts it back.
   There is no confirmation dialog.
2. **A picture becomes a note** three ways: dropped on the panel, pasted into the jot field (Ctrl+V), or with
   ⋯ ▸ Add picture….
3. **The panel's ⋯ menu** holds New folder…, Add picture… and Export my private notes… (D1922).
4. **A note moves into a folder** by dragging its row onto the folder, or with Move to… in its card.
5. **Media** lists every picture note, wherever it is filed; the **Inbox** lists every note that is in no folder of
   the person's. A picture note can show in both.
6. **Alt+P with no note selected** opens the panel and says "Select a note to pin it to the words you selected"; it
   never makes a note by itself.
7. **Pin to selection on the Mac** is Cmd+Control+P (⌘⌃P), because Option+P types "π" (D1119). ⌃⌥P, first agreed,
   is Present ▸ From Beginning in creates on the Mac; ⌘⌃ is the pattern of the other Mac keys (⌘⌃N, ⌘⌃H).
8. **Esc** closes the panel when the focus is in it, as with Search & replace.
9. **A moved panel** opens again where it was last put, in that window, until the window closes; a new window opens it
   over History & Chat (D1120).
10. **The card** of a note shows its whole text, its picture, when it was made, its places with Go, "shared on …" if
    it was shared (D1923), and the buttons ＋ Place, Share into document, Move to… and Remove.
11. **No "Here" filter** (only the notes pinned where the cursor is) in this version (D1117).

**Notes.** The owner accepted the eleven proposed answers of the review of `specs/workflow/scrapbook.feature` on
2026-12-06. **Later, not in this version:** a trash for notes, so that a removed note can be recovered after the
10 seconds of Undo (the owner, 2026-12-06). Until then a removed note is gone from the private notes; the person's own
export (D1922) is the only copy.
