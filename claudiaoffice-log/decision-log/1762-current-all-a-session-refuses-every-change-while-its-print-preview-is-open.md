---
id: D1762
title: "A session refuses every change while its window's print preview is open, except what belongs to printing and the chat"
status: current
applies-to: all
date: 2026-12-01
round: "UX-103: the print preview narrows the menus and keeps its pages (branch ux-103-print-preview-menus)"
supersedes: []
superseded-by: []
---

# D1762 · A session refuses every change while its window's print preview is open, except what belongs to printing and the chat

**The menus (D1760) are not the only way in:** a key the page listens for itself, a paste, a drag, an object gesture,
the history panel's restore and the ai's proposals all reach the session. So the session's one request path
(`BaseSession.call`, E11.7) refuses, while the window's preview is open, every request that would change the document,
before anything is sent, and says "Not while the print preview is open." as a warning.

**A request changes the document** when it is a `write`, when it carries the revision it is based on (`base`: the edits
of composes that go out as an `attempt`), or when it moves through the history (undo, redo, the proposals and answers of
a restore, discarding a side history, a redaction).

**What still goes out:** the page setup of a text, a workbook or a sheet, a presentation's print setup and the language
(how a document prints is a step for everybody, D917), the record that she printed (D1271), the chat and every read.

**The preview is the window's, not the server's:** the server does not know it is open, and another window of the same
person may still change the document. `usePrint` tells the session when the preview opens and closes.

**Notes.** Agreed with the owner 2026-12-01 (UX-103): chat messages stay allowed. A message to the ai that asks it to
act is sent as any chat message; what the ai then changes arrives like another person's step, and the frozen pages do
not show it (D1761).
