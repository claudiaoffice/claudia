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

**Addendum to slice j (owner, 2026-11-30): subsetted Word fonts are refused.** `claudia_opc_io.EmbeddedFont` has
`subsetted` (read from `w:subsetted`, ST_OnOff); `DocumentFonts.keep_carried` does not keep such a font and pins its
family with the problem `subsetted` (D1049). Tests: `test_a_font_word_embedded_only_the_used_letters_of_says_so`
(opc-io) and `test_a_font_word_carried_only_the_used_letters_of_is_not_kept_and_says_why` (server). Exports never
write a subset: only kept fonts are embedded, and a subset is never kept.

## Slice i: Format ▸ Style ▸ Fonts… and the notice on opening (D1051–D1055)

**What.** Format ▸ Style ▸ Fonts… (Ctrl+Shift+F, every app and client, anyone who can open the document) shows one
sentence first (how many fonts are not as written, the styles where pages may break differently, and that a same-width
stand-in keeps the breaks), then a table: status in words and a sign, family, Used by (folded to two names, ▾ opens the
full list in place; each name opens All Styles… with that style's editor), what the font is shown with and why it is
not kept (`problem` in words, `subsetted` included), and for editors and owners Replace… (missing fonts), Use this
version (other version), the checkbox "Also keep the fonts this server has" with its cost, and "Fonts on <server>…"
(Server settings ▸ Fonts, the administrator's sign-in as today). The notice on opening, under the menu bar, names the
missing fonts and those in another version, with Fonts… and Dismiss; it replaces `FontReportBanner`.

**Where.** Core: `StyleBook.font_usage()` / `FontUse` (D1055; `font_families()` is now its keys),
`plan_replace_font` (D1052, a named `Batch` of `ChangeStyle`), `KeepServerFonts` and `FontPins.keep_server` /
`from_state` (D1053; `FontPinner` takes the flag), `stand_ins.css_name` and `fall_backs`. Server
(`document_fonts.py`): rows get `used_by`, `stays_on_server`, and a missing font's `stand_in` (the font of its list it
is drawn in); `fonts_in_document` answers `keep_server: {on, cost}`; new methods `replace_font`, `use_this_version`,
`keep_server_fonts` (editors and owners). `font_report` is removed with its tests: no client called it. Web:
`lib/fonts-in-document.ts` (words, sentence, buttons per person, notice rule, dismissal), `FontsDialog.vue`,
`ReplaceFontDialog.vue`, `FontNotice.vue` (in `DocumentFrame.vue`), `format.fonts` in `menus/window-handlers.ts`,
`state.fontsChanged` (counts `styles` and `font_pins` events: an open dialog asks again, so another person's change
shows without a reload), `StylesDialog`'s `editFirst`. Menu: `manifest.py` (generated web, Neutralino and GTK menus),
`claudia-menus.xlsx` row # 95.

**Tests.** Seam 1: `packages/claudia-server/tests/test_server_fonts_dialog.py` (Used by, hidden and unused styles, the
three apps, Replace… in one step and its undo, first family only, descendants follow, typed name, pin in the same step,
refusals, Use this version, the checkbox: cost, on, later steps, off, This-server fonts, undo, state, viewers). Seam 4:
`web/tests/fonts-in-document.test.ts`, `web/tests/slide-session.test.ts` (the session's calls). E2E (Chromium):
`tests/e2e/specs/test_fonts_in_this_document.py` binds the feature (all @core, and the @extended viewer, all-as-written,
typed name, quiet stand-in and dismissal scenarios); `test_fonts_kept_in_the_document.py` binds that feature (the
checkbox scenario; the Add font… ones skip until slice k); scenarios checked by server tests carry `@unit:`/`@io:`.
`@draft` is off fonts-in-this-document, fonts-on-screen, fonts-kept-in-the-document and
fonts-imported-with-the-document (the last tagged `@io:` with the slice j test).

**Assumptions** (listed for the owner):

* The dismissal is kept in the browser (one key per server, document and person, like the AI mode of D262): on
  another computer the person sees the notice again once.
* "Purposes" in the sentence are the names of the styles that set the font ("Footer (Segoe UI, missing)").
* Replace… is offered on missing fonts only, Use this version on other versions only (as the mock-up shows).
* Turning the checkbox on keeps only fonts shown *as written* from the server; another version waits for Use this
  version; a stand-in is never kept.
* The Replace… list comes from `GET /api/fonts` (fonts that may go anywhere, and This-server fonts for the server's
  own people) plus the document's kept fonts; "same widths" is said only of a stand-in's own family.
* History lines are English, like every other history summary.
* The E2E world: the report is imported from a generated .docx; the importer drops the file's own styles (CODE-138
  in the bug tracker), so the step adds the Footer style through the document's connection; Liberation Serif is made
  *another version* by an administrator adding a newer file after the import.

**Not built / could not be run.** The versions in "2.1.5 here; written with 2.1.3" (a pin does not record a file's
version; the row says "another file here than the one it was written with"): that @extended scenario stays unautomated.
The MB of the always-kept fonts in the checkbox text. Add font… and Add to server… (slice k; room left in the row).
Firefox (not installed here), the desktop clients' windows (no display), Ctrl+Shift+F / Cmd+Shift+F against Firefox,
WebKitGTK, WebView2 and WKWebView shortcuts (not checked: see the questions).

## Slice k: Add font… and Add to server… (D1056–D1059)

**What.** On a *missing* or *stand-in* line of Fonts…, editors and owners get **Add font…**: the chosen files are
checked first, one line each (family, style, outlines, size, whether the document may keep it, a refusal in words,
`other-family` included: "is Arial, not Segoe UI" with the way on, Replace…), and nothing changes. Then *Only to this
document* (kept through `DocumentFonts.keep`, pinned kept, one step "Segoe UI: kept in this document", undone the font
is missing again) or *Add to <server>* (the administrator's sign-in is asked in the dialog when this tab has none; the
server checks the token; the fonts become a *This server* collection named after the family; the document pins the
server's files, one step "Segoe UI was added to <server>" by the person). On a *kept* line, **Add to server…** moves
the document's files to the server with the licence in words "Embedded in report.docx; licence not stated" (or "Added
to the document “report”; …" for one a person added), and the document no longer keeps them. A *This server* font,
a moved one included, never leaves with a download or an export, not even inside the kept original (D1059).

**Where.**

* Core: `claudia_core.KeepFont` (`core.KeepFont`, sender server): its undo leaves the family pinned not kept.
* Server: `document_fonts.py`: `DocumentFonts.check` (holds checked files a while, by hash, at most 24 MB),
  `keep_step`, `to_server`, `on_server_step`, `_here` (a family pinned not kept counts none of the document's copies,
  D1058), `_stays_here` / `carries_what_stays_here` (D1059; `_carried_hashes` and `_may_go` exclude This-server
  files); methods `check_font_file`, `add_font`, `add_font_to_server` (all three apps, editors and owners), the kind
  `font` (base64); `fonts_in_document` rows have `came_with`. `admin_fonts.ServerFonts` (token check, the settings'
  `add_collection`, one change of the catalogue at a time from a route or a document: the lock is now a thread lock);
  `create_app` sets it on every hub (`Hub.server_fonts` → `HostedDocument` → `Context.server_fonts`).
  `office_export.original_may_go` and the not-patched branch of `_patched_or_fresh`; `download_claudia` passes
  `original=` to `SealedCopyDirectory.sealed_copy` (`SealedDocuments`, `claudia_document_file.sealed_copy`).
* Web: `lib/add-font.ts` (pure: the check's words, what goes where, the default place, which page may sign in, the
  licence note), `fonts-in-document.ts` (`rowActions`: `add-font`, `add-to-server`; `came_with`), `BaseSession`
  (`checkFontFile`, `addFont`, `addFontToServer`), `AddFontDialog.vue`, `MoveFontDialog.vue`, `AdminSignIn.vue` (the
  sign-in of `useAdminSession`, D153), `FontsDialog.vue` (the buttons). `shell-bridge.toBase64` is exported.
* Desktop clients: no code changed. They show the web app; the file is chosen with `chooseLocalFile` (D501), which in
  the Linux and the Windows/macOS clients asks the shell's own Open dialog (one file at a time, `.ttf`/`.otf`), and in
  a browser opens the file input (several at once). The sign-in uses the page's own origin, which in the clients is the
  server's.
* I18N: 38 new strings with German in `po/de.po`; the `.mo` catalogs of the Linux client and the server compiled.

**Tests.** Seam 1: `packages/claudia-server/tests/test_server_add_font.py` (the check, refusals incl. other family and
document full, viewers, only to this document with undo/redo and no re-keeping by a later step, all or nothing, a
file not checked or checked for another family, not for a font that is here; to the server with a sign-in, the
history naming the person; refused without a valid token whatever is sent (empty, "admin", made up, ended), viewer
refused first, a server without settings; the move with its licence record, undo; only a kept font moves; `came_with`)
and one assertion added to `test_server_fonts_dialog.py` (an undone keep-the-server's-fonts reads *As written*: red
before, the bug of D1058). Seams 2 and 3: `test_server_this_server_fonts_stay.py` (a moved font leaves with no download
— neither as a kept font nor inside the kept docx/odt — no Word or ODF export, no Claudia export; the not-patched
reason; undoing the move does not let it leave either) and `claudia-document-file` `test_a_copy_can_leave_the_original_out`.
Seam 4: `web/tests/add-font.test.ts`, `fonts-in-document.test.ts` (row actions), `slide-session.test.ts` (the
session's calls; an `unauthorized` answer goes to the dialog, not to a notice). E2E (Chromium):
`tests/e2e/specs/test_fonts_add_and_move.py` binds the four @core scenarios of `fonts-add-and-move.feature` and the
@extended refusal examples and "another editor sees it without reloading"; `test_fonts_kept_in_the_document.py` binds
the @core "A font the server lacks is kept in the document". The shared world of the font scenarios moved to
`tests/e2e/specs/fonts_world.py`. `@draft` is off `fonts-add-and-move.feature`; its scenarios checked by server tests
carry `@unit:`/`@io:`.

**Assumptions** (listed for the owner):

* The check refuses for both places alike, except *document full*: such a file may still go to the server. A font
  whose maker allows preview and print only is not offered to the server either (as the mock-up's words say).
* The collection a document adds to the server is named after the family (a second one gets a folder of its own); it
  is added by the administrator who signed in; Add font… ▸ server records the licence "Added to the document
  “report”; licence not stated", in the language of the person's page.
* The server's name in the history line is the one the page shows (`friendlyLabel`: the bookmark's label, else the
  address). A server nobody named is labelled after its first administrator ("root's server", server-bookmarks.ts), so
  that name can appear in the line; the step itself never names the administrator account.
* A page signs in only to its own server (the sign-in is kept per tab and origin, D153). For a document opened on
  another server (Open dialog, a bookmarked server), *Add to <server>* is shown but cannot be chosen, with the reason.
* Checked files are held by the server for the open document, by hash, the oldest dropped past 24 MB; a file no
  longer held is refused with "choose it again".
* Undoing a move pins the document's copy kept again; the server keeps its collection. While the font is on the server
  as *This server*, the document's copy does not leave with it either.
* The licence text in Add to server… can be edited before it is sent (the mock shows a field).

**Technical debt.** A document's add to the server writes the collection and reads the catalogue again inside the
request, on the server's event loop (the settings' route does it in a thread); with the shipped set that is about
50 ms, with hundreds of fonts it would hold every document's requests for longer.

**Not built / could not be run.** The @extended "A font that came with the file is moved to the server from its line"
is not automated (it needs a Word file carrying a font in the browser test; the server side is in
`test_server_this_server_fonts_stay.py`, the words in `add-font.test.ts`). The size the document's downloads shrink by
in Add to server…'s sentence (rows carry no file sizes). CFF fonts: unchanged, no test, the Examples row taken out
(owner's question). Firefox (not installed here), the desktop clients' windows and their Open dialogs (no display).

## Review of slices g–k (2026-11-30)

A code review of the branch found the items below; each was fixed test-first where behaviour changed. Commits
`f368b85`…`5d2db1a` on `fonts-in-document`.

**Behaviour.**

* **Print and PDF carry the letters of every font on screen** (owner, 2026-11-30, D1059's notes): the strict rule
  of `2dcefe2` is reverted, `PrintAssets.load` lays out with every font the server lists to the page (also a *This
  server* one), and `font_file` no longer says `stays_on_server`. The two dialog sentences say that the file never
  leaves with a download or an export and that a PDF carries only the letters it uses. Test:
  `web/tests/print-assets.test.ts` ("lays out with every font the server lists, also one that may only stay on it"),
  red under the strict rule.
* **Replace… lists the fonts of the document's server** (`serverFamilies(origin)` in `lib/fonts-in-document.ts`:
  `GET <origin>/api/fonts`, the way the Open dialog reaches another server; that server's CORS list must name the
  page's origin, as for the Open dialog). Test: `fonts-in-document.test.ts`.
* **A missing font's fall-back** asks a catalogue only when there is one. Test:
  `test_a_server_that_stops_saying_what_it_has_while_it_answers_lists_the_fonts_as_missing`.
* **Add font… says why a preview-and-print font cannot be added** (the mock-up's words), with German.
* **Add font… notes the styles not chosen** (owner, 2026-11-30): "Bold and Italic not chosen" under the checked files
  when the files that can be added do not cover Regular, Bold, Italic and Bold Italic (semi-bold and heavier is bold; a
  variable file counts for its whole `wght` range, `check_font_file` answers `axes`). A note, nothing is refused.
  Tests: `add-font.test.ts` (`stylesNotChosen`), `test_the_check_says_the_weights_a_variable_font_covers`.
* **Fonts… as the mock-up has it:** the line under the title (`subtitle`: document · imported from <file> · laid out
  with the fonts of <server>; `fonts_in_document` answers `imported_from`), "this server does not have it" under a kept
  font the server lacks (rows have `on_server`; `keptNote`), and the size of the always-kept fonts in the checkbox's
  note (`keep_server.kept`; `alwaysKept`). Tests: `test_server_fonts_dialog.py`, `test_server_embedded_fonts.py`,
  `fonts-in-document.test.ts`.
* **The limits come from the server** (`fonts_in_document`'s `limits: {font, document}`); `problemWords`, `shownWith`,
  `checkVerdict` and `localCheck` take them. **Where a checked file may go** comes from the server too
  (`check_font_file`'s `may_go_to`; `addable` and `keptSize` read it).

**Code.**

* `claudia_server.document_fonts` is a package: `words` (`FontStatus`, `Problem`, `MAY_BE_KEPT`, `MAY_GO_TO_SERVER`,
  `may_go_to`), `here` (`Here`: the catalogue and the kept bytes read once per request, the kept files sorted by family
  once), `rows`, `keeping` (`look`, `keep`, `keep_carried`, `carried_hashes`, `embedded`), `adding` (`Held`: a checked
  file read and hashed once, the held bytes counted as they come and go; `check`, `chosen`, `ToServer`), `fonts`
  (`DocumentFonts`) and `methods`. The import paths `claudia_server.document_fonts.DocumentFonts` and
  `add_fonts_in_document_methods` stay.
* No flag arguments: `claudia_core.FontPinner` is a protocol (`pins_for`, `kept_pins_for`); `DocumentFonts` has
  `keep_server_on_step`, `to_carry` / `to_carry_with_history` with `files_of`, `checked_to_server` / `kept_to_server`;
  `keep_server(model)` answers `{on, cost, kept}` (it replaces `keep_server_cost`).
* `DocumentModel.font_pins`: the base holds the field (empty until a step pins one); each app still writes and reads
  the pins in its own state, as `serialize` and `restore` are each model's whole state (abstract in the base). The 11
  `getattr(model, "font_pins", …)` fall-backs are gone.
* `claudia_opc_io.style_name` names an embedded file's style from its weight and slant, for Word and ODF.
* Web: one `Record<FontStatus, …>` table in `lib/fonts-in-document.ts` (sign, words, what it is shown with, buttons);
  `NOTHING_CHECKED` is the answer when the server says nothing.
* The `# type: ignore`s of `font_pins.py` say why (or are gone); `_font_bytes` says why it takes `limits`.

**Agreed by the owner (2026-11-30):** a patched original keeps the fonts its import refused (slice j's assumption).

**Assumptions** (listed for the owner):

* The line under the title is the first line of the dialog's content (the shared `Modal` has no place for a second
  title line); the E2E step "the first thing in the dialog is one sentence" reads the sentence after it.
* "Fonts this server lacks are always kept: … (0.6 MB, sealed with the document)": the size is that of the kept files
  the styles ask for (what a download carries), the names those of the *kept* rows.
* Replace… on a document of another server lists that server's fonts that may go anywhere (a cross-origin request
  carries no sign-in, so its *This server* fonts are not listed); a typed name still works.
* "Not chosen" compares with the four usual styles, not with what the family has (unknown for a font not here), so a
  family without an italic is noted too; the note says only "not chosen", never "missing".
* A model without styles (the test apps) has empty pins now instead of none; nothing pins them.

**Could not be run here.** Firefox (not installed), the desktop clients' windows (no display); Replace… against a
real second server with CORS (the pure part is tested).

## The owner's answers of 2026-11-30 (after the review)

**Menu scenario.** `fonts-in-this-document.feature` says only "the Style menu offers Fonts… with Ctrl+Shift+F" for
each role; the step of `test_fonts_in_this_document.py` checks just that (the viewer question of slice i is gone with
the other entries).

**D1306 superseded in part** by D1051, D1056 and D1057 (its one-click offer to get a missing font); it stays `current`,
with a note in both directions. The decision log's README now says how a partial supersession is written (the practice
of D90 and D306: `superseded-by` names whole replacements only, which `tests/test_decision_log.py` checks).

**CFF fonts are accepted** (D1056's notes). Today's behaviour already accepted them everywhere (the check, the one
door, the server's catalogue) and print already laid such a family out in a stand-in (`FontResolver` passes CFF files
over, `FontSet.add` refuses them). New: `fonts_in_document` rows say `screen_only` (the files the family is shown with
are all CFF; a TrueType file beside them prints the family), Fonts… shows "shown on screen; printed in a stand-in until
Claudia can print this kind of font" under such a line (`printNote`), and Add font…'s check says the same under an
accepted CFF file (`checkVerdict`'s `why`). `claudia_fonts.testing.make_font(..., cff=True)` writes CFF outlines.
Tests: `test_server_add_font.py` (seam 1: accepted, kept, `screen_only`; a family with a TrueType file; a missing
font), `add-font.test.ts`, `fonts-in-document.test.ts`, `print-assets.test.ts` (a CFF-only family is printed in a
stand-in: characterises today's behaviour, green from the start), E2E "A font with CFF outlines (.otf) may be kept…"
(`fonts-add-and-move.feature`, @extended). `EDGE-CASES.md` row 4 records the decision. Server settings ▸ Fonts keeps
its own, older note for CFF ("Shown on screen; print and PDF cannot use its outlines yet and use a stand-in.").

**The server's name in history lines (D1060).** Before: the page sent the name it gives the server (`friendlyLabel`),
which for a server nobody named is "<first administrator>'s server" (`defaultLabel`, D168), so an account's name could
reach a document's history. Now the server keeps a name of its own (`ServerSettings.name`, `PUT
/api/admin/settings/name`, at most 80 characters, one line, blank takes it away), `ServerFonts.name()` gives it or
"this server", and `add_font_to_server` takes no `server` parameter any more (a page that sends one is refused,
`bad_request`). The ask: while the server has no name, `AdminShell.vue` shows a notice above every settings page
(`lib/server-name.ts`'s `nameNotice`) with "Name this server…", which opens Access & documents, where the new "Name of
this server" field is (`AdminAccessDocuments.vue`, which tells `AdminApp.vue` when it changed). Other uses of the
derived label stay as D168 has them (display only, never written into a document): the TopBar indicator, the Open
dialog's sidebar, the settings sidebar, and in Fonts… the line under the title, "Fonts on <server>…", Replace…, and
"Add to <server>" / the sign-in sentences of Add font… and Add to server…. Tests: `test_server_add_font.py` (seam 1:
named, unnamed → "this server", a name sent by the page refused), `test_server_admin_api.py` (the route: set, trimmed,
refused, needs a sign-in, kept on disk, cleared), `server-name.test.ts` (the notice's words, the call), E2E "A server
nobody named is "this server" in the history, and Server settings asks to name it" (@extended); the @core history
scenario now names the server "Studio server" in its Background through the settings route and checks the literal line.

**Bugs logged:** CODE-138 (docx import drops the file's own paragraph styles, so their fonts never reach Fonts…; the
reference "CODE-111" in slice i's assumptions was a proposed id and now says CODE-138) and CODE-139 (slice k's
technical debt above: the catalogue reload of Add to server… on the request path).

**Assumptions** (listed for the owner):

* The ask stays on every settings page until the server is named; there is no "Not now" (one quiet line).
* The name field is on Access & documents, applied at once with Save (like adding an administrator), not through the
  page's Cancel/Apply footer, which governs the document cap.
* The pages' label of the server does not use its new name yet (D168 unchanged, as asked).
* German history lines are not made: the line stays English ("this server"), as every history summary is.

**Could not be run here.** Firefox (not installed), the desktop clients' windows (no display).

## The owner's answers of 2026-12-01

1. **The notice on opening** (`fonts-in-this-document.feature`, "Opening a document that may break shows one
   notice…") expects only "a notice says Segoe UI is missing"; "other version" has its own scenario. The step of
   `tests/e2e/specs/test_fonts_in_this_document.py` checks just that; the newer Liberation Serif stays in the
   Background's import step, as the "other version" scenarios need it.
2. **The pages' label of a server prefers its own name** (D168's and D1060's notes). `/api/admin/status` says `name`
   (public, like `administrator`); `defaultLabel(origin, {administrator, name})` in `lib/server-bookmarks.ts` gives the
   name, else "<first administrator>'s server", else "Shared on this computer" / the host. D168 gives a person's own
   rename of a bookmark (`custom`) precedence over anything the server says, so the order is: the person's label, the
   server's name, the derived label. Every place that shows the label reads the bookmark (`friendlyLabel`): the TopBar
   indicator, the Open dialog's sidebar, the settings sidebar, and in Fonts… the line under the title, "Fonts on
   <server>…", Replace…, "Add to <server>" and the sign-in sentences. An un-renamed bookmark takes the name on the next
   visit to the Open dialog or the settings pages; `AdminApp.vue` relabels at once when an administrator names the
   server on Access & documents. Tests: `server-bookmarks.test.ts` (name first; administrator; a person's rename
   wins), `test_server_admin_api.py` (status says the name, and `null` once cleared). No E2E: no scenario asserts the
   label, and a new one would need the owner's review.
3. **Server settings ▸ Fonts** says "shown on screen; printed in a stand-in until Claudia can print this kind of font"
   under an accepted CFF file, the one string of Fonts… and Add font… (`screenOnlyWords(t)`); its older note and its
   German are gone from the catalogues. Test: `admin-fonts.test.ts`.
4. Unchanged, as the owner confirmed: "Add to <server>" is greyed out with its reason for a document opened from
   another server; the naming notice has no "Not now"; history lines stay English (CODE-31).

**Assumptions** (listed for the owner):

* The desktop shells' own entries keep D1623's words: her own server is "Private on this computer", and the computer's
  shared service "Shared on this computer" (unless a person renamed it), even once that server has a name of its own.
* The note in Server settings starts in lower case, as the shared string does in Fonts… and Add font….

**The bug ids of 2026-11-30 are CODE-138 and CODE-139** (merge of `backlog`, 2026-12-01): the rotation work had logged
its own CODE-129 to CODE-134 meanwhile, so this branch's CODE-129 (docx import drops the file's own paragraph styles)
is CODE-138 and its CODE-130 (the catalogue reload of Add to server…) is CODE-139; commit `8160acf`'s message still
says the old ids.

**Could not be run here.** Firefox (not installed), the desktop clients' windows (no display; the Linux client's tests
ran without GTK), and an E2E of the server's name as the pages' label (no scenario has it).

## The owner's requests of 2026-12-01 (second round)

1. **Fonts…' row buttons never wrap** (`FontsDialog.vue`): the buttons of the actions cell and the style links keep
   their label on one line (`white-space: nowrap`); the cell no longer has a fixed `min-width` and takes the width its
   buttons need. Seen in the E2E shot of "Every font the styles ask for has one line…": Replace… and Add font… side by
   side, each on one line.
2. **Add font…'s check says "✓ may be kept"**, without "(embedding: …)" (`add-font.ts`); a refusal keeps its reason in
   words. The old string is gone from the catalogues; German "✓ darf mitgeführt werden". Tests: `add-font.test.ts`,
   the E2E step of `test_fonts_add_and_move.py`, the CFF scenario of `fonts-add-and-move.feature`.
3. **The CFF words are capitalised where they start a line** (D1056's notes): `atStart` in `fonts-in-document.ts`
   capitalises the first letter of the one translated string when it is shown, in Add font…'s note under the check and
   in Server settings ▸ Fonts' note (German too: `admin-fonts.test.ts`). In Fonts… the words stay lower case, like the
   other lines of the column "Laid out with" (a question to the owner).
4. Recorded without code: D1060's notes (the desktop's shared service keeps "Shared on this computer", D1623, even
   when it has a name; `named` in `server-bookmarks.ts` already does so), D1056's notes (item 3).

**Assumptions.** The capitalisation is of the first *letter* (`\p{L}`), so the pseudolocale's "[shôwn" becomes
"[Shôwn". `FontFileCheck.embedding` is still part of the server's answer; the page no longer reads it.

**Could not be run here.** Firefox; the desktop clients' windows (no display). Server settings ▸ Fonts was not seen
with a CFF file: the `admin-fonts` script's sample has none, and the script itself fails before its last shots (a
second `[role=status]`, the naming notice of D1060, makes its locator ambiguous; reported as a bug).

## Merge of `main` (PERF-02, 2026-12-01)

- **Ids.** `main` logged CODE-140 and CODE-141 (PERF-02's review) and UX-104 (the caret after an object), so this
  branch's CODE-140 (`npm audit`) is now **CODE-142**. The `admin-fonts` locator bug reported above was proposed as
  UX-104, which `main` had taken meanwhile; it was fixed at once and not logged (the next free id would be UX-106).
- **`hub.py`.** Both kept: `main`'s journal queue (the gate's held frames, `write_with` and `on_failure` when a document
  is hosted) and the font wiring of `HostedDocument` (`kept_fonts`, `keep_fonts`, `server_fonts`). The two do not
  touch: kept fonts are written into the document file under its write lock, not into the journal, and the pinning
  step that names them goes through the journal queue like any other step, so its answer waits for the sync (D2010).
- **`admin-fonts` script.** The status it reads is the fonts page's own (`.fonts-page [role=status]`), no longer the
  first status on the screen, which is the shell's naming notice (D1060). The product's roles are unchanged. Passed;
  shots 1–5 seen, the last one the remove confirmation.

## The owner's requests of 2026-12-01 (third round)

- **The CFF sentence stays lower case in Fonts…' column "Laid out with"** (owner, 2026-12-01: the answer to the
  question of the second round's item 3). Add font… and Server settings ▸ Fonts keep it capitalised where it starts a
  line of its own (`atStart`).
1. **UX-107: Add font… shows the CFF note as a note, not as a refusal** (proposed as UX-106, which `backlog` took
   meanwhile for the restack history entry; fixed in this work, so not in the tracker). `checkVerdict` in
   `lib/add-font.ts` now answers `{ok, words, why, note}`: `why` is a refusal's reason and the way on (red), `note`
   what else to know of an accepted file (drawn like the dialog's other notes, `--muted`, 12 px). `AddFontDialog.vue`
   works out each line's verdict once (`checked`). Tests: `add-font.test.ts`; the E2E step of the CFF scenario reads
   the note by `data-testid=add-font-note` and checks that its colour is the description line's and that the line has
   no refusal. Seen: the dialog with SegoeUI-Black.otf (the note grey under the description) and with
   SegoeUI-Light.ttf (the refusal red), shots taken for the occasion.
2. **The mock-up `notes/mockups/fonts-9-add-font.svg` says "✓ may be kept"**, as the product does; its `.png`
   rendered again with `rsvg-convert -w 2100 -h 1652` (the size it had). Its annotation 4 still names "CFF outlines"
   among the refusals (D1056's notes accept them since 2026-11-30): left as it is, a question to the owner.
3. **CODE-143: `check_font_file` no longer sends `embedding`** (no client read it since item 2 of the second round).
   Gone from the answer (`document_fonts/adding.py`), its docstrings (`methods.py`), the server's `Look` (`rights`,
   used only for it; the refusal still comes from `embedding_rights`) and the page's `FontFileCheck`. The generated
   protocol fixtures and the API snapshots carry no answer shapes: regenerated, no change. Test:
   `test_server_add_font.py` (the answer has no `embedding`).
4. **A must-not-break exemption may use a plain hyphen**: `**Must not break:** none - <reason>` counts like the em and
   en dash forms (`tests/test_must_not_break.py`, with a test case; the wording in `coding-standards.md` §2, the test's
   docstring and `claudiaoffice-log/README.md`).

**Ids.** `backlog` logged SEC-32 for the same `npm audit` advisories (cross-spawn, glob) that this branch logged as
CODE-142: one of the two is a duplicate (a question to the owner).

**Could not be run here.** Firefox; the desktop clients' windows (no display).

## Owner's answers of 2026-12-01 (fourth round)

* **CODE-142 closed as a duplicate of SEC-32** (wontfix; moved to `bugtracker-fixed.md`, section "E3.13 fonts in the
  document"). SEC-32 stays open for the `npm audit` advisories.
* **Mock-up `fonts-9-add-font`** brought in line with the product: the CFF file (`SegoeUI-Black.otf`) may be kept, with
  the grey note; panel B is "Refusals, said in words", its footer adds the one file that passes; the Light file's
  refusal says "may only be shown and printed" (as its reason says); the This-server sentences say that the file
  never leaves with a download or an export and that a PDF carries only the letters it uses; note 1 says a style no
  chosen file has is named in a note; note 4 says a CFF file is accepted with a note. PNG regenerated
  (`rsvg-convert -w 2100 -h 1652`) and looked at.
