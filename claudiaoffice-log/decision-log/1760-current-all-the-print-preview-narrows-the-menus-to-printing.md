---
id: D1760
title: "While the print preview is open, the menus offer only what belongs to printing, leaving and the window, for its own reason"
status: current
applies-to: all
date: 2026-12-01
round: "UX-103: the print preview narrows the menus and keeps its pages (branch ux-103-print-preview-menus)"
supersedes: []
superseded-by: []
---

# D1760 · While the print preview is open, the menus offer only what belongs to printing, leaving and the window, for its own reason

**While a window's print preview is open, its menus keep only File ▸ Print…, Close and Quit, View ▸ Dark Mode, all
of Preferences and all of Help.** Every other entry is left out, in all three apps and all clients; a menu with nothing
left is its one greyed line, as for anything else (D1603): "Nothing to insert: not while the print preview is open."
Closing the preview brings the whole menu back. A key of an entry that is left out does nothing and says the same
sentence (D1604).

**It is a reason of its own, `preview`, first in the order of D1642**, not "you can only look": an editor who opens the
preview has not lost her right to change the document, and is told why in words that fit. In Preferences ▸ Shortcuts
it is "not now".

**The entries that stay are marked, not the ones that go.** The workbook's "Fits when" carries the condition
`preview: also in the print preview` on each entry that stays; every rule without it fails while the preview is open
(`judge` adds the condition `NOT_IN_PREVIEW`, which the workbook never writes). So an entry added later is hidden in the
preview unless someone decides it belongs there, and the list the owner reviews is short. Many entries open to everyone
(Search and Replace…, Names…, Download) make no sense in the preview: "role: editor or owner" could not have said it.

**Download, Export and the rest of File go too:** they write the live document, not the pages shown, and would mislead.

**The shells need nothing new:** the page tells them what is left out (`action_state`, `visible`, `empty`, D1645), and
the shared collapse fixture has a case for the File menu in the preview.

**Notes.** Agreed with the owner 2026-12-01 (UX-103): the entries that stay; D1603's greyed line for an empty menu; a
reason of its own rather than the viewer's. Help ▸ Ask ai… stays with Help; its key runs by the rule of its first place,
Tools ▸ Ask ai…, which goes, so in the preview the key says why instead of opening the chat (the Help entry still
works).
