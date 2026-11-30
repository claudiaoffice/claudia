---
id: D1059
title: "A font that may only stay on this server never leaves with a document, not even inside the file it came with"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1059 · A font that may only stay on this server never leaves with a document, not even inside the file it came with

**Settled by the owner on 2026-11-30 (E3.13 slice k).** A font of a *This server* collection (D1041), one moved there
from a document (D1058) included, is never carried by a download or by an export of any kind, also when the
document's file holds a copy of it. The people of a document get it only through the document's own connection
(`font_file`, D1045); the public font routes keep refusing it to everybody else.

* **Downloads and the Claudia export** carry no file whose hash the server has as *This server*
  (`DocumentFonts.to_carry`, `files_to_carry`).
* **ODF and Word exports** embed none (`DocumentFonts.to_embed`).
* **The kept original of an imported document** (D439) that carries such a font is not patched: the export is
  written anew and says *not patched* with the reason, and a download leaves the original out
  (`claudia_document_file.sealed_copy(..., original=False)`). The copy on the server keeps it.

What is on this server decides: a font whose collection is removed or opened to *Anyone* later is carried again by the
rules of D1044 and D1048.
