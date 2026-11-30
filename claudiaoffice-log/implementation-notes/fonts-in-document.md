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

## Slice j: an imported document brings its fonts, and an export gives them back (D1048–D1050)

**What.** The fonts an ODF (odt, ods, odp) or Word (docx) file carries are kept in the new document before its
`core.Import` runs, so the import step pins them as *kept* (D1043); a family the server has is not kept (it is *as
written* from the server). Exports to odt, ods, odp and docx carry the kept fonts a style asks for (D1044's rule) whose
rights allow a document people edit to carry them, under the family name the styles use; a stand-in is never written.
The unencrypted Claudia export carries the kept fonts as parts of their own, and importing it keeps them again.

**Where.**

* `claudia_fonts.embedding_rights(bytes)` (`installable`, `editable`, `preview-and-print`, `restricted`; the restricted
  bit always forbids, as `read_font_data` has it, which now uses the same rule).
* `claudia_opc_io.fonts`: `EmbeddedFont` (family, style, weight, slant as the file names them, bytes), `docx_fonts`
  (reads `word/fonts/*.odttf` through the font table's relationships and de-obfuscates them with `w:fontKey`, ECMA-376
  Part 1 §17.8.1), `with_docx_fonts` (writes them: Word's four places per family, the key made from the file's hash,
  the `odttf` content type). At most `MAX_EMBEDDED_FONTS` (64) are read from a file; the package limits of SEC-15 apply.
* `claudia_odf_io.fonts`: `odf_fonts` (parts a `style:font-face`'s `svg:font-face-uri` names in `styles.xml` or
  `content.xml` and the manifest lists; weight and slant from LibreOffice's `loext:` attributes or the face's own) and
  `with_odf_fonts` (`Fonts/<sha256>.ttf|otf`, listed in the manifest, a new font face in `styles.xml`).
* `claudia_server.document_fonts.DocumentFonts`: `keep(files)`, the one door (slice k's Add font… uses it): per file
  `None` or why not (`unreadable`, `forbids-embedding`, `preview-and-print`, `too-large`, `document-full`), the limits
  `MAX_KEPT_FONT_BYTES` and `MAX_KEPT_FONTS_BYTES` enforced here; `keep_carried(state, fonts)` for an import (D1049:
  a family none of whose files could be kept is pinned to them with `FontPin.problem`); `to_embed(model)` for office
  exports; `files_to_carry` for the Claudia export. `fonts_in_document` rows have `problem` (`null` but for those).
* `claudia_core.FontPin.problem` (written in the state only when set).
* `formats.Imported.carried` / `kept_fonts`; `Gateway._import` keeps them; `Hub.keep_fonts` and `HostedDocument`'s
  `keep_fonts` reach the store; `office_export.export_with_original` gives every ODF and docx export the fonts, whether
  the kept original is patched or the file is written anew.
* `claudia_document_file.export_file`: format `claudia-export 3` with `fonts/<sha256>` parts (D1050); version 2 is
  still read; at most `MAX_FONTS` (256).

**Tests.** `packages/claudia-server/tests/test_server_embedded_fonts.py` (seam 3, generated files: odt and docx carrying
Source Serif 4 as LibreOffice and Word embed fonts, odp and ods, the five refusals, a font the server has, the round
trips odt→odt and docx→docx with and without the kept original, a kept font in a new document and Calibri shown in
Carlito, the Claudia export with and without history, and the sealed store), `packages/claudia-document-file/tests/
test_export_file.py` (seam 2, the export's fonts and version 2), and the readers' and writers' own tests
(`claudia-opc-io/tests/test_docx_fonts.py`, `claudia-odf-io/tests/test_odf_embedded_fonts.py`, `claudia-fonts`
`test_fonts_font.py`), which the coverage floors of those packages need.

**Used before delivery.** LibreOffice 24.2 (headless, `soffice --convert-to pdf`) laid out an odt and a docx written by
`with_odf_fonts` / `with_docx_fonts` with a test font no system has: the PDFs use the embedded font (a control file
without it does not). LibreOffice's own re-save of that odt (it embeds every font it uses, with `loext:` weights) is
read by `odf_fonts` with the right families, weights and slants; a TrueType collection in it reads as `unreadable`.

**Assumptions** (listed for the owner):

* A family is judged as a whole: when some of its files were kept, the refused ones are not recorded; the `problem` is
  that of the family's first refused file.
* An import of a Claudia export keeps its fonts whether or not the server has the family (its pins say *kept*); a
  font of it that is refused is not reported (the document it came from had accepted it).
* A patched original (D441) keeps every font the file carried, also those no style asks for any more and those that
  were refused: it is the person's own file, and only what Claudia changed is changed in it. A file written anew
  carries only the kept fonts asked for.
* Word's `w:embedTrueTypeFonts` setting is not written (it tells Word to embed fonts when it saves; LibreOffice uses
  the embedded fonts without it). Whether Word shows them without it is not checked: Word is not at hand.
* Subsetted fonts (`w:subsetted`, Word's "embed only the characters used") are kept like whole ones (see the question
  in the report).
* A store that keeps no fonts (`--plain-dir`) takes none in: the families read as *missing* without a reason.
* The OS/2 bit "bitmap embedding only" (`0x0200`) and "no subsetting" (`0x0100`) are not looked at.

**Not built / could not be run.** xlsx and pptx: no fonts read or written (as the spec says). The E2E scenarios of
`fonts-imported-with-the-document.feature` need the Fonts… dialog (slice i) and the editors' fonts (slice h), which are
not in this slice: not run. No real docx with embedded fonts was at hand: **the owner will supply one**, and the reader
should then be tried on it (Word's own GUID keys and part names). Word itself could not be run.
