---
id: D1050
title: "The unencrypted export carries the kept fonts as parts of their own (format version 3)"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1050 · The unencrypted export carries the kept fonts as parts of their own (format version 3)

**`export_claudia` (D1270) writes the fonts the document keeps that a copy carries (D1044: those a style asks for and,
with the history, those its checkpoints asked for) as entries `fonts/<sha256>`, each listed in `export.json` with its
hash and size like every other part.** The format is `claudia-export 3`; the reader still reads version 2 (version 3
without fonts) and refuses a newer one with a sentence, as before. A font whose bytes are not the hash its name says is
refused, and an export carries at most 256 fonts.

**Importing such an export keeps its fonts again**, through the same door as every font (D1048), but without leaving
out families the server has: the document it was made of kept them, and its pins say *kept*.

**Notes.** Pre-release, so the change of version needs no migration (coding standards §4); version 2 files stay
readable because nothing else changed in them.
