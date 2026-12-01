---
id: D1045
title: "A document's windows get its font files through the document, and only the files it pins or is shown with"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1045 · A document's windows get its font files through the document, and only the files it pins or is shown with

**The server says, for every family a document's styles ask for, which files it is shown with here (`shown_with` in
the rows of `fonts_in_document`): the pinned files when they are all here (from the document's kept fonts or the
server's), else the family's files that are here (the document's own before the server's, as a pin takes them), else
the files of its stand-in, else none (missing).** The windows draw with exactly those files and the print preview lays
out with them (D1046); nobody works them out a second time in a client.

**A window gets a file by its hash through the document's own connection: `font_file` (`sha256`), in the three apps,
for every role, a viewer too (it reads the content).** It answers `{sha256, family, style, weight, italic, axes,
outlines, data}` (the bytes as base64) for a hash the document pins now (any pin, so that its history can be shown as
it was) or one of its `shown_with` files, from its kept fonts or the server's catalogue, and `not_found` for every
other hash, a file that changed on disk since the server read it included. So a *This server* font (D1041) reaches the
people of a document that uses it, through that document, and nobody else: no public route serves it to them, and no
access secret is sent. **This replaces, for documents, D1041's plan that the web client send the access secret** (the
owner's answer of 2026-11-30, "fonts reach a document's people through the document's own connection");
`GET /api/fonts` and its rule for the server's own people are unchanged (the admin page, and the print preview for a
family no document row names).

**Notes.** A family the document is shown with in *another version* (D1042) is drawn with the server's files of it:
those are the files it is shown with, though not pinned. The answer is not cached on the server; the windows keep each
file once per page by its hash (`web/app/lib/document-fonts.ts`).
