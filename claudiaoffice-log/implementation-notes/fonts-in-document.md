# Fonts in the document (E3.13 slices g–k, D1042–D1044)

Branch `fonts-in-document`, from 2026-11-30. The design and the reasons are in
`notes/e3-13-fonts-in-the-document-architecture.md`; the scenarios in `specs/fonts/` (still `@draft` until the
dialog is built, slice i). This note says what was built, slice by slice, where it is, and what could not be run.

## Slice g: pins and kept fonts (kernel, file, server)

**Pins (D1042, D1043).** `claudia_core.font_pins`: `PinnedFile`, `FontPin`, `FontPins` (in each app's model as
`font_pins`, written in the state only when there are any), the commands `PinFonts` and `WithFontPins` (both
`sender = "server"`), and `pins_wanted`. `Document.font_pinner` is the hook; `Document._with_pins` runs after the step
inside `_commit`, only for `origin == "do"`, and either wraps the step (`WithFontPins`, which reads as the step) or,
for an `Import`, puts the pins into the state the import loads. A pinner that raises rolls the step back.

**Kept fonts in the file (D1044).** `claudia_document_file`: `keep_fonts`, `read_fonts`, `drop_fonts`; entries
`content/fonts/<sha256>`, sealed with the content key, the AAD binding the document and the hash.
`sealed_copy(..., fonts=...)` leaves out the fonts it is not given. The file format does not judge fonts: the limits
(`claudia_core.MAX_KEPT_FONT_BYTES`, `MAX_KEPT_FONTS_BYTES`) are for the server's keeping step (slices j and k).

**Server.** `claudia_server.document_fonts.DocumentFonts`: one per open document, made by `HostedDocument` from the
catalogue and the store's kept fonts (`SealedDocuments.keep_fonts` / `kept_fonts`, cached per open document;
`MemoryProvider` the same in memory; `FileProvider` keeps none). It is the document's pinner, gives the rows of
`fonts_in_document` (status words of D1042) and the fonts a download carries (`to_carry`: what the styles ask for now
and, with the history, at every checkpoint). `Context.document_fonts` reaches it from a method. `claudia_fonts` got
`read_font_data` (a font from bytes) for the kept fonts.

**Tests** (the seams agreed on 2026-11-30): `packages/claudia-server/tests/test_server_fonts_in_document.py` (seam 1,
the methods as a window calls them, the three apps; the "must not break" test of E3.13 is the first one),
`packages/claudia-document-file/tests/test_kept_fonts.py` and
`packages/claudia-server/tests/test_server_kept_fonts_download.py` (seam 2).

**Assumptions** (listed for the owner):

* Every checkpoint counts as *named* for what a download with history carries (all checkpoints have a label).
* A family that is never pinned and that the server has counts as *as written*.
* A family whose pin keeps files the document no longer holds is judged by what is here (*missing*, *stand-in*, or
  *other version* when the server has other files of it).
* Pins of families no style asks for any more stay in the state (the history needs them); only the bytes leave with a
  download.

**Not yet:** the unencrypted export (D1270) carries no kept fonts (slice j); nothing in the clients reads
`fonts_in_document` yet (slices h and i).
