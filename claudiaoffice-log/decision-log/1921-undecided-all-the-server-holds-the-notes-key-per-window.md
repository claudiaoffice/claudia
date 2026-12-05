---
id: D1921
title: "The server holds a person's private-notes key in her windows only, and her scrapbook reaches her alone"
status: undecided
applies-to: all
date: 2026-12-05
round: "E16.8 Private notes (branch e16-8-private-notes)"
supersedes: []
superseded-by: []
---

# D1921 · The server holds a person's private-notes key in her windows only, and her scrapbook reaches her alone

**Made while building the server's slice of E16.8; the owner has not seen it yet (proposal, built).** D1265 says the
server holds the key to a person's private notes only while she is connected; this is how.

- **At login** (a password, a new document, or the recovery key), the key to her private notes is kept for a moment
  beside the document's pending keys, under her name. The window her login opens takes it; nobody else's can. A
  viewer's is not kept at all (D1118).
- **Each window holds its own copy**, in memory, and forgets it when it closes. No key is written anywhere, kept per
  document, or shared between windows, and the AI never has one (D1114).
- **The scrapbook methods** (`scrapbook`, `scrapbook_image`, and the changes: `scrapbook_jot`, `scrapbook_add_image`,
  `scrapbook_edit`, `scrapbook_remove`, `scrapbook_make_folder`, `scrapbook_rename_folder`, `scrapbook_remove_folder`,
  `scrapbook_file`, `scrapbook_pin`, `scrapbook_unpin`) work with the asking window's key only. Their answers go to the
  window that asked, like every answer; nothing is broadcast, and nothing enters the history or the journal. A change
  answers the whole scrapbook as it now is (without the image bytes, which `scrapbook_image` gives one at a time).
- **The file work happens off the event loop** (late answers, D1823): reading and writing private notes rewrites the
  document file. One person's changes are made one after the other, so two of her windows never lose each other's.
- **The server makes a note's or a folder's id** (random) and its time; the client never chooses them.
- A server whose store keeps no document files (the memory and plain stores of tests and demos) answers
  `unavailable`. A viewer, and a window that holds no key, is refused.

**Notes.** Kept per window, not per person and document, so that forgetting it needs no counting: the last window
that closes takes the last copy with it. What-if copies do not try scrapbook methods: they are not edits of the
content. Her other open windows are not told about a change yet; the scrapbook panel (E16.7) asks again when it opens.
