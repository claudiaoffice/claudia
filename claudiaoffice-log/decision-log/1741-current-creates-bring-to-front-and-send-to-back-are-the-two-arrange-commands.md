---
id: D1741
title: "Bring to front and Send to back are the two Arrange commands; one step back or forward does not exist"
status: current
applies-to: creates
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1741 · Bring to front and Send to back are the two Arrange commands; one step back or forward does not exist

**Format ▸ Arrange holds Bring to front, Send to back and Objects here…, repeated in the object's menu.** Bring forward and Send backward do not exist: one place in the stack is reached through the *Objects here* list (D1742). Each command is one command in the history (`core.RestackObject`), one entry that names the object and its places ("Bring to front: Back, 3 → 1 of 3"; the exact words are written with the first test), and one undo. A command that would change nothing is not shown (D1600): Bring to front on the front object, Send to back on the back one; its key gives a notice instead ("Front is already in front") and adds nothing to the history (D1604). A viewer's key gets "Only editors and owners can group or arrange objects." (D1615). Keys are placeholders (Ctrl+Shift+Alt+Home / End) until the menus workbook has the rows and its key-clash check has run.

**Notes.** The owner, 2026-11-30: "the send-one-back etc. … sucks bad"; his idea of the list replaced the stepping commands of the first mock-ups. Answers to `specs/creates/stack-order.review.md`, 2026-12-01 (all defaults).
