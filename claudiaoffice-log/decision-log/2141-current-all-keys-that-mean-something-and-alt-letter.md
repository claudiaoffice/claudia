---
id: D2141
title: "Keys that mean something: known keys first, Alt and a letter for the tools used often, Cmd+Ctrl on a Mac"
status: current
applies-to: all
date: 2026-12-06
round: "The shortcut review of the menu workbook (E5.31, branch `claude/menu-shortcut-keys-review-ecf5d7`, 2026-12-06)"
supersedes: []
superseded-by: []
---

# D2141 · Keys that mean something: known keys first, Alt and a letter for the tools used often, Cmd+Ctrl on a Mac

**An entry used often gets the key people know from another office suite, or else a short key whose letter is the
entry's. Alt and a letter is allowed (the owner, 2026-12-06), for Claudia's own tools and panels used often, dialog or
not: never D, F or E, nor an arrow (the browser's: address bar, menu, Back and Forward), nor a menu's own first letter
(F, E, I, O, V, T, H; Alt+P is the scrapbook's Pin to Selection, D2101). On a Mac such a key is Cmd+Ctrl and the letter,
because Option and a letter types a character there (@, €, the brackets on a German Mac, which the key table's match by
the key's place would otherwise take); where macOS or another entry has Cmd+Ctrl and the letter, the entry keeps its
former key on a Mac.**

| Entry | Was | Now | macOS |
|---|---|---|---|
| Format ▸ Group, Ungroup (creates) | Ctrl+Shift+Alt+2, 3 | Ctrl+G, Ctrl+Shift+G (PowerPoint) | Cmd+G, Cmd+Shift+G |
| Format ▸ Arrange ▸ Bring to Front, Send to Back (creates) | Ctrl+Shift+Alt+Home, End | Ctrl+Shift+↑, ↓ (Google Slides) | Cmd+Shift+↑, ↓ |
| Insert ▸ Table… (composes) | Ctrl+Shift+Alt+T | Ctrl+F12 (LibreOffice Writer) | Cmd+F12 |
| Tools ▸ Ask ai…, Help ▸ Ask ai… | Ctrl+F1 | Alt+A | Cmd+Ctrl+A |
| View ▸ Who Wrote What | Ctrl+Alt+U | Alt+W | Cmd+Ctrl+W |
| Tools ▸ Random Generator ▸ Generate… (computes) | Ctrl+Alt+R | Alt+R | Cmd+Ctrl+R |
| Format ▸ List ▸ All Numbering… | Ctrl+Shift+Alt+J | Alt+N | Cmd+Shift+Option+J (Cmd+Ctrl+N is Name & Describe…) |
| View ▸ Scrapbook | Ctrl+Shift+Alt+6 | Alt+S | Cmd+Ctrl+S |
| View ▸ Quiet Mode (workbook, not built) | Ctrl+Shift+Alt+4 | Alt+Q | Cmd+Ctrl+Shift+Q (Cmd+Ctrl+Q locks the screen) |
| View ▸ Corkboard (workbook, not built) | Ctrl+Shift+Alt+5 | Alt+C | Cmd+Ctrl+C |

**An arrow with Ctrl, Cmd or Alt no longer moves a selected object on a slide**: it belongs to the menus, so Ctrl+Shift+↑
brings the object to the front without nudging it first (`nudgeOf` in `web/app/lib/geometry.ts`).

**Notes.** "Opens a dialog" was considered as the meaning of Alt and not taken: a person learns a key by its letter
and by habit, and the "…" of the label already says that a dialog follows; Search & Replace keeps Ctrl+F. Ctrl+Alt
stays the block of the app's own commands (D360), Ctrl+Shift+Alt that of the rare and weighty ones. To be tried: that
Firefox (whose menu bar has Alt+S, Alt+V, Alt+B, Alt+T, Alt+H) and Chrome on Windows and Linux leave the new Alt keys and
Ctrl+G to the page, and the Cmd+Ctrl keys on a Mac. Open with the owner: whether a rare entry may have no key at all
(coding standards §12 asks a key of every entry), which would free the long keys the rule left.
