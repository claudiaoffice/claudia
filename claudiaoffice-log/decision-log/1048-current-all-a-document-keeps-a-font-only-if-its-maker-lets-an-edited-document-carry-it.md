---
id: D1048
title: "A document keeps a font only if its maker lets a document people edit carry it, and within the limits; an import keeps what the server lacks"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1048 · A document keeps a font only if its maker lets a document people edit carry it, and within the limits; an import keeps what the server lacks

**Every font a document keeps comes through one door on the server (`DocumentFonts.keep`, slice j; slice k's
Add font… uses it too), which says for each file it refuses why:**

| Code | When |
|---|---|
| `unreadable` | not a font, a damaged one, or one without a family name |
| `forbids-embedding` | the *restricted* bit of its OS/2 `fsType` (`0x0002`) |
| `preview-and-print` | `fsType` `0x0004` without `0x0008`: a document with it may be shown and printed, not edited, and every Claudia document can be edited |
| `too-large` | over 8 MB (`MAX_KEPT_FONT_BYTES`, D1044) |
| `document-full` | the document would keep more than 24 MB of fonts in all (`MAX_KEPT_FONTS_BYTES`) |

The rights are read by `claudia_fonts.embedding_rights` as OpenType says (the least restrictive bit counts), except
that the restricted bit always forbids, as the server's catalogue already has it (`read_font`).

**An import keeps the fonts its file carries** (ODF: odt, ods, odp; Word: docx) **before the import step runs**, so the
step pins them as kept (D1043). **A family the server has is not kept from the file**: the document is shown with the
server's files, *as written* (server first, the owner's rule for E3.13). An Excel or PowerPoint file's fonts are not
read yet.

**An ODF or Word export carries the kept fonts a style asks for (the rule of D1044) whose rights are installable or
editable**, under the family name the styles use. A stand-in is never written or named: only kept files are carried, and
the styles keep the names they ask for. xlsx and pptx exports carry none (not built).

**Notes.** The rules on embedding bits and the limits are the owner's (2026-11-30, the slices' grilling); what is
decided here is where they are enforced and the codes the Fonts… dialog puts into words (slice i).
