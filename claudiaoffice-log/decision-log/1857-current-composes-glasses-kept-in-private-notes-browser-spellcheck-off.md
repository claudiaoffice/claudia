---
id: D1857
title: "Glasses on/off is kept in her private notes (her browser for a viewer); the browser's spell checker is off in a document's text"
status: current
applies-to: composes
date: 2026-12-06
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1857 · Glasses on/off is kept in her private notes (her browser for a viewer); the browser's spell checker is off in a document's text

**Which glasses a person wears in a document, and what she dismissed there, are kept in her private notes of that
document (E16.8), so they follow her to every client. A viewer, who has no private notes, and anyone on a server
that keeps none, keeps them in her browser for that document, as AI mode is kept. The browser's own spell checker is
off in all of a document's text in composes (body, table cells, text boxes), with the glasses on or off; Claudia's
spelling glasses are the one spell checker.** View ▸ Writing holds only the glasses that work: Spelling (F7), Next
gloss (Alt+F7) and Previous gloss (Alt+Shift+F7) go into the menus workbook now, their macOS keys marked to be checked
on a Mac; Readability, Prose, Thesaurus and Document-specific dictionary… come with their stories. "Set its language
to …" (E17.7) and "Ignore in this document" / "Add to document-specific dictionary" (E17.8) come with those stories.

**Notes.** The owner's answers of 2026-12-06 to the questions before the specs of E17.6 and E17.3, built together
(branch `e17-6-e17-3-glasses-and-spelling`). Supersedes D1842 in part: D1842 said "like AI mode, in her part of the
document"; AI mode is in fact kept in one browser (`web/app/lib/ai-mode.ts`), and the private notes are the only
per-person store in a document. Chosen over the browser only (a reload on another client would start with the glasses
off) and over the private notes only (a viewer could not keep her glasses on). The browser's checker "always off,
everywhere" over "off only where the glasses read". Detail: `notes/e17-6-e17-3-architecture.md`.
