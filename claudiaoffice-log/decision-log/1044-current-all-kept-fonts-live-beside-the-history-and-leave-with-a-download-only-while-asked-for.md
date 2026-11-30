---
id: D1044
title: "Kept fonts live beside the history, and leave with a download only while a style asks for them"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1044 · Kept fonts live beside the history, and leave with a download only while a style asks for them

**A font a document keeps itself is a part of its file of its own: `content/fonts/<sha256>`, sealed with the content
key and bound to the document and to its hash, so everyone who may read the content (a viewer too) may read the
fonts. The history carries only the hash (in the pin, D1042).** A font in the history (as an asset is, with
`DefineAsset`) could never be taken out of the file again; the owner asked for a document whose file shrinks when a
font is no longer used (Q10, 2026-11-30).

**A download carries a kept font only while some style asks for it:** the styles of the current state and, when the
copy carries the history (owners and editors), those of every checkpoint, so going back to a checkpoint shows it as it
was. A font nobody asks for is left out (`sealed_copy(..., fonts=...)`). Going back past such a moment in the copy shows
a stand-in. **The document on the server never shrinks by itself**: it keeps every font it was given
(`claudia_document_file.drop_fonts` exists for a later, explicit step).

**Limits** are the server's (owner, 2026-11-30): 8 MB a file, 24 MB a document (`claudia_core.MAX_KEPT_FONT_BYTES`,
`MAX_KEPT_FONTS_BYTES`); the file format itself does not judge fonts. Sealed documents (`--dir`) and documents in
memory keep fonts; plain-file documents (`--plain-dir`, a development store) keep none.

**Notes.** The unencrypted export (D1270) does not carry kept fonts yet; slice j of E3.13 adds them together with the
fonts embedded in ODF and docx exports.
