---
id: D1800
title: "Any editor gets an open font the document asks for from a font source, with one click and without an administrator's sign-in"
status: current
applies-to: all
date: 2026-12-01
round: "Get open fonts from font sources (E3.13 slice d, branch font-sources)"
supersedes: []
superseded-by: []
---

# D1800 · Any editor gets an open font the document asks for from a font source, with one click and without an administrator's sign-in

**Settled by the owner on 2026-12-01 (E3.13 slice d, grilling Q1, Q3, Q5, Q17).** In Fonts… (Format ▸ Style ▸ Fonts…),
a *Stand-in* or *Missing* row whose family is in the list of font sources (D1801) gets a **Get** button ("Get from
Google Fonts") before Add font…; when more than one row can be got, **Get all N** stands under the sentence at the
top. Editors and owners see them; a viewer sees no button. *Other version*, *Kept* and *As written* rows get none:
getting cannot bring back the file a document was written with.

* **Only what this document asks for.** The server gets a family only if one of the document's styles asks for it (the
  rows of `fonts_in_document`), whatever the page sends; so an editor cannot fill the server with fonts no document
  uses.
* **A match is the exact family**, compared without regard to case, including Word's style-linked names ("Open Sans
  Light" is Open Sans at weight 300). No same-width stand-in is got in place of a font: those ship with Claudia.
* **No administrator's sign-in.** The font is open, pinned and comes from a fixed address, so the rule of D1057
  (adding to the server needs an administrator) is narrowed: it stays for every font that is not in the list.

The notice on opening still only opens Fonts… (D1051). Browsing and searching the list on Server settings ▸ Fonts is
later (f2).

**Narrows D1057** for fonts from font sources; D1057 stays `current` for everything else.
