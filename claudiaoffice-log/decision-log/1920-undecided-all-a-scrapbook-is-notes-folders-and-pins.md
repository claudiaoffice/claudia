---
id: D1920
title: "A scrapbook is notes, folders and pins, kept in the private domain as one record and one block per image"
status: undecided
applies-to: all
date: 2026-12-05
round: "E16.8 Private notes (branch e16-8-private-notes)"
supersedes: []
superseded-by: []
---

# D1920 · A scrapbook is notes, folders and pins, kept in the private domain as one record and one block per image

**Proposal, built in the kernel (`claudia_core.scrapbook`); the owner has not confirmed the words "note" and "pin".**

- **A note** is one thing in a person's scrapbook: a text, or an image with an optional text. It has an id, the time it
  was made, at most one folder of the person's own (none: it is in the Inbox), and any number of **pins**.
- **A pin** links a note to a spot in the document: an element id and, optionally, the words it was pinned to (D1108).
  The glossary already uses "place" for a server and "item" for a list paragraph, so the scrapbook uses neither.
- **Folders** are the person's own, each with a name unique in her scrapbook (letter case ignored). Removing a folder
  puts its notes back into the Inbox; nothing is lost. The Inbox (notes in no folder) and Media (the image notes) are
  views, not folders, so they can never be out of date (D1117).
- **The kernel knows no clock and makes no ids.** Whoever changes a scrapbook passes the note's id and the time, as for
  every command, so the model stays pure and its tests deterministic.
- **How it is kept** in the person's private domain (D1265, D1283): the first block is one JSON record (`format`,
  `version`, the notes, the folders, the ids of the images in order), and each image follows as a block of its own,
  its bytes as they are. An image is identified by the sha256 of its bytes, as in the asset store, and the record says
  which block holds which, so a reader checks each block against its id. Empty private notes (no blocks) read as an
  empty scrapbook. A record of a newer version is refused, never guessed at or rewritten.
- **Limits**, checked when a note is made and again when a scrapbook is read: an image as in the asset store
  (`MAX_IMAGE_BYTES`); a note's text 20,000 characters; 5,000 notes; 200 folders, each name 1 to 80 characters; 50
  pins per note, an element id at most 200 characters, a pinned quote at most 300.

**Notes.** One record for the notes and folders, not one block per note: `write_private` replaces the whole chain on
every write anyway, and one record is read and checked in one step. The images are blocks of their own so that the
record stays small and an image is never base64-encoded in it. What this costs: every change rewrites the person's
whole chain, which is fine for notes and a handful of images and is measured in the server's slice.
