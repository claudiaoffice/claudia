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

**Print and PDF (owner, 2026-11-30).** A PDF embeds the letters it uses of every font the windows draw with, a
*This server* font too, as Word, LibreOffice and Acrobat embed a subset of a font whose maker does not forbid
embedding (the server takes no font that forbids it). What never leaves is the font *file*: no download, no Claudia
export and no ODF or Word export carries it. Nobody can type with a PDF's letters, so a PDF carrying them is no copy
of the font. The strict rule of the review (`2dcefe2`, the family laid out in a stand-in) is reverted.

