---
id: D2123
title: "A person exports her own private notes as one page, never with the document; the dialogs say what is lost"
status: current
applies-to: all
date: 2026-12-05
round: "E16.8 Private notes (branch e16-8-private-notes)"
supersedes: []
superseded-by: []
---

# D2123 · A person exports her own private notes as one page, never with the document; the dialogs say what is lost

**Approved by the owner on 2026-12-05 (the review of `specs/document-file/private-notes-dialogs.feature`).**

- **The export of her private notes is one HTML page**, `<document> – my private notes.html`, that opens in any browser
  and prints: the notes by folder (the Inbox first), each with its text, its picture shown inside the page, the time it
  was made and the words it was pinned to. Nothing else of the document is in it.
- **Where she exports them:** in the leave dialog now, and in the scrapbook panel when it is built (E16.7). Never in
  File ▸ Export: exporting the document never takes anybody's private notes along (D1111). An export of her own notes
  is not an export of the document and is not recorded in its audit chain (D1271): the record would tell the others
  that she has notes.
- **The leave dialog of an owner or editor** says, under what it says now: "Your private notes in “{doc}” are deleted
  when you leave. Nobody can get them back afterwards.", with the button "Export my private notes…". It says so
  whether or not she has notes. **A viewer's leave dialog says nothing about private notes**: viewers have none (D1118).
- **"I forgot my password"** says, above its fields: "The recovery key gives you a new password and keeps your role. It
  cannot open your private notes: your scrapbook in this document starts empty again." Nothing has to be confirmed.
  This is what D1111 asks of the key-loss dialog; a recovery code of a person's own for her notes was offered and is
  not part of this story.
- **Changing one's password keeps one's private notes**; no dialog changes.

**Notes.** The owner's remove dialog already says "Any private notes of this person are deleted." (D1112).
