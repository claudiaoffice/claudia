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

## Slice h: the editors draw with the document's fonts (D1045, D1046)

**Server.** `DocumentFonts._shown` decides, once, what a family is shown with: its status word and the files
(`shown_with`, a new field of every `fonts_in_document` row: the pinned files when all are here, else the family's
files here, the document's own first, else the stand-in's, else none). The new method `font_file` (`sha256`), in the
three apps beside `fonts_in_document` (`add_fonts_in_document_methods`), answers `{sha256, family, style, weight,
italic, axes, outlines, data}` for a hash the document pins now or is shown with, from its kept fonts or the catalogue
(read and checked against the hash each time), and `not_found` otherwise; any role, `reads="content"`.
`ERROR_CODES["not_found"]` says it is also "no such font file for this document".

**Web.** `web/app/lib/document-fonts.ts` (pure, vitest): `FontFiles` (each file once per page, by hash, checked by
SHA-256), `DocumentFonts.update(wait?)` (the first draw waits up to `WAIT_MS` = 1 s, late faces swap in together once,
faces no longer shown leave in the same swap, an older update's late faces are dropped), `close()`, `shown()` (for
print), `descriptors()` (weight or `wght` range, slant). `web/app/lib/font-faces.ts` is the browser adapter: FontFace
in `document.fonts`, and the line at the top of a scrolled `[data-region=document]` put back after a swap.
`BaseSession` (all three apps) makes one per session (`null` outside a browser), runs `update(WAIT_MS)` inside
`reload()` (so the workspace appears only after it), `update()` on the `styles` and `font_pins` events, `close()` on
close; `state.fontsDrawn` counts the swaps. Print: `PrintAssets.withDocument(faces)` and `documentCatalogue()`
(`print/assets.ts`) put the drawn files in place of the catalogue's files of those families and take their bytes from
the page's copy; the three print sources (`print/source.ts`, so also the page numbers of composes) call it and watch
`state.fontsDrawn`.

**Desktop clients.** The Linux client (WebKitGTK 6) and the Windows and macOS client (Neutralino: WebView2, WKWebView)
show the same web app in a web view (D42–D44, D251), so they draw with the same faces; no client code changed. The
page restores the reading place itself because WebKit has no CSS scroll anchoring.

**Tests.** Seam 1: `packages/claudia-server/tests/test_server_font_file.py` (pinned, kept, stand-in, *This server*,
other version, a pin no style asks for any more, refusals, viewers, the three apps). Seam 4:
`web/tests/document-fonts.test.ts`, `web/tests/print-assets.test.ts` (the print catalogue and bytes). E2E:
`tests/e2e/specs/test_fonts_on_screen.py` binds the two `@core` scenarios of `specs/fonts/fonts-on-screen.feature`
(the page and its print preview use the same Fraunces file; the text waits for fonts that come half a second late,
draws once, and does not change after); run in Chromium.

**Assumptions.**

* A family shown in *another version* is drawn and printed with the server's files of it (not pinned, but what it is
  shown with); a family whose pin is incomplete here is treated the same way.
* The stand-in files are registered under the asked name for print too, so print and screen agree even for a
  *This server* stand-in.
* Fonts are refreshed on `styles` and `font_pins` events, one `fonts_in_document` request each; a document that edits
  styles a lot asks that often (cheap, no files are fetched again).
* While a person replays the history, the editors keep the faces of the present; a past pin's file is still served
  (`font_file` answers every pin now) but is not loaded for the replay.

**Could not be run here.** The desktop clients' windows (no WebKitGTK display, no Neutralino window in this
container); Firefox (`@firefox`: Playwright's Firefox is not installed here); the `@extended` scenarios of
`fonts-on-screen.feature` (not automated yet: they skip with their step).
