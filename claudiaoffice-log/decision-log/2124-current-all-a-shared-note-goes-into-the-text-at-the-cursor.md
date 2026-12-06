---
id: D2124
title: "A shared note goes into the text at the cursor as an ordinary edit; the mark on the original is private"
status: current
applies-to: all
date: 2026-12-05
round: "E16.8 Private notes (branch e16-8-private-notes)"
supersedes: []
superseded-by: []
---

# D2124 · A shared note goes into the text at the cursor as an ordinary edit; the mark on the original is private

**Sharing a private note (D1113) puts a copy of it into the document's content where the person's cursor is, as an
ordinary edit of hers: its text as plain text, its picture as a new picture, the same as pasting them there.** The
edit is in the history, can be redacted and is attributed to her like any other; nothing in it names the note or the
scrapbook. Her window makes the edit with the requests it already uses for pasting and for inserting a picture, and
then asks the server to mark the note as shared (`scrapbook_mark_shared`). The mark is the time of the last share,
kept with the note in her private notes; only she sees it ("shared on …"), and sharing again moves it.

**Notes.** Decided by the owner on 2026-12-05, between the text, the chat, and both: the chat holds text only, so a
picture note could not be shared there, and D1110 rules out a shared part of the scrapbook. The mark is set after the
edit and is not tied to it: an edit that is undone leaves the mark, and the mark says nothing about where the copy is,
so the copy stays independent. Where "the cursor" is in computes (the selected cell) and creates (the current slide)
follows what pasting does there. The button that shares a note is in the scrapbook panel (E16.7).
