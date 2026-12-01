---
id: D1058
title: "A kept font moves to the server as This server, and a pin that is not kept shows none of the document's copies"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1058 · A kept font moves to the server as This server, and a pin that is not kept shows none of the document's copies

**Settled by the owner on 2026-11-30 (E3.13 slice k, `fonts-9-add-font.svg` C).** *Add to server…* is on the line of a
font the document keeps. After the administrator's sign-in (D1057) the document's files of it go to the server as a
collection of its own with the licence record *This server* and a licence in words that says where it came from:
"Embedded in report.docx; licence not stated" for a font the imported file carried (the row's `came_with`), "Added to
the document “report”; licence not stated" for one a person added. The dialog fills that in; the person may change it,
and the administrator can change it later in Server settings ▸ Fonts. The document then pins the server's files, not
kept: the line says *As written*, and the document no longer keeps the font.

**A pin that is not kept shows none of the document's copies.** The document's file still holds the bytes (the copy on
the server never shrinks by itself, D1044; undo needs them), but a family whose pin is not kept is shown, listed and
carried as if the document had none of its files: only what the server has counts. Undoing the move pins them kept
again. The same rule makes an undone "Also keep the fonts this server has" (D1053) read *As written* again: before it,
the line kept saying *Kept* although the pin was not (bug found in slice k).

**Where.** `DocumentFonts._here` (the files of a family that count, by its pin), `to_server` and `on_server_step`;
`fonts_in_document` rows have `came_with`; web `MoveFontDialog.vue`.
