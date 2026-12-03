---
id: D1756
title: "With several objects selected, what acts on one object is not offered; \"an object\" in a menu rule is one object"
status: current
applies-to: creates
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1756 · With several objects selected, what acts on one object is not offered; "an object" in a menu rule is one object

**In the menus workbook, a rule that says "selection: an object …" (that can turn, that holds text, on the grid) holds for exactly one selected object; "selection: something" holds for any number.** So with several objects selected, Rotate By…, the list entries and Release from Grid are not shown (D1600), as D1745 wants for turning. Arrange's two rules ("an object with something in front of it / behind it") are the exception: they take the selection as a block, which is at the front when nothing else lies in front of any of it (D1745). The entries whose rule says "something" but that act on one object (Name & Describe…, Edit Text, Style ▸ Apply… and Edit…, Reference in Chat) stay shown and say "Select one object for this." when their key is pressed or they are chosen with several selected, in the menu bar and in the object's menu. A Shift and a press on a selected object takes it out of the selection again. Several objects move as a whole: the box around them stays on the slide, and they leave the grid alone (each keeps its own offset from it).

**Notes.** Taken while building step 3 of E10.1 (several objects at once), where D1745 says what several objects do together but not what the other entries do; for the owner to confirm. Edit ▸ Select All Objects (Ctrl+A) is creates' own until computes and composes get several objects with their stories; while words are being written, its key selects all the words (D1745). Cut and Copy of several come with D1751 (step 4).
