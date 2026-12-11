---
id: D1708
title: "The reasons in the print preview's notes are translated"
status: current
applies-to: all
date: 2026-11-30
round: "Rotation drawn and printed alike (E10.31; UX-51, CODE-115 to CODE-118; branch `rotation-drawn`); agreed with the owner on 2026-11-30"
supersedes: []
superseded-by: []
---

# D1708 · The reasons in the print preview's notes are translated

**The layout library says why something cannot be printed (or not all of it) as an English template with its
values (`reason` and `values` of a `Note`, the templates listed in `NOTE_REASONS`); the web says each through a
catalogue entry of its own (`print/note-reasons.ts`).** The type system holds the two lists together: a template the
web does not say is a type error, and a test checks that the web's English is the layout's.

**Notes.** Before this the preview put the layout's English reason into a translated sentence, so a German preview
read "Ein Objekt kann nicht gedruckt werden: its outline is missing." The new note of D1702 needed it.
