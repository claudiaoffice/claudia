# Claudia — bug tracker: fixed items and the record

The tracker is two files: `bugtracker-open.md`, the *Open* table, how to add a bug and the sections of the open
items, and this one, the *Fixed* table and the record of every round with the sections of what it fixed (the owner
split them on 2026-11-25; until then both were `bugtracker.md`).

Moved here from the project context on 2026-11-05 (was `qa-bug-tracker.md`). This file is the tracker; the review that
produced the current round is `qa-recommendations.md`. Stories are in `Projects/claudia-office/_tasks/` (E-numbers), decisions in
`decision-log/` (D-numbers).

**Review rounds:** first 2026-11-02 at `f8df891`; second 2026-11-05 at `54d1245` ("E5 desktop clients: linux first
draft"). Statuses below were re-checked against `54d1245` on 2026-11-05 — every item marked *verified open* or *verified
fixed* was re-tested or re-read in that tree, not carried over on trust. Fourth round 2026-11-12 at `7e619a2` (all
feature branches merged): new items UX-20 to UX-23, SEC-12 to SEC-17, PERF-08, PROC-09 to PROC-16, CODE-13 to CODE-15 (and in the follow-up on `e56e8f9`: UX-24 to UX-27, PROC-17, CODE-16);
the statuses of SEC-11, PERF-01, PERF-02, PERF-05 and UX-01 to UX-05 were re-checked in that tree
(`qa-recommendations.md`). Fifth round 2026-11-13 at `cfa2d91` (all feature branches merged: printing, lists, search, random numbers and
scenarios, i18n, BITV): new items SEC-18, PERF-09 to PERF-11, UX-33 to UX-37, PROC-18 to PROC-22, CODE-17 to CODE-21,
DOC-02; the `bitv` items re-checked as merged. Sixth round 2026-11-17 at `f150f0d` (stabilisation of `main`, no features): new items
PROC-24 to PROC-27, CODE-58 to CODE-61, SEC-19, UX-44; SEC-15 fixed (see "Round of 2026-11-17" below). Seventh round 2026-11-19 (object interaction): UX-45 to UX-47, CODE-66 and CODE-67; second list of the same day, every open point of the branch: UX-48 to UX-53, CODE-68 to CODE-71, PROC-28 to PROC-33. Eighth round 2026-11-20 at `f34365f` (tracker update): ten items closed, UX-56 to UX-60 and PROC-40 added (see "Round of 2026-11-20"). Ninth round 2026-11-21 (the red CI after SEC-12): UX-56 to UX-58, UX-62, PROC-38, PROC-41 to PROC-43 fixed (see "Round of 2026-11-21" at the end).

## Index

### Fixed (357)

By ID. Items closed without a fix (superseded, wontfix) are here too.

| ID | Pri | Category | Title | Status | Opened | Fixed |
|---|---|---|---|---|---|---|
| SEC-01 | P1 | Security | DNS rebinding defeats the Origin check | fixed (verified at `54d1245`) |  |  |
| SEC-02 | P2 | Security | Anyone who reaches the server can create unlimited documents | fixed (verified at `54d1245`) |  |  |
| SEC-03 | P2 | Security / Perf | Password hashing runs on the event loop | fixed (verified at `54d1245`) |  |  |
| SEC-04 | P2 | Security | Answer time reveals whether a document exists | fixed (verified at `54d1245`) |  |  |
| SEC-05 | P2 | Security | Redaction leaves the content in the journal and in packed blocks | **fixed** 2026-11-16 (D725) |  | 2026-11-16 |
| SEC-06 | P2 | Security | The server's self-signed certificate is a CA with no name constraints | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`), D2001 |  |  |
| SEC-07 | P2 | Security | Plain-text passwords allowed on non-loopback addresses | fixed (verified at `54d1245`) |  |  |
| SEC-08 | P3 | Security | `npm audit` / `pip-audit` are not run by the gate or CI | **fixed** 2026-11-17 (npm audit 2026-11-11; `pip-audit` in CI since 2026-11-17, job `pip-audit`; clean when run by hand) |  | 2026-11-17 |
| SEC-10 | P2 | Security / Arch | The AI's method allow-list is enforced in the model parser, not at dispatch | fixed 2026-11-06 |  | 2026-11-06 |
| SEC-11 | P3 | Security | No per-address back-off on failed logins (now also the admin sign-in) | **fixed** 2026-11-19 (D1266, D1275, D1276; admin sign-in too; on `main` with `e2-document-sec` since 2026-11-20) |  | 2026-11-19 |
| SEC-12 | **P1** | Security | Anyone who reaches an exposed server with no administrator can become its administrator | **fixed** 2026-11-20 on `sec-12-setup-code` (D1370–D1376: every server asks for its setup code; the desktop apps hand it over; `--reset-administrators`, `--admin`) |  | 2026-11-20 |
| SEC-13 | P2 | Security | The web app is served without CSP, frame-ancestors, nosniff or referrer headers | **fixed** 2026-11-12 |  | 2026-11-12 |
| SEC-14 | P3 | Security / Privacy | `/api/swagger` loads its script from a CDN; the API description is public | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) |  |  |
| SEC-15 | P2 | Security | Office import reads every zip part whole and parses some XML with default parsers | **fixed** 2026-11-17 (`claudia_opc_io.check_package`, `parse_xml`) |  | 2026-11-17 |
| SEC-17 | P2 | Security | A viewer's connection receives the whole history and chat (E2.4), which the file itself withholds | open since 2026-11-05; **fixed** 2026-11-19 (D1261; on `main` with `e2-document-sec` since 2026-11-20); one part left, see SEC-22 | 2026-11-05 | 2026-11-19 |
| SEC-18 | **P1** | Security / Perf | A search pattern the static guard lets through freezes the whole server | **fixed** 2026-11-13 (D288) |  | 2026-11-13 |
| SEC-19 | P1 | Security / Perf | Imports run on the worker pool with no memory cap; `check_package` bounds the input, not the parsed model | **fixed** 2026-12-04 (bug eater batch 7, `batch-7`, D2017; on `main` 2026-12-04) |  | 2026-12-04 |
| SEC-20 | P2 | Security | Behind `--behind-proxy` every client had the proxy's address, so the per-address caps (waiting sockets, lookups, uploads) were one cap for everybody | **fixed** 2026-11-19 (D1275, branch `e2-document-sec`) |  | 2026-11-19 |
| SEC-21 | P2 | Security / performance | Methods that confirm a password (`set_details`, `delete_document`, `leave`, `change_password`, `propose_owner`, `download_claudia`) hash on the event loop, in `Connection.handle`, not in a thread: at 0.75 s (D1267) each stops every connection of the server for that long | **fixed** 2026-11-19 on branch `e2-document-sec` (D1277) |  | 2026-11-19 |
| SEC-22 | P2 | Security | Who wrote which stretch (`runs`, E9.10) is part of the content state, so a viewer still receives it: in the `blocks` method, in `text` events, in the snapshot and in her own sealed file, although D1261 says no data should be behind "show who wrote what" for a viewer | wontfix 2026-11-25: the owner decided that who wrote what is content (note in D1261; batch 5 added a guard) |  | 2026-11-25 |
| SEC-23 | P3 | Security | Two objects that hold a document's keys printed them in their text (`repr`): `_Held` in `claudia_server/sealed.py` and `Renewed` in `claudia_document_file/renewal.py`; nothing logged them yet, but one `logger.debug(held)` or a traceback with locals would have | **fixed** 2026-11-22 on branch `e2-7-close` | 2026-11-22 | 2026-11-22 |
| SEC-24 | P2 | Security / privacy | An owner's export writes every chat message into the file, also the private ones between other people that she cannot read in the document | **fixed** 2026-11-25 (bug eater batch 5, `batch-5`, D2008) | 2026-11-25 | 2026-11-25 |
| SEC-25 | P2 | Security | Through `apply` an editor can send any command the server knows: wipe the document with `Import` (no undo), forge checkpoints, redaction and restore records, also inside a `Batch` | **fixed** 2026-12-02 (bug eater batch 6, `batch-6`, D2016: the protocol's `apply` is gone) | 2026-11-25 | 2026-12-02 |
| SEC-26 | P2 | Security | A viewer's office export (odt, docx) says who made and last changed the document and when, and dates the open suggestions, all from the history her role may not read | **fixed** 2026-11-25 (bug eater batch 5, `batch-5`, D2008) | 2026-11-25 | 2026-11-25 |
| SEC-27 | P2 | Security / privacy | A picture's local path (`source_path`) is stored in the document's content, so every key holder reads it (snapshot, sealed file, export), although only the importer was meant to see it | **fixed** 2026-11-25 (bug eater batch 5, `batch-5`, D2009: the path is kept unless the person says not to, and everyone is told) | 2026-11-25 | 2026-11-25 |
| SEC-29 | P2 | Security / Windows | Every account of a Windows PC with the service could read its setup code and name herself its first administrator | **fixed** 2026-11-26 (`mac-installer`, E8.5 parts 1 and 2, merged into `main` with the owner's agreement) | 2026-11-25 | 2026-11-26 |
| SEC-30 | P2 | Security | A person's raw `core.DefineAsset` / `UpdateAsset` skips what `add_image` does to a picture: an SVG is not sanitised when an asset is read from its data | **fixed** 2026-12-04 (bug eater batch 7, `batch-7`; on `main` 2026-12-04) | 2026-11-26 | 2026-12-04 |
| PERF-01 | P2 | Performance | `cells` window cost grows with the whole sheet | **fixed** (re-measured 2026-11-12) |  |  |
| PERF-02 | P2 | Performance | Journal `fsync` on the event loop for every edit | fixed 2026-12-02 (closed in Taiga) |  | 2026-12-02 |
| PERF-03 | P3 | Performance | `users.json` rewritten and fsynced in full on every user added | superseded by the container |  |  |
| PERF-04 | P3 | Performance | `GET /api/docs` scans the disk on every request | fixed (listing cache) |  |  |
| PERF-05 | P2 | Performance | `sheets` recomputes the extent by scanning every cell | **fixed** (re-measured 2026-11-12) |  |  |
| PERF-09 | P2 | Performance | Making a webfont (WOFF2) blocked every request of every document for seconds | **fixed** 2026-11-13 |  | 2026-11-13 |
| PERF-10 | P2 | Performance | What-if outcomes are recalculated on the event loop: 9 s per edit in a 1,000-cell model | fixed 2026-12-07 (closed in Taiga) |  | 2026-12-06 |
| PERF-11 | P3 | Performance | Search preview and replace have no time budget at all | **fixed** 2026-11-13 |  | 2026-11-13 |
| PERF-12 | P3 | Performance / creates | Every command in a presentation looked at every object bound to a placeholder: 62.7 ms a command with 6,000 bound objects | **fixed** 2026-11-23 on `e10-4-templates-and-layouts` (4.3 ms) | 2026-11-23 | 2026-11-23 |
| PERF-13 | P3 | Performance / computes | Calculating a chain of formulas is quadratic: `Waiting.done` deletes from the front of a sorted list once per formula | **fixed** 2026-11-25 (on `main` ahead of batch 3, `a5f5aa14`) | 2026-11-25 | 2026-11-25 |
| PERF-14 | P3 | Performance / tests | The performance guards measured wall time: a busy machine reads as super-linear cost | **fixed** 2026-11-25 (`test-quality`, D1661) | 2026-11-25 | 2026-11-25 |
| PERF-15 | P2 | Performance | Exporting a kept workbook (xlsx, ods) recalculates the whole live model on the event loop | **fixed** 2026-12-02 (`e3-17-office-formats`, E3.17, D1820–D1824) | 2026-11-25 | 2026-12-02 |
| PERF-16 | P2 | Performance | Exports to foreign office formats (docx, odt, pptx, odp, and the rest of xlsx and ods) are built on the event loop; only the import runs on the worker pool | **fixed** 2026-12-02 (`e3-17-office-formats`, E3.17, D1820–D1824) | 2026-11-30 | 2026-12-02 |
| PERF-17 | P3 | Performance | An export still reads the kept original from the sealed store on the event loop before its file is made in the pool | **fixed** 2026-12-04 (bug eater batch 8, `batch-8`, D2022; widened: `read_original` unpacked every entry; on `main` 2026-12-04) | 2026-12-02 | 2026-12-04 |
| PERF-18 | P3 | Performance | An import is not one pass: each format's `read` parses the file twice (the model, then what it does not show) | **fixed** 2026-12-04 (bug eater batch 8, `batch-8`, D2021; all six formats; on `main` 2026-12-04) | 2026-12-02 | 2026-12-04 |
| PERF-21 | P2 | Performance / import | Importing a docx takes time that grows much faster than its length: 1 MiB of short paragraphs takes 62 s, 3 MiB more than 110 s, and holds a worker the whole time | **fixed** 2026-12-04 (bug eater batch 8, `batch-8`; widened to odt, same cause; on `main` 2026-12-04) | 2026-12-04 | 2026-12-04 |
| PERF-27 | P2 | Performance / performance / server | The server still does file work on its event loop: an upload is probed (a .claudia file unpacked to disk, other zips opened three times), a template is exported, and an export's base64 and JSON are made twice | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| PERF-28 | P2 | Performance / computes / performance | A heavy formula's result is thrown away whenever the document's revision moves, not when its inputs change: in a workbook people keep typing in, it never lands | fixed 2026-12-07 | 2026-12-06 | 2026-12-07 |
| PERF-29 | P2 | Performance / performance / server | Every scrapbook action reads and decrypts the whole document file three times and rewrites it once, fonts and kept originals included | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| UX-01 | P2 | UX | Menus cannot be operated with the keyboard | fixed (read 2026-11-12, not screen-reader tested) |  |  |
| UX-02 | P2 | UX | The grid has no accessible structure | fixed, merged at `cfa2d91` (`grid-a11y.cjs` passes; no screen reader run yet) |  |  |
| UX-03 | P2 | UX | Dialogs do not manage focus | fixed (native `<dialog>`, read 2026-11-12) |  |  |
| UX-04 | P2 | UX | Text and border colours fail WCAG contrast | fixed, merged at `fd4b087` (guarded by a test) |  |  |
| UX-05 | P3 | UX | No dark mode | fixed (2026-11-12) |  | 2026-11-12 |
| UX-06 | — | UX | Web menu differs from decisions D4/D5 | **superseded** by D120 (closed 2026-11-25) |  |  |
| UX-07 | P2 | UX / Web | Website blocks pinch-zoom (`user-scalable=no`) | **closed** 2026-11-25: the website is not in this repository |  |  |
| UX-09 | P2 | UX | Six web menus against four in D4; the Linux shell maps between them | **fixed** before the triage (D121; the rest is CODE-32; closed 2026-11-25) |  |  |
| UX-10 | P2 | UX / Web | An empty server greets everybody as computes, whichever app it serves | **fixed** |  |  |
| UX-11 | P2 | UX | The admin sign-in screen had no way back except the browser's Back button | **fixed** |  |  |
| UX-12 | P2 | UX | Open dialog goes blank if the server has an access secret | **fixed** |  |  |
| UX-13 | P2 | UX | `help_search` leaks one app's topics into another's; composes has none of its own | **fixed** |  |  |
| UX-14 | P2 | UX | "Edit this style…" gallery applies and closes on click instead of showing the style to inspect | **fixed** |  |  |
| UX-15 | P1 | IO / pptx | The PowerPoint exporter cannot be imported, and loses every colour when it can | **fixed** |  |  |
| UX-16 | P2 | UX / Web | A submenu opened by hovering closes again when its item is clicked (File ▸ Manage ▸ …) | **fixed** |  |  |
| UX-17 | P2 | UX / i18n | A browser in `en-US` asks for a catalog that does not exist; in `de-DE` it stays English with no language ticked | **fixed** |  |  |
| UX-18 | P2 | UX / computes | The formula hint covers the column letters exactly when a whole column is to be picked | **fixed** |  |  |
| UX-19 | P2 | UX | Picking the caret's own style back in the gallery pins it: a deviation is then not offered a name, and the next change goes to the old style everywhere | **fixed** |  |  |
| UX-20 | **P1** | UX / AI | The AI in computes does nothing and points at an act/suggest switch no client has | **fixed** 2026-11-12 |  | 2026-11-12 |
| UX-21 | P2 | UX / AI | The chat promises `@ai` where no AI answers (creates), and the refusal names a missing switch | **fixed** 2026-11-24 (closed by the owner: all three apps have an `ai` participant) |  | 2026-11-24 |
| UX-24 | P1 | UX / creates | A named style could not be applied to another text box from where people look for it | **fixed** 2026-11-12 |  | 2026-11-12 |
| UX-25 | P3 | UX / creates | All styles… counted every style's uses as "shapes" when a shape was selected | **fixed** 2026-11-12 |  | 2026-11-12 |
| UX-26 | P2 | UX | The AI mode switch: the unchosen half invisible in the light theme, and the switch below the history | **fixed** 2026-11-12 |  | 2026-11-12 |
| UX-27 | P3 | UX / creates | A new object lands exactly on the previous one, so the second hides the first | **fixed** before the triage (`insertFrame`; closed 2026-11-25) |  |  |
| UX-28 | P2 | UX / BITV | The page declares no language (WCAG 3.1.1) | fixed, merged at `fd4b087` |  |  |
| UX-29 | P2 | UX / BITV | A keyboard user cannot leave the grid, nor skip the menus and toolbar (WCAG 2.1.2, 2.4.1) | fixed, merged at `fd4b087` (`regions.cjs` passes) |  |  |
| UX-30 | P3 | UX / BITV | The tab title does not name the document (WCAG 2.4.2) | fixed, merged at `fd4b087` |  |  |
| UX-31 | P2 | UX / BITV | Pictures, charts and shapes had no description of their own, and nothing could be marked as decoration (WCAG 1.1.1) | fixed, merged at `cfa2d91` (`describe*.cjs` pass); design to confirm |  |  |
| UX-32 | P3 | UX / BITV | The workspace pages have no landmarks (axe `landmark-one-main`, `region`; WCAG 1.3.1, 2.4.1) | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) |  |  |
| UX-33 | P2 | UX | A new document starts with an undoable step: Ctrl+Z removes a new workbook's only sheet | **fixed** 2026-11-13 (D362) |  | 2026-11-13 |
| UX-35 | P2 | UX | 30–37 menu entries per app have no shortcut; the native menu hides the ones the page handles | **fixed** 2026-11-13 (D360) |  | 2026-11-13 |
| UX-36 | P2 | UX / desktop | Features of this round are missing from the native desktop menus (Print, lists, Image, Chart, Names, SQL, …) | **fixed** 2026-11-13 (D361) |  | 2026-11-13 |
| UX-37 | P3 | UX / composes | composes shows an act/suggest switch that changes nothing | **fixed** 2026-11-16 (composes has its AI, D640, D681: *suggest* and *act* differ there now) |  | 2026-11-16 |
| UX-38 | P2 | UX / Linux client | Dialogs are stretched to the window's height in WebKitGTK: huge gaps, a button in a row of its own turns into a circle | **fixed** 2026-11-14 (`web/tests/modal-layout.test.ts`) |  | 2026-11-14 |
| UX-39 | P2 | UX | A dialog or the search panel cannot be moved; its help link did not reach its topic; help topics showed their Markdown as typed | **fixed** 2026-11-15 (D520–D522) |  | 2026-11-15 |
| UX-40 | P2 | UX / creates | A new presentation's first slide had no name; the next one was called "Slide 1" too, and both tabs said "Slide 1" | **fixed** 2026-11-15 |  | 2026-11-15 |
| UX-41 | P2 | UX / composes | Headings, list items and paragraphs could not be pointed at with `#` in the chat | **fixed** 2026-11-15 (D554) |  | 2026-11-15 |
| UX-44 | P3 | UX / BITV | The blinking dots of the side panel ignored `prefers-reduced-motion` (WCAG 2.3.3) | **fixed** 2026-11-17 |  | 2026-11-17 |
| UX-51 | P2 | UX / composes | The words go round the unturned frame of a turned object, not its bounding box (D1226 decides the box); turning is on screen in composes since D1232 | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) |  | 2026-12-02 |
| UX-54 | P3 | UX / a11y | The pages of Server settings (AI model … Security) have no keyboard shortcut, and the menu workbook does not list them | **closed** 2026-11-25: the admin pages are navigation, not menu entries |  |  |
| UX-55 | P2 | UX / record | After its own export, print or PDF the window that did it was not shown its own line in History & Chat: the server tells the other windows only | **fixed** 2026-11-19 in slice B (found by the first end-to-end run; `BaseSession.recorded` reads the record again) |  | 2026-11-19 |
| UX-56 | P2 | UX / creates | Enter in the Rotate by… field is taken by the slide: it starts writing in the selected text box, and the angle is not applied | **fixed** 2026-11-21 (the grid and the slide leave the keys of a dialog inside them to the dialog; `objects.cjs` checks Enter and Backspace; size 2) | 2026-11-20 | 2026-11-21 |
| UX-57 | P2 | UX / computes | Turning a picture by its turn handle did not happen: the press on a handle also reached the cell selection and let go of the picture | **fixed** 2026-11-21 (`objects.cjs` step 5; size 2) | 2026-11-20 | 2026-11-21 |
| UX-58 | P3 | UX / composes | A press on a text box also moved the caret in the words below it | **fixed** 2026-11-21 (`objects.cjs` step 1; size 3) | 2026-11-20 | 2026-11-21 |
| UX-59 | P3 | UX / composes | Up from the second paragraph to the first failed once in four runs: a re-render of a paragraph just saved may undo a native caret move | **closed** 2026-11-25: measured once, not seen again | 2026-11-20 |  |
| UX-61 | P3 | UX / admin | The first-administrator page and Access & documents called the access secret a recovery key for administrators: there is no such recovery, and nobody signs in with it | **fixed** 2026-11-20 (`web/tests/admin-wording.test.ts`; size 3) | 2026-11-20 | 2026-11-20 |
| UX-62 | P3 | UX / composes | ← and → did nothing on a selected object, where the contract says the arrow keys nudge it | **fixed** 2026-11-21 (D1390; `objects.cjs` step 6; size 3) | 2026-11-21 | 2026-11-21 |
| UX-63 | P3 | UX / all apps | The print preview says printing and saving a PDF are "recorded in the document's history"; they go into the exit record, which is not part of the history (glossary) | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) | 2026-11-21 |  |
| UX-66 | P3 | UX / composes | `StylesDialog.vue` hard-codes `#7a4710` for the text of its `.flag` pill instead of a colour token (`--apricot-dark`), so it does not follow the themes | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) | 2026-11-22 |  |
| UX-67 | P3 | UX / a11y | The Heading and Numbering selects in the Styles dialog are unstyled native `<select>`s: they look unlike every other field and may diverge from BITV (focus, contrast, target size not tested) | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) | 2026-11-22 |  |
| UX-69 | P2 | UX / all apps | A viewer is not told she can only look: greyed entries, hidden controls and object gestures are silent (only Delete on a sheet's object says so) | fixed 2026-12-07 (closed in Taiga) | 2026-11-22 | 2026-12-07 |
| UX-70 | P2 | UX / all apps | What an export could not keep is never shown: the losses come back with the file and no client says them | **fixed** 2026-11-25 (batch 4 of the bug eater, `batch-4`) | 2026-11-22 | 2026-11-25 |
| UX-72 | P2 | UX / computes | Search in a workbook does not look at the words on its slides, and "This sheet" searches the sheet behind a slide | **fixed** 2026-11-22 on `e6-31-slides-in-computes` | 2026-11-22 | 2026-11-22 |
| UX-73 | P2 | UX / computes | While a slide is shown, the print bar offers "This sheet" and counts the slide as a sheet | **fixed** 2026-11-22 on `e6-31-slides-in-computes` | 2026-11-22 | 2026-11-22 |
| UX-74 | P3 | UX / AI | While the administrator has Claude off, the owners' dialog shows no check box, so an owner cannot withdraw a consent given earlier; it resumes when Claude is switched on again | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) | 2026-11-22 |  |
| UX-75 | P3 | UX / AI | A window that is open when the administrator changes the provider keeps its old badge until the next consent change or reload | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) | 2026-11-22 |  |
| UX-76 | P3 | UX / computes | The New sheet dialog proposes no name: the field is empty (placeholder "Forecast") and Add Sheet stays off until one is typed, though a new sheet is to get a name like "Sheet2" (E1.13) | **fixed** 2026-11-25 (batch 2 of the bug eater, `batch-2`) | 2026-11-22 | 2026-11-25 |
| UX-78 | P1 | UX / creates | Keys typed in Name & describe… on a slide moved and deleted the text box behind the dialog | **fixed** 2026-11-24 on `e10-4-templates-and-layouts` (D1541) | 2026-11-24 | 2026-11-24 |
| UX-80 | P3 | UX / a11y | The word "hidden" on its pill in the Styles dialog is light on light in dark mode (1.04:1, BITV 1.4.3) | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) | 2026-11-24 |  |
| UX-81 | P2 | UX / Windows | The window opens at the configured size in physical pixels, so on a scaled display (200%) it is half the size the page needs | **fixed** 2026-11-24 on `win-installer-fix` (D749; second attempt after the first had no effect; not run on Windows) | 2026-11-24 | 2026-11-24 |
| UX-82 | P2 | UX / Windows | A console window of node stays open for as long as an app of the Windows client runs, and shows only start-up lines | **fixed** 2026-11-24 on `win-installer-fix` (D750) | 2026-11-24 | 2026-11-24 |
| UX-83 | P3 | UX / Windows | The setup file and the entry in Programs show the icon of composes, not the suite's three-dot icon | **fixed** 2026-11-24 on `win-installer-fix` (D751; not run on Windows) | 2026-11-24 | 2026-11-24 |
| UX-84 | P2 | UX / collaboration | Selecting an object in computes or composes neither locked it nor showed it to colleagues, though D1223 says it does in all three apps | **fixed** 2026-11-25 (batch 2 of the bug eater, `batch-2`) | 2026-11-25 | 2026-11-25 |
| UX-85 | P2 | UX / composes | Name & describe… on a table does not keep its description: the server refuses it with a developer sentence, in English only | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`) | 2026-11-25 | 2026-11-25 |
| UX-86 | P3 | UX / computes | A colleague's name tag on a cell or an object in row 1 is hidden under the column header | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`) | 2026-11-25 | 2026-11-25 |
| UX-87 | P3 | UX / i18n | A new workbook's first sheet is "Sheet1" in every language, beside an offered "Blatt2" | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`) | 2026-11-25 | 2026-11-25 |
| UX-88 | P2 | UX / a11y | A notice (toast) is a `role=status` element made together with its text, which screen readers may not announce (BITV 4.1.3) | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`) | 2026-11-25 | 2026-11-25 |
| UX-89 | P3 | UX / a11y | A table's accessible name is "Table 1 Options…": the Options… button is inside its caption | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`) | 2026-11-25 | 2026-11-25 |
| UX-90 | P2 | UX / a11y | About 25 other `role="status"` elements appear with their text already in them (`v-if`), so screen readers may not announce them (BITV 4.1.3), as the notice did (UX-88) | **fixed** 2026-11-25 (batch 4 of the bug eater, `batch-4`) | 2026-11-25 | 2026-11-25 |
| UX-91 | P2 | UX / composes / Firefox | In Firefox the down arrow from the paragraph above a new table does not put the caret in its first box (Chromium does) | **fixed** 2026-12-04 (bug eater batch 7, `batch-7`; on `main` 2026-12-04) | 2026-11-25 | 2026-12-04 |
| UX-93 | P2 | UX / a11y | The font banner ("This document uses fonts this server does not have …") is dark text on a dark ground, about 1.1:1 (BITV 1.4.3 asks 4.5:1) | fixed 2026-12-07 (closed in Taiga) | 2026-11-25 | 2026-12-07 |
| UX-97 | P3 | UX / clients | The web menus and the desktop menus disagree in six places: the About entry's words, where Clear Cell Style sits, Flow and Page in composes' View, and the order of two pivot entries | **fixed** on `menus` (slice 4 of the menu work: the web assembles its menus from the one definition, D1644) | 2026-11-25 | 2026-11-25 |
| UX-98 | P2 | UX / clients | Assign New Owner…, Accept Ownership…, Leave Document… and Delete From Server… are in no menu of any client: their places, File ▸ Manage ▸ My Role… and the front page (D1608), are not built | **fixed** on `menus` (File ▸ Manage ▸ My Role…, and Delete in the list of the front page; D1656) | 2026-11-25 | 2026-11-26 |
| UX-99 | P3 | UX / menus | The workbook's context menus lack what the web's have: a reference's Show As and Remove Reference, an object's wrap Gap…, computes' purpose of a table's column | **fixed** on `menus` (a reference's Show As ▸ and Remove Reference in the workbook and the definition; D1655, for the owner to confirm) | 2026-11-25 | 2026-11-26 |
| UX-100 | P3 | UX / composes | Shift+Home over words just typed, not sent yet, selects nothing: Copy, Cut and Name & Describe… are then not offered | **fixed** on `menus` (a selection into the words not sent yet is kept until they are sent) | 2026-11-25 | 2026-11-26 |
| CODE-112 | P2 | Code / clients | The page told the Windows and macOS shells the states of context-menu entries, which they refused as unknown actions at every report | **fixed** on `menus` (slice 6: the page names only the bar's entries) | 2026-11-26 | 2026-11-26 |
| CODE-135 | P3 | creates / docs | Stale "templates, layouts and groups come later (E10.4)" in `claudia_creates` and `pptx.py` | **fixed** 2026-12-02 on `e10-1-order-and-groups`, waiting for the owner's acceptance | 2026-12-01 | 2026-12-02 |
| CODE-136 | P3 | composes / objects | Composes draws its objects in the order the client learned of them, not in the stack's order, so overlapping objects can lie the other way round after a reload or for a colleague | **fixed** 2026-12-02 on `e10-1-order-and-groups`, waiting for the owner's acceptance (step 1) | 2026-12-01 | 2026-12-01 |
| PROC-71 | P2 | Process | The Linux client's GTK tests had not run on `menus` since slice 2: seven of them still asked for File ▸ Save and Shift+F10 | **fixed** on `menus` (brought to the definition; run under Xvfb) | 2026-11-26 | 2026-11-26 |
| PROC-73 | P2 | Process / tests | The scenario "A reference has a context menu of its own" failed on CI: it pressed Enter in the reference picker before the heading was in its list | **fixed** on `menus` (the step waits for the heading to be chosen) | 2026-11-26 | 2026-11-26 |
| UX-94 | P3 | UX / desktop clients | The list of a place's documents is headed "On {place}", which reads "On Shared on this computer" with the new place names | **fixed** 2026-11-26 (`mac-installer`, E8.5 parts 1 and 2, merged into `main` with the owner's agreement) | 2026-11-25 | 2026-11-26 |
| UX-101 | P2 | UX / creates, composes | While I edit the words of a text box, they are drawn smaller and paler than the box shows them | fixed 2026-12-07 (closed in Taiga) | 2026-11-30 | 2026-12-07 |
| CODE-108 | P2 | Code / desktop clients | A desktop window cannot connect to a server of all three apps (`"app": null`), so "Shared on this computer" cannot be opened | **fixed** 2026-11-29 (`code-108-multi-app-connect`, E3.12 closing, D1680; merged into `main` with the owner's acceptance) | 2026-11-25 | 2026-11-29 |
| UX-103 | P2 | UX / print, all apps | In the print preview the menus still offered every action, also those that change the document ("Insert text box"), and choosing one ran it | **fixed** 2026-12-01 (`ux-103-print-preview-menus`, accepted by the owner) (D1760–D1762) | 2026-12-01 | 2026-12-01 |
| UX-104 | P2 | UX / composes | A container at the very end of a text leaves no way to put the caret after it and go on writing; the same may hold for every other kind of object (D1331 only settled tables) | **fixed** 2026-12-01 (`ux-104-end-of-text`, D1780–D1785; merged into `main` with the owner's acceptance) | 2026-12-01 | 2026-12-01 |
| UX-108 | P2 | UX / composes | Typing at the place an object hangs from carries the object along: the words go before its place, not after it as D1780 says, and the object moves right as the words come | **fixed** 2026-12-04 (bug eater batch 7, `batch-7`, D2018; on `main` 2026-12-04) | 2026-12-01 | 2026-12-04 |
| UX-109 | P3 | UX / composes | While the paragraph after a table or a table of contents is still being made, a click elsewhere loses the caret to it when the server answers, and a key typed lands nowhere | **fixed** 2026-12-04 (bug eater batch 7, `batch-7`; on `main` 2026-12-04) | 2026-12-01 | 2026-12-04 |
| CODE-144 | P2 | computes / print | Cells typed since a sheet was loaded did not print (a new sheet printed nothing) until the document was opened again | **fixed** 2026-12-01 (`ux-103-print-preview-menus`, accepted by the owner) | 2026-12-01 | 2026-12-01 |
| UX-110 | P3 | UX / print | Escape in an open menu closed the print preview as well | **fixed** 2026-12-01 (`ux-103-print-preview-menus`, accepted by the owner) | 2026-12-01 | 2026-12-01 |
| UX-111 | P3 | UX / composes | Ctrl+Backspace and Ctrl+Delete end a word at ä, ö, ü and ß (the client's word steps know only ASCII letters), so "Grüße" is deleted in pieces | **fixed** 2026-12-04 (bug eater batch 7, `batch-7`; on `main` 2026-12-04) | 2026-12-01 | 2026-12-04 |
| UX-116 | P2 | UX / creates, BITV | A screen reader read a slide's objects back to front: the page listed them in the order they are painted, while D1740 says front first | **fixed** 2026-12-02 on `e10-1-order-and-groups`, waiting for the owner's acceptance | 2026-12-02 | 2026-12-02 |
| UX-117 | P3 | UX / creates | Paste of copied objects (not a picture) did nothing where the page may not read the system clipboard: the window's own last copy was looked for among pictures only | **fixed** 2026-12-02 on `e10-1-order-and-groups`, waiting for the owner's acceptance | 2026-12-02 | 2026-12-02 |
| UX-118 | P3 | UX / computes | Retyping a column's header in a named range does not change the axis label of a chart that reads it | **fixed** 2026-12-04 on `e6-33-channels-build`, on `main` 2026-12-05 (E6.33 slice A) | 2026-12-02 | 2026-12-04 |
| UX-119 | P3 | UX / computes | A chart on a slide cannot be moved back onto a sheet, while a chart on a sheet has "Move to Slide" | **fixed** 2026-12-03 on `e6-33-move-to-sheet-build`, on `main` 2026-12-05 (D1867 to D1869) | 2026-12-02 | 2026-12-03 |
| UX-120 | P3 | UX / computes | Removing a sheet that a chart reads is refused with the chart's internal id ("g2") instead of its name | **fixed** 2026-12-04 on `e6-33-channels-build`, on `main` 2026-12-05 (E6.33 slice A) | 2026-12-04 | 2026-12-04 |
| UX-128 | P2 | UX / composes | A picture that takes room from the lines (above and below, around), dragged sideways, jumped: up by the room it took, or to the left edge, and the words went beside it | **fixed** 2026-12-05 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-04 | 2026-12-05 |
| UX-134 | P3 | UX / computes | Insert had no Text Box and no Shape: on a slide tab they could be placed only with the tool bar's buttons, though composes and creates have both in Insert and the menu workbook lists them for computes | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-06 | 2026-12-06 |
| UX-135 | P2 | UX / computes, a11y | Name & Describe… on a slide tab ignored the selected text box, shape or picture and opened for the cells of the sheet ("Cells need a name before they can be described"), so an object on a slide could not be named or described from the menu | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-06 | 2026-12-06 |
| UX-137 | P3 | UX / creates, keyboard | Escape left the layout editor only when the keyboard was on the slide: with the keyboard on the page around it, Escape did nothing and the editor stayed open | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-06 | 2026-12-06 |
| UX-126 | P3 | UX / a11y | A screen reader does not hear an object's own name: the label of a text box, shape, picture or container is its kind and its description (or its words), and in composes its wrap, so the description is said as the name and is not the description | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-04 | 2026-12-06 |
| UX-127 | P3 | UX / keyboard | A composes text box or shape reached with Tab is only selected by Enter: a second Enter opens it for writing, though Enter is meant to open it | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-04 | 2026-12-06 |
| UX-129 | P2 | UX / containers | Drawing a container is an undo step of its own ("Render"): one Undo after writing a formula takes back only its drawing, and a drawing that ends after the container was removed is recorded after the removal, so Undo takes back the drawing instead of bringing the container back | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-05 | 2026-12-06 |
| UX-130 | P3 | UX / containers | The history names a container by an internal id: "Edited the container ra6ceeb3b" | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-05 | 2026-12-06 |
| UX-131 | P3 | UX / containers, a11y | A container's description is written at its first drawing and never again: after "x^2" is changed to "x^2 + 1" a screen reader and the exported file still say "latex: x^2" | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-05 | 2026-12-06 |
| UX-132 | P3 | UX / creates | The creates editor shows no thumbnails of its slides: the slides are tabs with their names only, so what is on a slide is seen only on the slide itself (small pictures of the slides are only in the show's overview) | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-05 | 2026-12-06 |
| UX-133 | P2 | UX / creates, computes | A space typed after the words a slide's text box or shape already has is lost: "Kale 12", then End and " Crop Kilos", gives "Kale 12Crop Kilos" | **closed** 2026-12-06 on `invariants-test-lib`: not a bug of the app, a mistake of the test | 2026-12-05 | 2026-12-06 |
| UX-136 | P2 | UX / computes I/O, containers | A container saved as ods or xlsx and opened again is not shown: "1 things it holds are not shown, and stay in the kept file" | **fixed** 2026-12-06 on `invariants-test-lib`, waiting for the owner's acceptance | 2026-12-06 | 2026-12-06 |
| UX-138 | P2 | UX / a11y / all apps / bitv / keyboard | Context menus and the menus of the scrapbook, search, open dialog and fonts page say role="menu" but take no arrow keys, and focus falls to the page when they or a popover close | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| UX-139 | P2 | UX / all apps / keyboard / objects | Letting go of Alt after turning an object with Alt held (no snapping) moves the focus to the menu bar: the next arrow key walks the menus instead of nudging the object | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| UX-140 | P2 | UX / a11y / bitv / creates | The running presentation says aria-modal but does not hold the focus: Tab leaves the show for controls nobody can see | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| UX-141 | P2 | UX / a11y / admin | Server settings: Typesetting, Security and AI stay blank when loading fails and show nothing while loading; an administrator is removed with one unlabelled click, and Access uses the browser's confirm() | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| UX-142 | P2 | UX / all apps | Errors the user should hear about are dropped: Edit ▸ Paste does nothing when the browser will not read the clipboard (plain HTTP on a LAN), "Copied" shows when copying failed, cells stay empty when the grid's fetches fail, the print preview shows a raw English exception | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| UX-145 | P2 | UX / chat | The send button of the chat does nothing on a click: only Enter sends | fixed 2026-12-07 | 2026-12-07 | 2026-12-07 |
| CODE-01 | P2 | Code | No coverage, no web lint; Playwright not declared | **fixed** |  |  |
| CODE-02 | P3 | Code | 26 build files tracked in `web/dist` | fixed |  |  |
| CODE-05 | P3 | Code | Dead branch in `Gateway.admit`; stale docstring in `state.py` | **fixed** (the branch was not dead: comment corrected) |  |  |
| CODE-07 | P3 | Code | `uv.lock.rej` committed at the repository root | fixed |  |  |
| CODE-08 | P3 | Code | `ruff format --check` fails; the gate does not run it | fixed |  |  |
| CODE-09 | P3 | Code | e2e scripts exist without `package.json` entries | fixed |  |  |
| CODE-10 | P1 | Code | `main` at `558f429` has a real `SyntaxError` in 10 files: `except A, B:` instead of `except (A, B):` | fixed |  |  |
| CODE-11 | P3 | Code | Windows client: its generated menu is stale, and a test depends on the clone's folder name | **fixed** |  |  |
| CODE-12 | P3 | Code | `.gitignore` ignores the tracked `docs/` sources; two test documents are committed | **fixed** |  |  |
| CODE-13 | P2 | Code / Perf | `WorkerPool` is built and owned by every hub, and nothing submits work to it | **fixed** 2026-11-19: imports run on the pool, heavy formula calls are sent to it (D1314); the what-if outcomes are not (PERF-10) |  | 2026-11-19 |
| CODE-14 | P2 | Code / Arch | The Windows and macOS shells are one design kept as two copies (~1,550 identical lines) | **fixed** 2026-11-15 (D660) |  | 2026-11-15 |
| CODE-15 | P2 | Code | `./start.sh` kept documents in three layouts and all servers' state in one shared folder | **fixed** 2026-11-12 |  | 2026-11-12 |
| CODE-16 | P2 | Code / macOS | The macOS client's generated creates menu had no Format ▸ Apply Style…, and nothing checked it | **fixed** 2026-11-12 |  | 2026-11-12 |
| CODE-17 | P3 | Code / tests | Three names for "use this browser" in the tests (`CHROME`, `CHROMIUM`, `CLAUDIA_CHROMIUM`) | **fixed** 2026-11-22 (D1453, `e2e-guard`) |  | 2026-11-22 |
| CODE-18 | P2 | Code / Arch | The search panel and protocol "for all three apps" speak only in sheet, row and column | **fixed** 2026-11-13 (D289) |  | 2026-11-13 |
| CODE-19 | P3 | Code | A debugging scan of the garbage collector and a 10 s sleep loop left in the journal | fixed 2026-12-11 (closed in Taiga) |  | 2026-12-11 |
| CODE-20 | P3 | Code / Supply chain | The Dockerfile copies `uv:latest`: the image's build tool is not pinned | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) |  |  |
| CODE-22 | P2 | Code / Import | An xlsx with an array formula failed to import; one edit dropped a sheet's lists, icon sets and spill marks | **fixed** 2026-11-13 |  | 2026-11-13 |
| CODE-23 | P2 | Code / clients | The Windows and macOS menus lacked Insert ▸ Container: their generated menus were stale and CI's client job red (CODE-16 again) | **fixed** 2026-11-15 |  | 2026-11-15 |
| CODE-24 | P3 | Code / server | `add_object` with kind `rendered` or `diagram` failed inside the server after a message that allowed them | **fixed** 2026-11-15 |  | 2026-11-15 |
| CODE-25 | P2 | Code / Export | A renamed object loses its name in pptx and odp without the export saying so (D450) | **fixed** 2026-11-25 (batch 4 of the bug eater, `batch-4`) |  | 2026-11-25 |
| CODE-26 | **P1** | Code / macOS client | Closing a window with its close button crashes the macOS app every time (Neutralino 6.8.0) | **fixed** 2026-11-15 (D506) |  | 2026-11-15 |
| CODE-27 | P2 | Code / Arch | The object methods are written once in the kernel and three times on the wire | **fixed** 2026-11-19: the server's methods 2026-11-15; composes' Edit ▸ Image… and Format ▸ Name & describe… (D1317) followed; the web sessions' copies are CODE-35 |  | 2026-11-19 |
| CODE-33 | P3 | Code | `claudia-client` is a package no client uses | **fixed** 2026-11-16 (D700) |  | 2026-11-16 |
| CODE-34 | P3 | Code / Windows | Atomic writes are written seven times; five lack the Windows retry | **fixed** 2026-11-16 (D701) |  | 2026-11-16 |
| CODE-35 | P3 | Code / web | The web sessions repeat their write call 57 times and three shared methods | **fixed** before the triage (D1432; closed 2026-11-25) |  |  |
| CODE-36 | P3 | Code / web | `localStorage` is guarded six times over | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) |  |  |
| CODE-37 | P3 | Code / web | Two image dialogs that differ in one prop | **fixed** before the triage (one `ImageImportDialog.vue`; closed 2026-11-25) |  |  |
| CODE-40 | P3 | Code / macOS client | An orphaned build file in the macOS creates app | **fixed** 2026-11-15 (with D660) |  | 2026-11-15 |
| CODE-42 | P3 | Code / Export | Exports named a generic font family by a font Claudia does not show | **fixed** 2026-11-16 (E3.13) |  | 2026-11-16 |
| CODE-43 | P2 | Code / Import | docx and odt import ignored the file's fonts and reported no loss | **fixed** 2026-11-16 (E3.13) |  | 2026-11-16 |
| CODE-44 | P2 | Code / Import | pptx and odp import did not read fonts | **fixed** 2026-11-16 (E3.13) |  | 2026-11-16 |
| CODE-45 | P2 | Code / Import | pptx placeholders (titles, body text) are not imported at all | **fixed** 2026-11-25 (batch 4 of the bug eater, `batch-4`) |  | 2026-11-25 |
| CODE-46 | P2 | Code / Import | The slides importers do not read text size and colour, so most boxes are a `look` loss | **fixed** 2026-11-17 (IEW-20, D467: `_pptx_looks` and `_odp_looks` read a box's size and colour) |  | 2026-11-17 |
| CODE-48 | P3 | Code / Web | After naming the first administrator, the server settings stayed on the setup form | **fixed** 2026-11-17 |  | 2026-11-17 |
| CODE-49 | P2 | Code / Server | Add fonts… stayed blocked for 30 minutes after too many files were chosen | **fixed** 2026-11-17 |  | 2026-11-17 |
| CODE-50 | P2 | Code / Render | LaTeX formulas ignored fonts added while the server ran ("Latin Modern Roman is not available") | **fixed** 2026-11-17 |  | 2026-11-17 |
| CODE-51 | P2 | Code / Server | A container whose picture was never made stayed on "Drawing…" for ever, also after reopening the document | **fixed** 2026-11-17 |  | 2026-11-17 |
| CODE-52 | P3 | Code / Typeset | A TeX error was cut at 79 characters ("Fatal Package", "cannot be f") | **fixed** 2026-11-17 |  | 2026-11-17 |
| CODE-54 | P3 | Code / Render | A finished picture is kept without the fonts in its key, so it stays after a font of the same family and style is replaced | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) |  |  |
| CODE-55 | P2 | Code / Server | A tool path changed in Server settings (xelatex, pdftocairo) was used only after a restart of the server | **fixed** 2026-11-17 |  | 2026-11-17 |
| CODE-56 | P3 | Code / computes | A new sheet can get the id of a removed sheet | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) |  |  |
| CODE-57 | P2 | Code / core | Undoing typing after an undone delete that cut into it removes the wrong characters | **fixed** 2026-11-17 |  | 2026-11-17 |
| CODE-58 | P2 | Code / Export | pptx and odp exports drop border, padding, line-height, letter-spacing, hyphenation and margins of creates text styles and report no loss | **fixed** 2026-11-17 (D760: reported, not yet written) |  | 2026-11-17 |
| CODE-59 | P3 | Code / Drift | `OBJECT_KINDS` was written in `claudia_core` and again in `claudia_computes.model` | **fixed** 2026-11-17 |  | 2026-11-17 |
| CODE-60 | P2 | Code / Drift | Facts written twice: the web's built-in style ids and `'body-text'` literals, `VisualObject.kind` in `layout/` lacks `rendered`, list leader dots drawn differently by the editor and the display list | **fixed** 2026-11-17 (D761); see CODE-63 |  | 2026-11-17 |
| CODE-61 | P3 | Process / Backlog | Stale statuses in the backlog (E9.30, E10.21, probably E9.31 say open where code exists) | **fixed** (seen 2026-11-20: E9.30 and E9.31 are `done`, E10.21 is `in-progress`) |  |  |
| CODE-64 | P2 | composes | The browser editor does not draw the text wrap (the flowing view shows objects over the words; Page view and print wrap) | **fixed** 2026-11-18 (D1068) |  | 2026-11-18 |
| CODE-65 | P2 | composes I/O | `dx`/`dy` of an object is not written to or read from DOCX/ODT | **fixed** 2026-11-18 (D1067) |  | 2026-11-18 |
| CODE-66 | P3 | computes I/O | A picture added to an imported XLSX or ODS is not written into it: the patch of a kept file does not add pictures (reported as `object`) | **fixed** 2026-11-25 (batch 4 of the bug eater, `batch-4`) |  | 2026-11-25 |
| CODE-70 | P3 | computes I/O | The patch of a kept XLSX or ODS does not add pivot tables either (reported), as it does not add pictures (CODE-66) | **fixed** 2026-11-25 (batch 4 of the bug eater, `batch-4`) |  | 2026-11-25 |
| CODE-72 | P3 | Code / docs | `KdfParams`' docstring said that the cost can be raised "at the next login"; it cannot for a document with several people | **fixed** 2026-11-19 |  | 2026-11-19 |
| CODE-73 | P2 | Code / security | File ▸ Download wrote the unencrypted content-only JSON while D110 and the menu workbook say it is the sealed file | **fixed** 2026-11-19 (D1270, E2.12) |  | 2026-11-19 |
| CODE-78 | P2 | Code / i18n | A refusal of a model (a `ValueError` of core, computes, composes or creates) reaches a German user in English | **fixed** 2026-11-23 on `code-78-translated-refusals` (D1510) | 2026-11-22 | 2026-11-23 |
| CODE-79 | P2 | Code / AI | The decision which provider answers was made once, when the question was started; a switch of the administrator or of the document's consent while a question ran changed nothing until it ended | **fixed** 2026-11-22 on `e7-11-claude-provider` (D1497) | 2026-11-22 | 2026-11-22 |
| CODE-77 | P2 | Code / computes | Undoing a chart leaves it in the workbook (the server does not forget it), and the page reports a Plotly error | **fixed** 2026-11-23 on `e6-31-slides-in-computes` (D1475) | 2026-11-22 | 2026-11-23 |
| CODE-83 | P2 | Code / computes | Writing in a text box on a workbook's slide is an internal server error | **fixed** 2026-11-23 on `e6-31-slides-in-computes` | 2026-11-23 | 2026-11-23 |
| CODE-67 | P3 | computes I/O | Pictures of an XLSX or ODS are not read into the model: they stay in the file, are counted as `picture`, and survive an edit, but cannot be moved or described in computes | **fixed** 2026-11-24 on `e6-31-slides-in-computes` (D1478) | 2026-11-19 | 2026-11-24 |
| CODE-69 | P3 | Code / shared objects | A shape's text is a plain `str`, not the shared paragraph entity: no styles, no authorship runs, no per-host overflow policy | **superseded** by D181 / E10.17 (closed 2026-11-25; the per-host overflow policy is not re-filed) |  |  |
| CODE-71 | P3 | Code / web | `contextMenuItems` in `object-menu.ts` types four key hints by hand ("Enter", "Ctrl+X", "Ctrl+C", "Del"); the others come from the manifest through `hintOf` (see UX-47) | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) |  |  |
| CODE-84 | P3 | Code / creates I/O | The pptx and odp readers and writers keep their own DrawingML preset names, shape look and ODF graphic-style code beside `claudia_opc_io.drawingml` and `claudia_odf_io.boxes` (D1479), which texts and spreadsheets share | **fixed** 2026-11-24 on `e6-31-slides-in-computes` (D1480) | 2026-11-24 | 2026-11-24 |
| CODE-75 | P3 | Code / web clients | Only composes refused a change of a viewer before sending it; computes sent it and showed the server's refusal, creates checked in some places only | **fixed** on `architecture-improvements` (D1432) | 2026-11-21 | 2026-11-21 |
| CODE-76 | P3 | Code / web clients | The sheet session ignored `shape` events, so an outline a colleague's sheet object needed arrived only with a reload | **fixed** on `architecture-improvements` (D1432) | 2026-11-21 | 2026-11-21 |
| CODE-80 | P2 | Code / AI / privacy | A question to Claude sends, before Claude asks for anything, the sheet list and the top left of the first three sheets (`workbook_lens.orient`; likewise the other two lenses' first look), so a sheet the question has nothing to do with can leave the server; the @core scenario "Claude is sent what the dialog says and nothing else" says it must not | **fixed** 2026-11-23 on `e7-2-skills-and-persona` (D1568) | 2026-11-22 | 2026-11-23 |
| CODE-81 | P2 | Code / AI | The model was shown doubled braces where a request is explained (`HOW_TO_ASK`, the computes and creates examples), so it did not learn the form of a request: in composes it answered with nothing, in creates it pasted its list into the chat | **fixed** 2026-11-24 on `e7-2-skills-and-persona` (D1566) | 2026-11-23 | 2026-11-24 |
| CODE-82 | P2 | Code / AI | An empty final answer read "I have nothing to add.", and Claude's answers were cut at the local model's 512 tokens, so a 300-word text failed and a one-sentence text worked | **fixed** 2026-11-24 on `e7-2-skills-and-persona` (D1564, D1565) | 2026-11-23 | 2026-11-24 |
| CODE-85 | P3 | Code / server | A junk file in `STATE_DIR/templates` stopped the server from starting (the library only caught `ValueError`); a file with the name or id of another template was kept | **fixed** 2026-11-23 on `e10-4-templates-and-layouts` | 2026-11-23 | 2026-11-23 |
| CODE-86 | P3 | Code / creates | A crafted template state (a `diagrams` entry) made the admin's check and add answer 500 instead of a sentence | **fixed** 2026-11-23 on `e10-4-templates-and-layouts` | 2026-11-23 | 2026-11-23 |
| CODE-87 | P3 | Code / creates | A template name or purpose could hold line breaks, control characters and bidirectional controls, which reach the upload name, the history and the lists | **fixed** 2026-11-23 on `e10-4-templates-and-layouts` | 2026-11-23 | 2026-11-23 |
| CODE-88 | P3 | Code / server | Adding a template whose name was taken answered 400 and checking it 409; the new presentation was made before the desk was asked whether it had room | **fixed** 2026-11-23 on `e10-4-templates-and-layouts` | 2026-11-23 | 2026-11-23 |
| CODE-89 | P2 | Code / web | A new presentation never started from the template that was chosen: the client read the held upload's token from the wrong key | **fixed** 2026-11-24 on `e10-4-templates-and-layouts` | 2026-11-24 | 2026-11-24 |
| CODE-90 | P3 | Code / server | A template's card counted the layouts it hides, and the admin check listed them too | **fixed** 2026-11-24 on `e10-4-templates-and-layouts` | 2026-11-24 | 2026-11-24 |
| CODE-91 | P3 | Code / web | Starting a presentation from a template said "… is here. The file was not kept", though nobody gave a file | **fixed** 2026-11-24 on `e10-4-templates-and-layouts` | 2026-11-24 | 2026-11-24 |
| CODE-93 | P1 | Code / Windows | The installed Windows client opens no window: the launcher looks for its apps in a repository that an installation does not have | **fixed** 2026-11-23 on `win-installer-fix` (D746) | 2026-11-23 | 2026-11-23 |
| CODE-94 | P2 | Code / Windows | Help ▸ About opens nothing on the start page of the Windows and macOS clients | **fixed** 2026-11-24 on `win-installer-fix` (D748) | 2026-11-24 | 2026-11-24 |
| CODE-95 | P1 | Code / Windows | Every app of the Windows client stayed on "Starting…": the page waited for the window's resize, which never answered | **fixed** 2026-11-24 on `win-installer-fix` (D749) | 2026-11-24 | 2026-11-24 |
| CODE-96 | P3 | Code / Windows | Neutralino logged two errors on every start of a desktop app: `NE_RS_TREEGER` (no resources.neu) and `NE_RS_UNBLDRE` (/favicon.ico) | **fixed** 2026-11-25 on `win-installer-fix` (D752) | 2026-11-25 | 2026-11-25 |
| CODE-97 | P2 | Code / Windows | A node.exe (the core of a window) stayed running after its window was killed: Neutralino does not end its extension and the link to it did not break | **fixed** 2026-11-25 on `win-installer-fix` (D753) | 2026-11-25 | 2026-11-25 |
| CODE-92 | P2 | Code / i18n | The server settings answer only in English: the administrator API's refusals were plain text, not messages | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`), D2003 | 2026-11-24 |  |
| CODE-98 | P3 | Code / web | About 25 components repeat the look-only notice instead of calling `session.tellLookOnly()` | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`) | 2026-11-25 | 2026-11-25 |
| CODE-99 | P2 | Code / desktop clients | A person's apps use any Claudia server on port 8765 of the computer as their own, also another person's or a service's: with two people logged in, the second one's documents are saved in the first one's home folder | **fixed** 2026-11-26 (`mac-installer`, E8.5 parts 1 and 2, merged into `main` with the owner's agreement) | 2026-11-25 | 2026-11-26 |
| CODE-100 | P2 | Code / desktop clients | Next to a service of another version, the apps refuse to start and say it stops after ten minutes, which a service never does | **fixed** 2026-11-26 (`mac-installer`, E8.5 parts 1 and 2, merged into `main` with the owner's agreement) | 2026-11-25 | 2026-11-26 |
| CODE-106 | P3 | Code / tests | Tests reached into private code where a public seam was missing: `_calculate_loaded`, `Hub._documents`, `KdfPolicy._set`, `WorkerPool._discard`, eleven private names patched | **fixed** 2026-11-25 (`test-quality`) | 2026-11-25 | 2026-11-25 |
| PROC-01 | P1 | Process | No CI workflow in the repository | fixed (verified at `54d1245`) |  |  |
| PROC-02 | P2 | Process | The quality gate prints "everything is clean" when half of it was skipped | fixed |  |  |
| PROC-03 | P2 | Process | Work described as delivered is not in the repository | fixed |  |  |
| PROC-04 | P1 | Process / CI | CI's Python job fails on every OS: "e2e greeting" skips and `--ci` does not allow it | **fixed** |  |  |
| PROC-05 | P2 | Process / CI | CI's web type check checks nothing (`vue-tsc --noEmit` over a `files: []` tsconfig) | **fixed** |  |  |
| PROC-06 | P2 | Process / CI | No CI job runs a browser or the Windows client; the `web/e2e` scripts had rotted unnoticed | **fixed** |  |  |
| PROC-07 | P3 | Process / tests | A performance guard measures the garbage collector and fails now and then | **fixed** |  |  |
| PROC-08 | P3 | Process / tests | A test of the gate fails on every machine where `npm install` has been run | **fixed** |  |  |
| PROC-09 | P1 | Process / CI | Two branches both released claudia-core 0.13.0; the gate fails on the duplicate | **fixed** 2026-11-12 |  | 2026-11-12 |
| PROC-10 | P1 | Process / CI | The Sphinx build fails: `Budget`, `Lens`, `Recorder` are in signatures but not in the reference | **fixed** 2026-11-12 |  | 2026-11-12 |
| PROC-11 | P2 | Process / CI | The LibreOffice check broke silently: its job may fail and nothing else runs its code | **fixed** 2026-11-12 |  | 2026-11-12 |
| PROC-12 | P1 | Process / CI | The Linux client's end-to-end test reads the page address before the page starts loading | **fixed** 2026-11-12 |  | 2026-11-12 |
| PROC-13 | P2 | Process | Nothing pins Python 3.14: `uv` takes 3.15 where it is installed, and OpenVINO cannot be installed there | **fixed** 2026-11-12 |  | 2026-11-12 |
| PROC-14 | P2 | Process / CI | Two web browser scripts fail on `main` (a stale selector, and UX-20) | **fixed** 2026-11-12 |  | 2026-11-12 |
| PROC-16 | P3 | Process / tests | The undo performance guard measured one sample and failed now and then | **fixed** 2026-11-12 |  | 2026-11-12 |
| PROC-17 | P2 | Process / CI | `web/e2e/demo.cjs` fails again once the client sends *suggest*: it never switched to *act* | **fixed** 2026-11-12 |  | 2026-11-12 |
| PROC-18 | **P1** | Process / CI | The gate fails on every fresh clone: a note names `web/public/wasm`, a build output | **fixed** 2026-11-13 |  | 2026-11-13 |
| PROC-19 | P2 | Process / CI | Six browser scripts and the macOS client's own tests ran nowhere; image and .deb ignored `layout/` | **fixed** 2026-11-13 |  | 2026-11-13 |
| PROC-20 | **P1** | Process / CI | Two end-to-end tests on `main` fail: `demo.cjs` (the grid's blank active cell) and the Linux client (D915) | **fixed** 2026-11-13 |  | 2026-11-13 |
| PROC-21 | P2 | Process / CD | The demo deployment checks `demo.claudiaoffice.de`, a domain that is not ours | **fixed** 2026-11-13 |  | 2026-11-13 |
| PROC-22 | P3 | Process / CI | The LibreOffice job may still fail silently, though it has passed every round | **fixed** 2026-11-25 (batch 2 of the bug eater, `batch-2`); its test made Windows-proof on `main` | 2026-11-25 | 2026-11-25 |
| PROC-23 | **P1** | Process / CI | Three web e2e scripts on `main` fail after the dock merge (`demo`, `composes`: the chat box; `keys`: the View menu); `details.cjs` never ran in CI | **fixed** 2026-11-15 |  | 2026-11-15 |
| PROC-24 | **P1** | Process / CI | `main` after the last merge was red: two tests (a story id and decision numbers D730–D735 used twice) | **fixed** 2026-11-17 |  | 2026-11-17 |
| PROC-25 | P2 | Process / CD | The demo deployment was not gated on CI: it deployed whatever an image push produced, also from a red `main` | **fixed** 2026-11-17 |  | 2026-11-17 |
| PROC-26 | P3 | Process / Supply chain | No dependabot: five lockfiles and the workflows were never watched | **fixed** 2026-11-17 |  | 2026-11-17 |
| PROC-27 | P2 | Process / Supply chain | Actions are pinned by tag, not SHA; the `latest` image tag follows a red `main`; CI has no CodeQL and no `pip-audit` | **fixed** 2026-11-17 (D762); first runs unseen |  | 2026-11-17 |
| PROC-28 | P2 | Process / E2E | `web/e2e/objects.cjs` (D1231) was written and never run: the sandbox had no browser. Its first run is the proof of D1221–D1232 on screen | **fixed** 2026-11-20: first run on `fix-table-exit-object-sizes`; its red steps are app bugs, UX-56 to UX-58 |  | 2026-11-20 |
| PROC-29 | P3 | Process / E2E | No scenario asserts that a second window sees a holder's outline and name tag (D1223), nor that a colleague's drag is not shown live | **fixed** 2026-11-25 (batch 2 of the bug eater, `batch-2`) | 2026-11-25 | 2026-11-25 |
| PROC-31 | P3 | Process / i18n | `po/claudia.pot` goes stale at every merge of `main`: only its `#:` source lines move, no msgid changes, and the i18n check of `check_debt.py` fails on them | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) |  |  |
| PROC-32 | P3 | Process / docs | `claudiaoffice-log/notes/claudia-menus.xlsx` is not in the repo: the keys of this round are only in the generated key table, and the rows the contract note lists "for the workbook" are not settled | **fixed** 2026-11-19 (in the repo since `496b3db`; the keys of the later rounds are in it) |  | 2026-11-19 |
| PROC-33 | P3 | Process / gate | Patches 9–11 had ruff failures (lines over 120 characters in three files) that only the gate on the merged tree found | **fixed** 2026-11-19 (patch 12) |  | 2026-11-19 |
| PROC-34 | P3 | Process / backlog | The `backlog` branch had renamed `e0.3-shells-gtk-with-webkitgtk-6-0.md` (an Obsidian plugin does that when a title changes) so the story and its epic no longer named each other and `tests/test_backlog.py` failed | **fixed** 2026-11-19 (file name restored) |  | 2026-11-19 |
| PROC-35 | P3 | Process / e2e | `uv run pytest tests/e2e` as one run fails three tests ("Playwright Sync API inside the asyncio loop") that each pass alone: an earlier test leaves an event loop running | **fixed** 2026-11-19 on branch `e2-document-sec` (measured on the branch, which has no change to the other e2e tests) |  | 2026-11-19 |
| PROC-36 | P3 | Process / tooling | A `ruff` installed outside the project (0.16.9) rewrites `except (A, B):` into `except A, B:` and reformats unrelated files; the project pins `ruff<0.15` for this | **fixed** 2026-11-19 (a rule in `CONTRIBUTING.md`, rule 5) |  | 2026-11-19 |
| PROC-37 | P2 | Process / scope | D1272 says an export's history and chat come back in with their authors as text; slice B imports the content only (`import_state` returns the state, the `history.jsonl` and `chat.jsonl` of an export are written but never read back) | **fixed** 2026-11-25 (batch 4 of the bug eater, `batch-4`) |  | 2026-11-25 |
| PROC-38 | P3 | Process / tests | `test_another_window_is_answered_quickly_while_a_password_is_hashed` assumed that hashing takes more than 0.15 s: on the CI runners it took 0.12 s and the test failed on all three systems | **fixed** 2026-11-21 (the test measures this machine and takes as many passes as it needs; size 3) |  | 2026-11-21 |
| PROC-39 | P2 | Process / e2e | The test server's output went to a pipe nobody read (`tests/e2e/live.py`); after about 64 KiB the server blocked on its next write and the whole event loop stood still, so page loads timed out (three `test_viewer` scenarios failed in a full run of `tests/e2e/specs` and passed alone) | **fixed** 2026-11-19 on branch `e2-document-sec` (the output goes to `server.log`; `test_greeting.py` and `test_computes_grid.py` still use a pipe but stop their servers within a minute) |  | 2026-11-19 |
| PROC-40 | P2 | Process / E2E | Four spec files (51 scenarios) run nowhere: no step code binds them and no scenario names a unit or e2e test (`names`, `requirements`, `objects-in-composes`, `pictures-in-files`) | **fixed** 2026-11-25 (batch 2 of the bug eater, `batch-2`): every approved spec file is bound; the six scenarios of `requirements.feature` still skip until their steps have code | 2026-11-20 | 2026-11-25 |
| PROC-41 | P3 | Process / E2E | `test_computes_grid.py` stopped its launcher but not the server the launcher had started, which lived on after the run | **fixed** 2026-11-21 (the whole process group is stopped; size 3) | 2026-11-21 | 2026-11-21 |
| PROC-42 | P2 | Process / CI | The CI step "Server settings ▸ Fonts" did not give `e2e:admin-fonts` the setup code that SEC-12 made necessary: it would have been the next red step | **fixed** 2026-11-21 (the step reads the code from the state folder; size 2) | 2026-11-21 | 2026-11-21 |
| PROC-43 | P2 | Process / E2E | The job "End to end (Chromium)" was red from 2026-11-17: each first failure hid the next, and four lines of `objects.cjs` were stale (proportions of a free rectangle, the name of a table's menu, "Edit text" for a picture in creates, a race on the history entry of Delete) | **fixed** 2026-11-21 (the script follows the contract; it ran six times in a row; size 2) | 2026-11-21 | 2026-11-21 |
| PROC-44 | P3 | Process / CI | Two timing flakes on shared runners: `test_the_anchor_is_shown_when_the_object_is_selected` (setup clicked before the layout settled; fixed with `settled_box`) and `test_calculating_a_long_chain_is_linear` (one run 44x instead of ~10x, green on rerun; **open**, the retry in the test is too thin) | anchor spec **fixed** 2026-11-21; perf test **open** (size 3) | 2026-11-21 | |
| PROC-45 | P2 | Process / CI | The Linux client's end-to-end test still looked for `[data-block]` after the paragraph rename of E1.18 made it `data-paragraph`, so the job "Linux client" was red on `main` | **fixed** 2026-11-22 (size 3) | 2026-11-22 | 2026-11-22 |
| PROC-46 | P3 | Process / E2E | `./run-e2e.sh --list`, its help and `running.md` said the step code was not built ("11 of 97") | **fixed** 2026-11-22 (`e2e-guard`) | 2026-11-21 | 2026-11-22 |
| PROC-47 | P2 | Process / CI | Firefox never runs in CI, though 20 scenarios are tagged `@firefox` | open (recommendation 3 of the tester review, held back) | 2026-11-21 |  |
| PROC-48 | P3 | Process / E2E | Without the browser, the spec scenarios failed instead of skipping with a reason | **fixed** 2026-11-22 (`e2e-guard`) | 2026-11-21 | 2026-11-22 |
| PROC-49 | P2 | Process / CI | The Penpot generator on `main` made the Python jobs red: its `package-lock.json` was neither audited nor watched by dependabot, and `tools/transplant.py` failed ruff | **fixed** 2026-11-22 (size 3) | 2026-11-22 | 2026-11-22 |
| PROC-50 | P2 | Process / E2E | `./run-e2e.sh regression` ran 27 browser scripts, CI 30: `objects.cjs` and the two client windows ran only in CI | **fixed** 2026-11-22 (D1452, `e2e-guard`) | 2026-11-21 | 2026-11-22 |
| PROC-51 | P2 | Process / E2E | Every full local regression stopped after the shared servers with "port 8766 is in use" (TIME_WAIT, no `SO_REUSEADDR` in the runner's probe) | **fixed** 2026-11-22 (`e2e-guard`) | 2026-11-22 | 2026-11-22 |
| PROC-52 | P2 | Process / E2E | When the specs fail, the runner (and so CI) does not say which test: `pytest -rs` leaves failures out of the summary, and the last 20 lines it prints are skipped scenarios | **fixed** 2026-11-23 (`e2e-guard`) | 2026-11-23 | 2026-11-23 |
| PROC-57 | P2 | Process / CI | The Windows install test let the launcher fail: its window step was advisory as a whole, so CODE-93 had a green CI | **fixed** 2026-11-23 on `win-installer-fix` (D747) | 2026-11-23 | 2026-11-23 |
| PROC-58 | P2 | Process / CI | The Windows install test failed at *Uninstall, standard* on both images: the window step left the core's node running, which held the installation's files | **fixed** 2026-11-24 on `win-installer-fix` | 2026-11-24 | 2026-11-24 |
| PROC-55 | P2 | Process / E2E | A spec could press Create before the page had listed the kinds of document, then waited 30 s for a recovery key that never came (flaky) | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) | 2026-11-24 |  |
| PROC-56 | P3 | Process / E2E | The examples of one scenario outline wrote one screenshot file, so the next example overwrote the picture of a failure | **fixed** 2026-11-25 (batch 1 of the bug eater, `batch-1`) | 2026-11-24 |  |
| PROC-59 | P3 | Process / CI | The scenarios tagged @firefox were never run in Firefox by CI | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`; batch 2's job had run nothing) | 2026-11-25 | 2026-11-25 |
| PROC-60 | P2 | Process / E2E | `wait_for_function` given an expression string breaks on the page's Content-Security-Policy once it has to poll; `Person.wait_until_open` uses it | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`) | 2026-11-25 | 2026-11-25 |
| PROC-61 | P3 | Process / CI | `test_calculating_a_long_chain_is_linear` failed on CI's Ubuntu runner (44x for a 10x chain, after its own second try) and passed on a rerun; here it measures 14x to 16x | **fixed** 2026-11-25 (batch 3 of the bug eater, `batch-3`) | 2026-11-25 | 2026-11-25 |
| PROC-62 | P3 | Process / CI | A test of the Neutralino client failed once on Windows CI and passed when the job was run again: "opens a PDF to print in the computer's viewer…" (`clients/neutralino/tests/files.test.ts`) | **fixed** 2026-11-25 (batch 4 of the bug eater, `batch-4`) | 2026-11-25 | 2026-11-25 |
| PROC-63 | P3 | Process / CI | `test_a_real_server_stops_by_itself_once_nobody_uses_it` timed out on Windows CI ("did not stop in 30 s"): the test read the server's output only after it had stopped, so a server that fills the pipe blocks on its own output | **fixed** 2026-11-25 (`test-quality`) | 2026-11-25 | 2026-11-25 |
| PROC-64 | P3 | Process / CI | The chain test of computes' performance fails now and then (reported from CI runs before the fix reached `main`) | **wontfix**: a duplicate of PROC-61, fixed on `batch-3` | 2026-11-25 | 2026-11-25 |
| PROC-65 | P3 | Process / CI | `test_the_check_names_the_libreoffice_it_ran_against` failed on CI (reported from runs before the fix reached `main`) | **wontfix**: the Windows stand-in of PROC-22, fixed the same day | 2026-11-25 | 2026-11-25 |
| PROC-66 | P2 | Process / CI | Tests wait by the clock: sleeps as synchronisation, stopwatch bounds near the measured time, a 0.2 s nap for background rendering; on a busy runner they fail a sound build | **fixed** 2026-11-25 (`test-quality`, D1660–D1662) | 2026-11-25 | 2026-11-25 |
| PROC-67 | P3 | Process / AI | A server's shutdown, or a switch of provider, waited for the read timeout (30 s) when Anthropic had sent its headers and then nothing | **fixed** 2026-11-25 (`test-quality`) | 2026-11-25 | 2026-11-25 |
| PROC-68 | P3 | Process / tests | "Must not break" (coding standards §2) had no form and no check: no test carried it | **fixed** 2026-11-25 (`test-quality`, D1663) | 2026-11-25 | 2026-11-25 |
| PROC-69 | P3 | Process / tests | The heavy-dispatch tests stepped the event loop by counted `sleep(0)`s: bound to how many `await`s the dispatcher has | **fixed** 2026-11-25 (`test-quality`) | 2026-11-25 | 2026-11-25 |
| PROC-80 | P2 | Process / CI | 243 of 430 `@core` scenarios never ran in Firefox, though the specs README says every `@core` one should: only the scenarios tagged `@firefox` were taken | fixed 2026-12-07 (closed in Taiga) | 2026-12-04 | 2026-12-04 |
| PROC-83 | P3 | Process / CI | The Chromium end-to-end job runs at its 45-minute limit: 39 to 44 minutes for the same tests, and one run was cancelled by the limit on a slow runner | **fixed** 2026-12-05 (the Chromium end-to-end job runs in two parts, `--only pytest` and `--skip pytest`; branch `proc-83-split-e2e`; on `main` 2026-12-05) | 2026-12-04 | 2026-12-05 |
| PROC-84 | P2 | Process / CI | The Firefox end-to-end job ran past its 60-minute limit and was cancelled once the object invariants of all three apps joined the specs | **fixed** 2026-12-06 on `invariants-test-lib` (two shards side by side, as for Chromium; size 1), waiting for the owner's acceptance | 2026-12-06 | 2026-12-06 |
| PROC-89 | P1 | Process / ci | main's CI was red for 23 of its last 40 runs: an unused type: ignore, four protocol methods vulture did not know, stale .mo files, a story citing decisions of an unmerged branch, creates-io under its floor, and two e2e tests pressing keys E5.31 moved | fixed 2026-12-07 | 2026-12-06 | 2026-12-07 |
| PROC-92 | P2 | Process / ci / process | The end-to-end jobs still ran past their limits in two shards each (Chromium 45+ and 31 minutes, Firefox 60+ and 28), and a cancelled job left no word of where the time went | fixed 2026-12-07 | 2026-12-06 | 2026-12-07 |
| DOC-01 | P2 | Docs | Decision numbers D70–D82 and D97–D99 are used twice for different decisions | fixed |  |  |
| DOC-02 | P3 | Docs | `start-client.sh` was renamed; the Linux README and the other launchers still named it | **fixed** 2026-11-13 |  | 2026-11-13 |
| DOC-03 | P3 | Docs | Current decisions that later ones contradict (D2, D44, D84, D115, D242); a stale row in `ranges.md`; stale lines in two notes | **fixed** 2026-11-17 (log audit: D44, D84, D115 superseded; D2, D242 noted) |  | 2026-11-17 |
| DOC-04 | P3 | Docs | `docs/versioning.md` said the protocol version is "now 1"; the code says 2 | **fixed** 2026-11-19, with a test that compares them |  | 2026-11-19 |
| DOC-05 | P3 | Docs | The docs build of the gate failed: Sphinx could not resolve `T` and `asset_store.Asset` in `AssetStore[T: Asset]` | **fixed** on `architecture-improvements` | 2026-11-21 | 2026-11-21 |
| WEB-02 | P3 | Website | Download buttons are `#` placeholders | **closed** 2026-11-25: the website is not in this repository |  |  |
| CODE-142 | P2 | Code / dependencies | `npm audit` in `web` reports new advisories: cross-spawn (critical, via eslint and nuxt devtools) and glob (moderate, via nitropack); the lockfile is unchanged | **wontfix**: a duplicate of SEC-32 | 2026-12-01 | 2026-12-01 |
| CODE-107 | P2 | computes I/O | In a kept xlsx, a formula Excel cannot say is written as its value, and no `formula` loss says so | **fixed** 2026-12-02 (`e3-17-office-formats`, E3.17, D1820–D1824) | 2026-11-25 | 2026-12-02 |
| CODE-109 | P3 | composes I/O | The patch of a kept odt reports losses (`style`, `removed-…`) that the server never passes on: they are not in the Export dialog | **fixed** 2026-12-02 (`e3-17-office-formats`, E3.17, D1820–D1824) | 2026-11-25 | 2026-12-02 |
| CODE-115 | P2 | composes / print | Print and PDF of a text drop the shapes and pictures made in the editor ("its outline is missing", "its picture is missing"), turned or not | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) | 2026-11-30 | 2026-12-02 |
| CODE-116 | P2 | composes / print | Print and PDF place the floating objects elsewhere than the editor does: objects that hang from different paragraphs share one gap | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) | 2026-11-30 | 2026-12-02 |
| CODE-117 | P2 | composes, computes / print | A container is never printed in a text or on a sheet, turned or not, and the preview says nothing about it | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) | 2026-11-30 | 2026-12-02 |
| CODE-118 | P3 | computes / print | Print and PDF of a sheet cut a turned object at the edge of its unturned frame | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) | 2026-11-30 | 2026-12-02 |
| CODE-119 | P2 | creates I/O | pptx: an object read upright because its turn cannot fit on the slide loses the file's turn when it is edited and the kept file is patched, with no loss | **fixed** 2026-12-02 (E10.32, `rotation-files`, D1720–D1725) | 2026-11-30 | 2026-12-02 |
| CODE-120 | P2 | composes I/O | odt: turning a file's frame that is placed from the paragraph or the page makes it jump in the kept file; a box turned back upright does not get its place back | **fixed** 2026-12-02 (E10.32, `rotation-files`, D1720–D1725) | 2026-11-30 | 2026-12-02 |
| CODE-121 | P3 | composes I/O | docx: a turn is not written into a kept drawing without `a:xfrm`, and a turned drawing is written with `effectExtent` 0, so Word wraps round the unturned frame | **fixed** 2026-12-02 (E10.32, `rotation-files`, D1720–D1725) | 2026-11-30 | 2026-12-02 |
| CODE-122 | P3 | computes I/O | ods: a turn alone puts a kept picture back at its cell's corner (xlsx keeps the file's offset) | **fixed** 2026-12-02 (E10.32, `rotation-files`, D1720–D1725) | 2026-11-30 | 2026-12-02 |
| CODE-123 | P3 | creates I/O | pptx: empty title or body placeholders, which are not read in, can count as a `turn` loss | **fixed** 2026-12-02 (E10.32, `rotation-files`, D1720–D1725) | 2026-11-30 | 2026-12-02 |
| CODE-124 | P3 | creates I/O | odp leaves out a turned object that sticks out of the slide (`off-slide-object`) where pptx nudges it in | **fixed** 2026-12-02 (E10.32, `rotation-files`, D1720–D1725) | 2026-11-30 | 2026-12-02 |
| CODE-125 | P3 | creates I/O | pptx: a flipped text box or shape comes in upright and unflipped, and no loss says so | **fixed** 2026-12-02 (E10.32, `rotation-files`, D1720–D1725) | 2026-11-30 | 2026-12-02 |
| CODE-126 | P3 | computes I/O | xlsx, ods: a turned chart comes in upright, and no loss says so | **fixed** 2026-12-02 (E10.32, `rotation-files`, D1720–D1725) | 2026-11-30 | 2026-12-02 |
| CODE-129 | P2 | composes / Page view | The Page view laid the text out on a Letter page whatever the document's page setup, so its lines broke differently from print | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) | 2026-11-30 | 2026-12-02 |
| CODE-130 | P3 | composes / print | Print hung an object at the top of its line, 3 pt above where the editor shows it (the top of its character's letters) | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) | 2026-11-30 | 2026-12-02 |
| CODE-131 | P2 | composes / wrap | An editor float's top margin pushed the lines before it down (D1068's second limit) | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) | 2026-11-30 | 2026-12-02 |
| CODE-132 | P2 | composes / print | A paragraph that an object pushes off a page was printed under the object, and the text never settled | **fixed** 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708) | 2026-11-30 | 2026-12-02 |
| CODE-134 | P2 | creates I/O | pptx: when an object's words change, the patch of the kept file also rewrites the words' look (font size), though the person did not change it | fixed 2026-12-07 (closed in Taiga) | 2026-11-30 | 2026-12-04 |
| CODE-138 | P2 | composes I/O | docx: importing drops the file's own paragraph styles (e.g. "Footer" in Segoe UI): their paragraphs become Body text and their fonts never reach Fonts… | fixed 2026-12-07 (closed in Taiga) | 2026-11-30 | 2026-12-04 |
| CODE-139 | P3 | Code / Performance | Add to server… (`add_font_to_server`) reloads the server's whole font catalogue on the request path, holding every open document's requests meanwhile | wontfix (rejected in Taiga, 2026-12-11) | 2026-11-30 | 2026-12-11 |
| CODE-145 | P2 | composes I/O | docx: editing one word of a paragraph in a kept file rewrites all its runs and drops their language (`w:lang`) and "don't check" (`w:noProof`) marks without reporting a loss; the odt path keeps them | fixed 2026-12-07 (closed in Taiga) | 2026-12-01 | 2026-12-04 |
| CODE-150 | P3 | composes / export | An export can be asked for before the words typed last are sent (`exportOffice` goes through `attempt`, not the typing queue), so the file may miss them | **fixed** 2026-12-02 (`e3-17-office-formats`, E3.17, D1820–D1824) | 2026-12-01 | 2026-12-02 |
| CODE-156 | P3 | core / objects | Undoing Bring to front after a colleague added an object to the slide put it one place off, and after a colleague removed one was refused | **fixed** 2026-12-02 on `e10-1-order-and-groups`, waiting for the owner's acceptance | 2026-12-02 | 2026-12-02 |
| CODE-157 | P3 | server / objects | `move_objects` moved members of a group without refitting the group | **fixed** 2026-12-02 on `e10-1-order-and-groups`, waiting for the owner's acceptance | 2026-12-02 | 2026-12-02 |
| SEC-32 | P2 | Security / supply chain | `npm audit` fails the gate for the web: cross-spawn (critical, GHSA-ghv9-86vm-4v8m) through eslint and nuxt's devtools, glob (moderate, GHSA-qxr8-q827-836c) through nitropack | **fixed** 2026-12-01 | 2026-12-01 | 2026-12-01 |
| SEC-33 | P2 | Security / supply chain | `npm audit` fails the gate on `main`: ws (high, GHSA-37g9-w4hg-h9qr) in `web` and `clients/neutralino`, minimatch (moderate, GHSA-c859-jr93-m5j4) through TypeDoc in `layout`, then terser (moderate) in `web` | **fixed** 2026-12-01 (ws 8.23.1, terser 5.51.4; minimatch allowed, not reachable) | 2026-12-01 | 2026-12-01 |
| SEC-34 | P2 | Security / dependencies | `npm audit` of the web app fails on many advisories of `tar` (high and moderate), so the debt gate is red on `main` | **fixed** 2026-12-02 (`e3-17-office-formats`, E3.17, D1820–D1824) | 2026-12-02 | 2026-12-02 |
| SEC-40 | P3 | Security / privacy / security / server | With the list of documents switched off, someone who may not make documents can find out whether a name is taken: a hello with an upload says "is here already" before credentials | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| SEC-42 | P2 | Security / containers / security | A sealed document's rendered containers lie unencrypted in the server's render cache | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| CODE-148 | P2 | fonts | A Microsoft font kept in a document can be added to the server (Add font… ▸ Add to <server>, Add to server… on a Kept row, Server settings ▸ Fonts ▸ Add fonts…) | **fixed** 2026-12-02 (`font-sources`, E3.13 slice d, D1806; accepted by the owner) | 2026-12-01 | 2026-12-02 |
| CODE-159 | P3 | Code / import | A reader error that cannot be pickled (lxml's `XMLSyntaxError`) comes back from the worker pool as a `TypeError`, so the log names the wrong error | fixed 2026-12-11 (closed in Taiga) | 2026-12-04 | 2026-12-11 |
| CODE-161 | P3 | Code / creates | Undoing a slide's layout change did not give an object that had taken a placeholder's place its own place back | **fixed** 2026-11-23 on `e10-4-templates-and-layouts` | 2026-11-23 | 2026-11-23 |
| CODE-162 | P3 | Code / creates | A layout's id could not be named as a part to redact; only the whole document redacted the words on layouts | **fixed** 2026-11-23 on `e10-4-templates-and-layouts` | 2026-11-23 | 2026-11-23 |
| CODE-166 | P2 | Code / creates i / o | pptx: an object added to or removed from an imported pptx makes the export write the file anew instead of patching the kept file, so whatever claudia does not show is lost (the odp patch adds them) | fixed 2026-12-07 (closed in Taiga) | 2026-12-04 | 2026-12-07 |
| CODE-175 | P2 | Code / composes i / import | A Word file's paragraph formatting of its own (centred, indented, spacing, right to left) is dropped on import without a loss being reported | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| CODE-176 | P2 | Code / computes i / export / print | A sheet's print setup (orientation, scale, repeated rows, gridlines) is never written to xlsx or ods, and the export does not say so | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |
| CODE-177 | P2 | Code / collaboration / server | Deleting a document a colleague has open only sends an event: the server keeps the colleague connected, and a commit already on its way can write the deleted document back to disk | fixed 2026-12-07 (closed in Taiga) | 2026-12-06 | 2026-12-07 |

---

## Security

### SEC-01 · DNS rebinding defeats the Origin check · P1 · fixed
Fixed in claudia-server 0.6.0: `HostGuard` (`hosts.py`) as the outermost ASGI layer, a Host allow-list, 403 / close
4403, `--allow-host`. Verified at `54d1245`: `app.py` adds `HostGuard` last so it sees a request first, and
`test_server_hosts.py` covers it. Details: `notes/e3-server-and-security.md`.

### SEC-02 · Anyone who reaches the server can create unlimited documents · P2 · fixed
Fixed in 0.6.0: `--max-documents` (1000), `--max-waiting` (256), `--max-waiting-per-address` (64), optional access
secret. Verified at `54d1245`: `_Waiting` in `app.py`, `hub.ensure_room()`, `Gateway.accepts_secret`.

### SEC-03 · Password hashing runs on the event loop · P2 · fixed
Verified at `54d1245`: `Gateway._verify` runs `directory.verify` through `asyncio.to_thread` behind a
`max_hashing` semaphore. Note the interaction found while building the container: OpenSSL's multi-lane Argon2id is
serialised by a process-wide lock, so the effective concurrency is 1 at the default parameters. That is a throughput
limit (2.5–5 logins per second), not a correctness problem, and it is the reason the KDF calibration question matters.

### SEC-04 · Answer time reveals whether a document exists · P2 · fixed
Verified at `54d1245`: `Gateway._admit` runs the same `_verify` on the not-found path before refusing. The guarding
test is a timing comparison and is known to be flaky on a loaded machine; see PROC note in CODE-01.

### SEC-05 · Redaction leaves the content in the journal and in packed blocks · P2 · fixed 2026-11-16
**Evidence (read, `54d1245`).** `claudia_container.container` has no `redact`. The journal is append-only and packing
writes blocks; neither rewrites history to remove a redacted command. The kernel's `Document.redact` changes the live
state and the log it replays, but the bytes stay in the file.
**Why it matters.** Redaction is a stated product promise (D21, E1.8 "done (draft)") and the container is now the real
store, so this is no longer only about a demo journal. Not reachable on the wire today (no `redact` method), so P2; it
becomes P1 the day redaction is exposed or the website's privacy claim is kept.
**Fix.** The atomic rewrite named in the E2 design: on redaction rewrite the affected blocks and the journal (temp
file, fsync, rename, directory fsync), drop the snapshot, rebuild. Also state plainly in the help text that copies and
backups made earlier keep the content.
**Acceptance.** After `redact`, a byte scan of every file under the document folder finds none of the redacted text.
**Fixed (2026-11-16, branch `redaction`, D725).** `Document.redact` calls `DocumentStore.rewrite(log, chat)` instead of
appending a `replace` record. The sealed store seals the blocks anew from the redacted history and chat alone, drops the
snapshot and replaces the journal (`claudia_container.rewrite_journal`, same crash order as packing); a redacted import
also loses its kept original (`forget_original`). The plain journal store writes its journal anew, all at once. Tests
open every block, the snapshot and every journal record with the keys and find nothing of the redacted content, also
after a crash between the file and the journal (`packages/claudia-container/tests/test_rewriting.py`,
`packages/claudia-server/tests/test_server_redaction_stores.py`). Still true and now said in D725: copies and backups
made earlier keep the content, and what a disk keeps of overwritten sectors is outside Claudia's reach.

### SEC-06 · The server's self-signed certificate is a CA with no name constraints · P2 · fixed
**Evidence (read, `54d1245`).** `certs.py` line 100: `BasicConstraints(ca=True, path_length=0)`, critical, with
`key_cert_sign=True`. The private key sits on the server's disk.
**Why it matters.** If a person installs it into the system trust store (which "trust this certificate" instructions
invite), whoever steals the key file can sign certificates for *any* site for that person.
**Fix.** Prefer `ca=False` plus partial-chain verification in the clients that pin a certificate (since D700 the Linux
shell's `trust.py`; `claudia_client` is gone), or add a critical
`NameConstraints` extension limited to the certificate's own names.
**Acceptance.** The client still connects with fingerprint pinning; `openssl verify` of a certificate for another name
signed by the same key fails.

### SEC-07 · Plain-text passwords on non-loopback addresses · P2 · fixed
Verified at `54d1245`: `--no-tls` with a non-loopback `--host` raises `UsageError` unless `--behind-proxy`.

### SEC-08 · Dependency audits are not run by the gate or CI · P3 · fixed 2026-11-17
**Update 2026-11-11.** The npm half is done: `scripts/check_npm_audit.py` is a step of the gate (so also of CI, on every
push and weekly) and audits every `package-lock.json`, development tools included, failing on moderate or worse; the
allow-list is `[[tool.claudia.npm-audit-allow]]` in `pyproject.toml` (empty; a reason is required, an unneeded entry
fails). The findings that had piled up were fixed first (`implementation-notes/implementation-notes-npm-audit-2026-11-11.md`).
Open: the same for the Python dependencies (`pip-audit` or `uv pip audit` against `uv.lock`).
**Evidence (read, `54d1245`).** `scripts/check_debt.py` runs ruff, mypy, vulture, pytest, Sphinx, perf guards and the
web checks. It runs no `npm audit`, no `pip-audit`. `.github/workflows/ci.yml` adds none either.
**Fix.** Add `npm audit --omit=dev` and `pip-audit` (or `uv pip audit`) to the gate, with an allow-list that needs a
written reason per entry.
**Acceptance.** The gate fails on a new high or critical advisory.
**Re-checked 2026-11-20 at `f34365f`.** Both audits run: `scripts/check_npm_audit.py` in the gate and CI, `pip-audit` as
its own CI job.

### SEC-10 · The AI's method allow-list is enforced in the model parser, not at dispatch · P2 · fixed 2026-11-06
**Evidence (measured, `54d1245`), before the fix.**
- `apps.MODEL_METHODS` is `{"computes": ("set_cells", "add_sheet", "structure")}`. It decides which `ToolSpec`s are
  *described to the model in the prompt*.
- `claudia_ai.agent.Agent._take_calls` drops a request whose name is not in that set. This is a filter on the model's
  generated text, inside the AI library.
- `Assistant._call` (`assistant.py`) calls `hosted.methods.dispatch(context, method, params)` with **no allow-list**. A
  check for `MODEL_METHODS` in its source: absent.
- `protocol.py` contains **zero** `account.system` checks. The generic write method `apply` decodes any command and
  executes it as the calling account.
- `composes.py` has two `account.system` checks (`_people_only` guards `replace_text` and `set_style`; `suggest` is
  assistant-only) — but `apply` is inherited from `core_methods` and bypasses both.
- Write methods reachable at dispatch that the model is never offered: core `apply`, `chat`, `lock`, `redo`,
  `save_checkpoint`, `undo`, `unlock`; composes adds `replace_text`, `set_style`, `accept_suggestion`, and the style
  methods. `MODEL_METHODS` has no entry for composes at all, so a composes assistant is offered nothing — and is
  stopped only because `Agent` finds an empty allowed set.
**Why it matters.** Two product rules depend on this boundary: D63 ("edits by the AI are suggestions; people write")
and E7.6 ("a guarantee that the AI cannot add functions"). Both were enforced by a regex-extracted JSON block filtered
against a name set in a client library, not by the server's authorisation layer where the account is known. Nothing
was remotely exploitable, since every engine in the tree is trusted in-process code, but it becomes serious at two
named milestones — E7.5, which puts document content into the prompt (prompt injection from a cell then chooses method
names), and E3.6/D8, which moves the engine to another machine behind a socket.
**Fix, applied in claudia-server 0.9.0.** `Account.allowed_methods` (`auth.py`): the write methods an account may
call, `None` for an ordinary person. `MethodTable.dispatch` (`protocol.py`) refuses a write method outside it with
`forbidden`, before the method runs — the one place every path goes through: `Assistant._call`, the wire, and any
future remote AI connection. `protocol._apply` separately refuses `account.system` unconditionally, so `apply` cannot
be used as a tunnel around an app's own wrapper checks whatever the allow-list says. `Assistant(allowed_methods=...)`
passes the set on when its account is made; `apps.stand_in_assistant_for` and `apps.model_assistant_for` both set it
from `apps.MODEL_METHODS`, so the scripted stand-in is held to the same guarantee as a real model. `MODEL_METHODS`
gained a `"composes"` entry (`("suggest",)`). `Agent._take_calls` is unchanged: it stays a friendly early message to
the model, not the thing the guarantee rests on.
**Verification.** `test_server_protocol.py` (the mechanism directly: a restricted account may call what is in its
list and nothing else, reading is unaffected, `apply` refuses `account.system` even when `apply` is itself allowed);
`test_server_assistant.py` (end to end, with a rogue engine: `apply`, `chat`, `undo` and `save_checkpoint` are all
refused and change nothing; a composes assistant may `suggest` and nothing else); `test_server_auth.py` and
`test_server_standin_text.py` updated for the new, explicit allow-lists. Full suite green; `uv run python
scripts/check_debt.py --fast` clean (ruff, mypy, vulture, docs, tests) except a pre-existing, unrelated `mypy` failure
in the Linux client (`clients/linux/tests/test_manifest.py`, a `Submenu` union-attr error) — not touched by this fix
and not re-checked here. Not yet re-verified against a commit hash: this round's patch has not been merged.

### SEC-11 · No per-address back-off on failed logins · P3 · fixed 2026-11-19
**Fixed (D1266, D1276).** `LoginThrottle` before any hashing, at the document's `hello`, the recovery and the administrator's sign-in; code 4429 / 429 with `retry_after`; the web app counts down. In memory by decision (D1276): a restart forgets it.

**Evidence (read).** `_Waiting` bounds how many connections wait to be let in, but nothing slows a patient guesser who
logs in once, fails, disconnects and repeats. Named as the remaining part of E2.7 in the security-fix notes.
**Fix.** Per-address and per-(document, name) back-off with a cap, on top of the hashing semaphore.

---
**Re-checked 2026-11-12:** still no back-off, and the new administrator sign-in (`POST /api/admin/login`) has none
either; with SEC-12 fixed it becomes the way in, so it needs the same per-address back-off as documents.
**Re-checked 2026-11-20 at `f34365f`.** `e2-document-sec` was merged into `main` on 2026-11-20 (`1d8415a`);
`login_throttle.py` guards the document logins and `admin_api.py` `login` the admin sign-in (429 with `Retry-After`).

### SEC-12 · Anyone who reaches an exposed server with no administrator can become its administrator · P1 · fixed 2026-11-20
**Evidence (measured, `7e619a2`).** `admin_api.py` `setup` needs nothing but a name and a password while
`len(context.admins) == 0`. A server bound beyond loopback (`exposed`: every Docker container, the Scaleway demo) asks
for its first administrator, and the first anonymous visitor wins. Reproduced with
`CLAUDIA_ACCESS_SECRET=… python -m claudia_server --host 0.0.0.0 --no-tls --behind-proxy`: `POST /api/admin/setup`
answered 200 with a session; the access secret is not asked for. As that administrator one can then remove the
access secret (`PUT /settings/access-secret` `null` replaces even the one from the environment), point the AI at any
folder on the machine (`PUT /settings/ai`) and name any executable as `xelatex` (SEC-16). On a platform without a
persistent `/data/state` (the serverless demo) the window opens again on every cold start.
**Fix (not built: recommendation, agreed 2026-11-12).** The usual bootstrap: at start, an exposed server with no
administrator makes a one-time setup code, prints it in its banner and log only (never over HTTP), and `setup`
requires it (constant-time compare; the code dies with the first administrator or at restart). When an access secret
is set, `setup` also requires it. `FirstAdminSetup.vue` gets one field, "Setup code (printed in the server's log)",
mock-up first. Optional: `--admin NAME` / `CLAUDIA_ADMIN_PASSWORD_FILE` to make the first administrator at start, for
deployments. Until then: on the demo, sign up the administrator right after every deploy, or block `/api/admin/` at
the proxy.
**Acceptance.** `test_admin_api`: on an exposed server `setup` without the code → 403, with a wrong code → 403 and the
same time as a right one, with the code → 200 once; with an access secret, the code alone → 403. The banner test shows
the code exactly once.
**Agreed 2026-11-20 (D1370–D1376), replacing the recommendation above:** every server asks for the code, loopback
included (the desktop apps hand it over); the code alone is enough, also with an access secret; a server behind a proxy
counts as exposed; `--reset-administrators` and `--admin` with a password file are in scope. Branch `sec-12-setup-code`;
scenarios in `specs/server/administrators.feature`.
**Fixed 2026-11-20** on `sec-12-setup-code`: `setup_code.py`, `admin_start.py`, the admin API and `cli.py`; the setup
page, the sign-in and Access & documents; `welcome.setup_code` in both desktop apps. 18 scenarios of
`administrators.feature` pass in Chromium, the other 6 are checked by the unit tests they name. Implementation note:
`implementation-notes/sec-12-setup-code.md`.

### SEC-13 · The web app is served without security headers · P2 · fixed 2026-11-12
**Evidence (measured).** `curl -I /` on a server with `--web`: only `cache-control`, `etag`, `content-type`. No
`Content-Security-Policy`, no `frame-ancestors`/`X-Frame-Options`, no `X-Content-Type-Options`, no `Referrer-Policy`.
Any site can frame a document page or the server settings (click-jacking); nothing limits where a script may come from.
**Fix.** In `SinglePageApp` (and the landing page): `Content-Security-Policy: default-src 'self'; connect-src 'self'
ws: wss:; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none';
object-src 'none'`, plus `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`. Check Plotly and the
typeset images against it in the browser scripts (Firefox and Chromium) before tightening further.
**Acceptance.** A server test asserts the headers on `/`, an asset and `/admin`; the web e2e scripts pass with them.
**Fixed 2026-11-12** in `claudia_server/security_headers.py`, an ASGI layer inside `HostGuard`: the policy above with
`script-src 'self'` plus the SHA-256 of the start page's two inline scripts (Nuxt's import map and runtime config,
read from the build's `*.html` at start, so no `'unsafe-inline'` for scripts), `connect-src` naming the request's own
host for `ws:`/`wss:`, `worker-src 'self' blob:`, `form-action 'self'`, and `frame-ancestors 'self'
http://127.0.0.1:* http://localhost:*` instead of `'none'`, because the Windows and macOS clients show the web app
in a frame of their local shell page (D251); `X-Frame-Options` is left out, as it cannot name two origins. Plus
`Permissions-Policy: camera=(), microphone=(), geolocation=()`. `/api/swagger` keeps only the framing rule while it
loads from a CDN (SEC-14). Tests: `test_server_security_headers.py`. Checked in Chrome for Testing 153: the seven
browser scripts, the Windows and macOS shell windows (the frame), a Plotly chart and the settings page run with no
CSP report, and an injected inline script is refused; the Linux client's end-to-end test (WebKitGTK 6.0) passes
with it. Not yet checked in Firefox.

### SEC-14 · `/api/swagger` loads from a CDN · P3 · fixed
**Evidence (measured).** FastAPI's default page pulls `swagger-ui-bundle.js` and its CSS from `cdn.jsdelivr.net`, so
opening it tells a third party about the server and runs a script from there, against the privacy promise. It is
linked from the landing page and public on every server.
**Fix.** `docs_url=None` by default (`--api-docs` turns it on), or serve the Swagger assets from the package.

### SEC-15 · Office import reads every part whole and parses some XML with defaults · P2 · fixed 2026-11-17
**Evidence (read).** `claudia_opc_io.read_parts` and the odf readers `zf.read()` every member with no limit on
uncompressed size or member count: a few-MB zip bomb exhausts the server's memory. Most ODF parsing uses
`XMLParser(resolve_entities=False, no_network=True)`, but `odt.py:235` (styles), `xlsx.py` (since 2026-11-13 the
xlsx reader uses a hardened parser, D370; its zip is still read whole) and
`odf_io/package.py:70` use lxml's defaults (lxml 6 resolves internal entities). Import is not on the wire yet (only
export is), which is why this is P2; it becomes P1 the day the import UI (E2.9, E6.9, E9.5, E10.3) sends a file.
**Fix.** One `safe_parts(data, max_members, max_total, max_ratio)` in `claudia-opc-io` that checks `ZipInfo.file_size`
and the ratio before reading, used by every reader; one module-level hardened `XMLParser` used everywhere.
**Acceptance.** A zip of one 2 GB part of zeros (~2 MB on disk) is refused with a sentence before 50 MB of memory are
used; an entity-expansion document is refused or read without expansion, in each of the six readers.
**Fixed 2026-11-17 (stabilisation round).** `claudia_opc_io.check_package` judges the zip directory (member count, part,
total, ratio) before anything is unpacked; `read_parts` and the server's `formats.import_state` call it, so a bomb is
refused for every format. `claudia_opc_io.parse_xml` is the one hardened parser (no entities, no network, no DTD) used
by the docx, odt, xlsx, pptx and odf readers. Tests: `test_limits.py`, `test_xml.py`, `test_server_formats.py`.
The xlsx reader's openpyxl parser was probed: it is already safe, so no extra dependency was added.

### SEC-17 · A viewer's connection receives the whole history and chat · P2 · fixed 2026-11-19 (found 2026-11-05)
**Fixed (D1261).** `claudia_server.audience` classifies every pushed event; a viewer is sent content only, her `command`/`branch` events are reduced, her `welcome` has no history parts; `reads=` on every method refuses a viewer the history and the chat (`forbidden`). Tests: `test_server_audience.py`, the golden `tests/method_reads.json`, the updated hub tests. One part is not done: the authorship of the content, SEC-22.

**Evidence (read, `7e619a2`).** The container gives a viewer no key to history and chat blocks (E2.4), but the live
session ignores roles: `HostedDocument._audience` (`hub.py`) filters events by author, recipient and sender only, and
the `log` and `chat_log` methods (`protocol.py`) answer any account. The 2026-11-05 review described this but it never
got a number, so it was never picked up. **Fix.** In `_audience`, history-bearing events and chat go to editors and
owners only; `log`/`chat_log` refuse a viewer with `forbidden`; the web panel shows a viewer "History and chat are
for the document's editors". Decide first whether a viewer may at least see the *document's* public chat (product
call, not a security one). **Acceptance.** Server tests: a viewer's connection receives no `log`/`chat` event and is
refused `log` and `chat_log`; an editor's is unchanged.
**Re-checked 2026-11-20 at `f34365f`.** Merged into `main` with `e2-document-sec` on 2026-11-20. What a viewer still
receives is SEC-22.

## Performance

### PERF-01 · `cells` window cost grows with the whole sheet · P2 · verified open (re-measured)
**Evidence (measured, `54d1245`).** `claudia_server/computes.py` `_cells` line 82 is
`sorted((r, c) for r, c in found.cells if …)`: it scans every cell of the sheet and sorts the matches. Measured on this
machine for one 64×16 window:

| cells in the sheet | window | growth vs 1k |
|---|---|---|
| 1,000 | 0.12 ms | ×1 |
| 10,000 | 0.57 ms | ×5 |
| 100,000 | 3.64 ms | ×30 |
| 500,000 | 21.08 ms | ×172 |

Linear in the size of the sheet, not in the size of the window. The grid asks for such a window on every scroll, and
`Connection.handle` runs synchronously on the event loop, so the whole server pauses for it.
**Fix.** Keep an index per sheet (rows → sorted columns) in `claudia-computes`, maintained by the commands; or cache
chunks per revision.
**Acceptance.** A guard in `scripts/check_debt.py`: window cost at 500k cells ≤ 2 ms and within 2× of the cost at 10k.

**Re-checked 2026-11-12 (`7e619a2`): fixed.** `Sheet.cells_in` keeps a row → sorted-columns index; one 64×16 window
costs 0.11 ms at 10k cells and 0.06 ms at 500k (was 21 ms). Guarded in `test_index_performance.py`.

### PERF-03 · `users.json` rewritten in full on every user added · P3 · superseded
The sealed container replaced `FileDirectory` for `--dir`; people live in `people.bin` inside the document. Keep the
item only for `--plain-dir`, which is the legacy store.

### PERF-04 · `GET /api/docs` scans the disk on every request · P3 · fixed
The server keeps a listing cache built from the manifests (E2 slice 3).

### PERF-05 · `sheets` recomputes the extent by scanning every cell · P2 · new, verified open
**Evidence (measured, `54d1245`).** `computes.py` `_extent` runs two `max()` passes over `sheet.cells` for every sheet,
and `_sheets` calls it for each. Measured: 0.06 ms at 1k cells, 6.14 ms at 100k, **37.97 ms at 500k** — worse than
PERF-01 and on the same event loop. The client calls `sheets` on open and after structure changes.
**Fix.** Maintain the extent incrementally in `Sheet` as cells are set and cleared (it already tracks a version per
column), or cache it per revision.
**Acceptance.** A guard: `sheets` on a 500k-cell workbook costs ≤ 2 ms.

**Re-checked 2026-11-12: fixed.** `Sheet.extent()` is amortized O(1) (`_rows_live`/`_cols_live`); 0.001 ms at 500k
cells.

## UX and UI

### UX-01 · Menus cannot be operated with the keyboard · P2 · verified open
**Evidence (read, `54d1245`).** `web/app/components/MenuBar.vue` still carries `role="menu"` and `role="menuitem"` but
has no `aria-haspopup`, no `aria-expanded`, no `aria-controls`, no arrow-key handling and no focus movement into the
open menu. The only keyboard listener is a global Escape. The ARIA roles promise arrow-key behaviour that does not
exist, which is worse for a screen-reader user than plain buttons would be.
**Fix.** Implement the ARIA menu-button / menubar pattern: `aria-haspopup`, `aria-expanded`, `aria-controls`; focus to
the first item on open; Up/Down/Left/Right/Home/End/typeahead; Escape closes and restores focus; Alt or F10 reaches the
bar.
**Acceptance.** A browser test opens File, moves with arrows, activates an item, and ends with focus back on the grid.

**Re-checked 2026-11-12: fixed (read).** `MenuBar.vue` now has `aria-haspopup`/`aria-expanded` and arrow-key
handling (commit 47519fa). Not yet tried with Orca or NVDA.

### UX-02 · The grid has no accessible structure · P2 · fixed on `bitv`, awaiting commit
**Evidence (read, `54d1245`).** `SheetGrid.vue` has exactly two ARIA attributes: `role="grid"` and
`aria-label="table"` (plus `aria-label="editing cell"` on the editor). No `role="row"`, no `role="gridcell"`, no
`aria-rowcount`/`aria-colcount`, no `aria-rowindex`/`aria-colindex`, no `aria-activedescendant`, no `aria-selected`. A
screen reader cannot say what is in a cell or where it is.
**Why it matters.** D69 names public administration and schools as audiences. In the EU those buyers usually have to
meet WCAG 2.1 AA through EN 301 549 (in Germany BITV 2.0). This is the single biggest gap against that bar, and the
grid is the product.
**Fix.** For the virtualised grid: `aria-rowcount`/`aria-colcount` for the whole sheet, `aria-rowindex`/`aria-colindex`
on rendered rows and cells, `role=row`/`gridcell`/`columnheader`/`rowheader`, `aria-activedescendant` for the active
cell, and a live region for values changed by other people.
**Acceptance.** axe in the browser run passes on the workspace page; an NVDA/Orca script joins the release checklist
(E5.10).

**Re-checked 2026-11-12: still open.** `SheetGrid.vue` has `role="grid"` and still no `row`/`gridcell`,
`aria-rowindex`/`aria-colindex` or `aria-activedescendant`. The grid is the one part of computes a screen-reader user
cannot work with; E5.10 (accessibility baseline) is `todo`.

**Fixed on `bitv` (2026-11-13).** `SheetGrid.vue` now says what it is: `aria-rowcount` 10001 and `aria-colcount` 703 (the
sheet and its header row and column), `aria-multiselectable`, a name that includes the sheet; the column letters are a
`row` of `columnheader`s (row 1); every drawn row is a `row` with `aria-rowindex`, a `rowheader` and its `gridcell`s with
`aria-colindex` and `aria-selected`. Focus stays on the grid and `aria-activedescendant` names the active cell, which is
always drawn, empty or not; its name is "B2, 9600, formula", "B3, error #DIV/0!: …", "B5, empty", with alternatives,
outcomes and the part in a followed computation said in words (`lib/grid-a11y.ts`, tested first). A range, a whole
row or column and a selected object are said once the selection settles, in a polite live region next to the grid
(`Workspace.vue`). The header and row-number layers keep their look by z-order instead of by clipping containers.
**Test:** `web/tests/grid-a11y.test.ts` (words), `web/e2e/grid-a11y.cjs` (structure, the active cell's name through
Home/arrows, the range announcement, and axe-core 4.14 over the whole computes page against WCAG 2.0/2.1/2.2 A and AA:
no violations). Found and fixed on the way, outside the grid: the sheet tab list contained the "new sheet" button
(`aria-required-children`), the Draw button's name did not contain its visible text (2.5.3), and two texts fell below 4.5:1
(the history panel's times on the dark panel, 45% to 62%; the revision label's 80% opacity).
**Not done / not known.** No screen reader (NVDA, JAWS, Orca, VoiceOver) was run, so how they read the row wrappers and
`aria-activedescendant` is unverified, and axe lists items for a person to judge (four contrast checks on overlays, three
names). Whole rows and columns are announced, not marked cell by cell (only the drawn cells carry `aria-selected`). The
other apps are not grids. Another person's or the `ai`'s changes to cells are not announced (the original fix asked for
that): a separate story.

### UX-03 · Dialogs do not manage focus · P2 · verified open
**Evidence (read, `54d1245`).** `Modal.vue` is a plain element with a global `keydown` listener for Escape. No
`<dialog>`, no `showModal()`, no focus trap, no `inert` on the background, no focus restored to the opener. Every
dialog in the app uses it (Share, Prompt, Help, Styles, Recovery key).
**Fix.** Use native `<dialog>` with `showModal()`, which gives the trap, the inert background and Escape for free;
move focus to the first field; restore focus to the opening control on close.
**Acceptance.** After open, `document.activeElement` is inside the dialog; Tab cycles inside it; after close focus is
on the control that opened it.

**Re-checked 2026-11-12: fixed.** `Modal.vue` is a native `<dialog>` opened with `showModal()` (focus trap, inert
background, Escape).

### UX-04 · Text and border colours fail WCAG contrast · P2 · verified open (re-measured)
**Evidence (measured from `web/app/assets/tokens.css` at `54d1245`.)** Ratios computed by the WCAG 2.1 formula, with
`color-mix(… transparent)` treated as alpha compositing over the stated background:

| Pair | Ratio | Needs | |
|---|---|---|---|
| `--muted` (ink 58%) on `--surface` white | 4.18:1 | 4.5 | fail |
| `--muted` on `--paper` | 4.05:1 | 4.5 | fail |
| `--muted` on `--mist` | 3.85:1 | 4.5 | fail |
| `--rose` as error text on white | 4.17:1 | 4.5 | fail |
| `--teal` as text on white | 3.90:1 | 4.5 | fail |
| `--apricot` as text on white | 2.11:1 | 4.5 | fail |
| `--line` (ink 14%) as a field border on white | 1.33:1 | 3.0 | fail |
| `--line` on paper | 1.32:1 | 3.0 | fail |
| `--ink` body text on paper | 15.14:1 | 4.5 | pass |
| white on `--iris` | 6.46:1 | 4.5 | pass |
| `--iris` text on paper | 5.84:1 | 4.5 | pass |

**Fix, with the numbers.** `--muted` at **65% ink** clears both grounds (5.24:1 on white, 4.74:1 on mist); 70% gives
more room. The error rose and the teal text variant need darker values. `--line` **cannot be fixed by raising the ink
percentage alone** for its use on form fields: 40% ink still only reaches 2.48:1, and 3:1 needs about **50% ink**,
which is far too heavy for the decorative dividers that also use the token. Split it: keep `--line` for dividers and
add a `--line-field` at about 50% ink for input and control boundaries. The dark history panel was not measured here.
**Acceptance.** A token test (a script in `scripts/`) computes every pair and fails below the thresholds, so the
palette cannot regress silently.

**Re-measured 2026-11-12 (`tokens.css`): mostly fixed.** `--muted` 5.26:1 on white, 5.03:1 on paper, 6.31:1 dark;
`--line-field` ≥ 3:1 in both themes. Residue: creates' `--app-dark` `#b9651c` is 4.25:1 on white, used as normal-size
text (`FooterBar.vue` `.tabs button.on`, `StyleSpec.vue`, `SlideWorkspace.vue`): needs ≥ 4.5:1 (e.g. `#a75a17`). And
`--iris` as text on the dark surface is 2.44:1 — nothing uses it that way today, but nothing stops it. **Acceptance.**
A vitest that reads `tokens.css` and checks every text token against both surfaces, so the next colour cannot regress.

**Fixed on `bitv` (2026-11-13), awaiting commit.** `web/tests/tokens.test.ts` is that vitest (arithmetic in
`web/tests/contrast.ts`). It showed the residue was wider than measured: `--app-dark` is also text on the app's own soft
tint, where computes' teal measured 4.36:1 as well, and the suggested `#a75a17` for creates would have reached only
4.49:1 there. Now teal `#0d7768` (4.73:1 on its soft tint, 4.92:1 on paper) and apricot `#9c5314` (5.05:1, 5.19:1);
composes' `#b8386a` already passed. `--iris` as text on the dark surface stays unfixed and unguarded: nothing uses it.

### UX-05 · No dark mode · P3 · verified open
**Evidence (measured).** `web/app/assets/tokens.css` contains **zero** `prefers-color-scheme` rules, and `--surface` is
a hard-coded `#ffffff`. E0.3 lists a dark/light switch as an acceptance criterion and GNOME apps follow the system
setting. (The server's own fallback landing page in `app.py` does implement dark mode, which makes the gap visible.)
**Fix.** Define dark values for every token, follow the system setting, and let the shell contract pass the OS value.

**Re-checked 2026-11-12: fixed.** `theme.ts` follows `prefers-color-scheme` with a person's override;
`:root[data-theme='dark']` in `tokens.css`.

### UX-06 · Web menu differs from decisions D4/D5 · superseded
D4 says four header-bar menu buttons: File, Edit, Tools, Help. The web app has six menus (File, Edit, Format, View,
Tools, Help) in a separate menu-bar row, and the File items read *New sheet…, Save, Save with a name…, Share…, Close
document* rather than *Open, Save, Save As, Exit*. See also UX-09, which is the consequence.
**Decision needed.** Either record the six-menu structure as the decision and update D4/E5.1, or fold the menus back
into the four and align the labels.

### UX-07 · Website blocks pinch-zoom · P2 · closed
`user-scalable=no` in the viewport meta of the home page (WCAG 1.4.4 / 1.4.10). Not re-checked in this round; the
website was out of scope.

### UX-09 · Six web menus against four in D4; the Linux shell maps between them · P2 · fixed
**Evidence (read, `54d1245`).** The Linux shell carries a mapping table (`manifest.py` plus `data/webroutes.json`) and
a page adapter (`data/shim.js`) that *clicks the web app's own menus as a person would* to carry out a native menu
action, polling every 750 ms to read which items are enabled or ticked. This was a deliberate stop-gap (the owner asked
that the web app not be changed), and a drift-guard test fails when a web label a route uses is renamed.
**Why it matters.** It is a DOM click-path between two menu structures that D4 and E5.1 say should be one manifest. It
is fragile by construction, it costs a poll every 750 ms, and it has to be rewritten for every shell. The cost grows
with each app and each new menu item.
**Fix.** E5.1 as written: one menu and action manifest that generates the GMenu XML, the Neutralino menu and the web
menu, and the web app implementing the shell contract directly. Then `shim.js` and `webroutes.json` are deleted.
Settling UX-06 is a precondition.

### UX-11 · The admin sign-in screen had no way back except the browser's Back button · P2 · fixed
**Evidence (read, `441d6cb`).** Reported by the owner: opening the connectivity indicator's "Manage this server…"
on a server that already has an administrator lands on `AdminLogin.vue`. `AdminShell.vue` (shown once signed in)
has a `×` "Close" button (`location.href = '/'`); `FirstAdminSetup.vue` has "Skip for now" / "Keep this server
local for now" (`keepLocal()`, same target). `AdminLogin.vue` had neither — nothing in its template emits a way
out, so the browser's own Back button was the only escape. Investigated while trying to reproduce a related report
that a freshly created document seemed to go missing after exactly this click-through-and-Back path; the document
itself turned out fine (D5's "Open creates on the server, Save checkpoints" already means there is no unsaved-draft
window to lose), but this dead end is real and independent of that.
**Fix.** Gave `AdminLogin.vue` the same `close` emit and `×` button `AdminShell.vue` already uses (same markup,
same `.close` styles), and wired it in `AdminApp.vue` to the existing `close()` → `location.href = '/'`.
**Acceptance.** Verified with a real browser against a built app: an administrator account is already configured,
`/admin/` renders the sign-in form with the `×` visible, clicking it returns to `/` (the Open dialog) without
touching browser history.

### UX-12 · Open dialog goes blank if the server has an access secret · P2 · fixed
**Evidence (measured, `441d6cb`).** The backend correctly gates `GET /api/docs` behind the access secret
(`Gateway.accepts_secret`, `app.py`): with one set, the endpoint answers `401 {"detail": "this server needs its
access secret"}`. `OpenDialog.vue`'s `loadServer()` only special-cased a `404` from that fetch; every other status,
401 included, fell into the same branch as success and ran `documents.value = said.documents` — `undefined` for an
error body with no `documents` key. The template's `v-else-if="!documents.length"` then threw
`TypeError: Cannot read properties of undefined (reading 'length')` on render. Confirmed with Playwright against a
real server with an access secret set: page body text came back empty and the console showed exactly that
`TypeError`. This blanks the *entire* Open dialog, not just one document, and needs no editing at all to trigger —
just loading `/` on a secret-protected server. Backlog's E3.9/E3.1 status notes already flagged "the access-secret
prompt" (a way to *supply* a secret from this dialog) as not built; this was the unhandled-exception shape of that
same gap, not a separate missing feature.
**Fix.** Pulled the whole "ask a server for its document list" step into a pure, testable function,
`fetchDocsListing()` in `web/app/lib/open.ts` (mirroring `appOfServer()`'s own extraction for UX-10, and
`admin-api.ts`'s `call()` for how it turns a `detail` field into a message): any non-OK status becomes a
`{ error }` result using the server's own `detail` message when there is one, a 404 keeps its existing wording, and
a 200 whose body has no `documents` array is treated as an error rather than assigned anyway. `OpenDialog.vue` now
calls it and sets `listError` on the error branch, exactly as it already does for the old 404 case — no new UI,
just no longer trusting an unexpected shape. The `Listed` interface moved from the component into `open.ts`
alongside it, since it's now shared.
**Acceptance.** `web/tests/open.test.ts`, `describe('fetchDocsListing', …)`: a normal 200, a 404 (unchanged
wording), a 401 with a `detail` (surfaces it verbatim instead of crashing — this is the regression test), a 500
with no usable `detail` (generic message), a 200 with no `documents` array, and a network failure — seven cases,
all passing. Re-verified live: with an access secret set, `/` now renders the Open dialog's full chrome (servers
sidebar, headline, create-document form) with "this server needs its access secret" where the list would be,
instead of a blank page; zero JS `pageerror`s.

### UX-13 · `help_search` leaks one app's topics into another's; composes has none of its own · P2 · fixed
**Evidence (read + measured, `41f8f39`).** Reported by the owner, four composes inconsistencies in one batch; this
is the help-system one. `core_methods.help_search` (`protocol.py`) called `default_library().search(query)` with
no app at all, so the per-app `apps` front matter every topic file already carries (`help.py`'s `Topic.apps`,
documented since E13.1) was simply never read back out. Confirmed by running a composes document's `help_search`
against the real server code: it returned `computes.writing-a-formula`, `computes.looking-up-a-value` and
`computes.summing-with-a-condition` — three spreadsheet topics, verbatim, inside a word-processor's own Help tab.
The reverse leak (composes' own topics into computes) could not also be demonstrated at this commit because
composes had zero topics of its own — an empty `help/` folder was the second half of the same report: scoping was
missing *and* there was nothing yet to scope.
**Fix.** `HelpLibrary.search(query, *, app=None)` gained the optional keyword: when given, it keeps a topic only
if `app` is in that topic's own `apps`, or `apps` is empty (a topic naming no app is for every app — this is how
`typeset.configure-latex` keeps showing up from every app that can embed LaTeX). `_help_search` now passes
`ctx.document.model.app` along; `_help_topic` is deliberately left unscoped, since an id already names one exact
topic the same way a direct link works from anywhere. This is a Minor, additive change to `claudia_server`'s
public API (`docs/versioning.md`): version 0.18.0 → 0.19.0, changelog entry, snapshot regenerated
(`tests/api/claudia_server.json`). Gave composes its first two topics (`composes.editing-a-style`,
`composes.asking-ai-to-review`) so its Help tab is not merely correctly empty.
**Acceptance.** `packages/claudia-server/tests/test_server_protocol.py`, the `help (E13.1, E13.3)` block: a
computes document's `help_search` never returns composes' own topics and the reverse; a topic naming several apps
(`typeset.configure-latex`) still shows from each of them; `query=""` on a scoped `help_search` gives every topic
for that app, not every topic in the library; composes' own new topics are found by a `style` search;
`help_topic`'s existing behaviour (full text by id, unknown-id error, every role including `ai` can read) is
unchanged, and a new test confirms it is *not* re-scoped — fetching a computes topic's id from a composes document
still works. 10 tests, all passing; the one that depends on composes' own content (`test_help_search_finds_composes
_own_new_topics`) was red before the two topic files existed, green after.

### UX-14 · "Edit this style…" gallery applies and closes on click instead of showing the style to inspect · P2 · fixed
**Evidence (read + measured, `41f8f39`).** Second of the owner's four composes reports. `StyleMenu.vue`'s gallery
click handler called `choose(id)`, which ran `host.apply(id)` — writing the clicked style onto the caret's current
paragraph — and then `emit('close')`. There was no way to look at a style's CSS or controls without first applying
it to whatever the cursor happened to be sitting in, and the menu vanished the instant you clicked, before the
look below it could even be seen. Confirmed by reading `StyleMenu.vue`/`StyleSpec.vue`/`style-host.ts` together:
`StyleSpec.vue` always read `props.host.current`, which is exactly the document's own current style — there was
no separate notion of "the style I am looking at" distinct from "the style under the caret" anywhere in the three
files. `StylesDialog.vue` ("All styles…") and `StyleBar.vue` (the toolbar's quick-apply list) were checked and
confirmed unaffected — neither goes through this gallery-click path.
**Fix.** `StyleEditor` (`web/app/lib/style-host.ts`) gained `pick(id)`, `isPicked` and `canDeviate`: picking a
style only changes what `editor.current`/`editor.look` show, never the document, and the caret's own paragraph is
left untouched. The gallery's click handler now calls `editor.pick(s.id)` directly — no `apply`, no `close`.
Picking a style other than the caret's own forces scope to "every use" and disables "this paragraph only" (there
is no selection to split off from a style that is merely being browsed); this is also how a change made while
picking a style is written — to that style, for everyone, never as a deviation of whatever the cursor is really
in. `StyleMenu.vue` now constructs the one `StyleEditor` and passes it down to `StyleSpec.vue` as a prop (moved
from being constructed locally in `StyleSpec.vue`), so picking in the gallery and the controls below it share the
same state; a small "here" badge marks which gallery row is the caret's real style whenever that differs from
what is being inspected. **Decision taken:** "this paragraph only" is disabled, not merely defaulted away, while
picking another style — the owner's choice between the two when asked.
**Acceptance.** `web/tests/style-editor.test.ts`, `describe('picking a style to inspect, without applying it
(UX-14)', …)`: picking sends nothing to the document and leaves the caret's own style alone; picking forces
"every use" and disables deviation; an edit made while picking changes the picked style, never a deviation of the
caret's own; picking the caret's own style back behaves exactly as not picking at all — 6 new tests, all red
before `pick()` existed, green after; full suite 473/473, `vue-tsc --noEmit` clean. `web/e2e/styling.cjs` gained a
matching browser scenario (pick Heading 1, confirm the paragraph is untouched and the "here" badge appears, edit
while picked changes Heading 1 globally, undo and pick back restores the ordinary controls) — written against the
real component source and existing selectors, but **not executed** in this sandbox: Playwright's browser-binary
download host is outside the sandbox's network allowlist (confirmed via the proxy's own status endpoint). Running
it for real, or in CI where Chromium is already installed, is the one piece of this fix not yet machine-verified.

### Note on PERF-04
While reproducing the above, `bugtracker.md`'s own index still lists `PERF-04` as "fixed (listing cache)", but
`SealedDocuments.documents()` — the provider the real server uses today — globs and re-reads every container
file's manifest on every call (`sealed.py`, `documents()`). No cache currently exists in that path. Not a
correctness bug (the listing is always fresh, which is why neither UX-11 nor UX-12 traces back to a stale cache),
but whatever closed PERF-04 belonged to an earlier, now-replaced store, and the index entry is stale.

---

### UX-16 · A submenu opened by hovering closes again when its item is clicked · P2 · fixed
**Evidence (2026-11-10, `301ded6`).** `e2e/demo.cjs` could not reach File ▸ Manage ▸ Share…. In `MenuBar.vue`,
hovering a flyout parent opens it (`enterItem` sets `activeSub`), and clicking the same parent *toggled* `activeSub`
— so a mouse, which always hovers before it clicks, closed the flyout it had just opened.
**Fix.** A click on a flyout parent only opens it. The keyboard path is unchanged.

### UX-17 · A regional browser locale asks for a catalog that does not exist · P2 · fixed
**Evidence.** Every page in a browser set to `en-US` logged `404 /i18n/en-US.json` (found as console errors by the
e2e scripts). In `de-DE` the same lookup missed `de.json`, so the app stayed English, and Config ▸ App Language
ticked neither entry, because it compared `en`/`de` with the full tag.
**Fix.** `appLanguage(tag)` in `web/app/lib/i18n.ts` maps a tag to an App Language (exact, then by language, then
English); the catalog and the menu use it. Tests in `web/tests/i18n.test.ts` (the no-fetch ones now count calls: a
throwing stub could not tell, because `loadCatalog` swallows errors).

### UX-18 · The formula hint covers the column letters while a formula is typed · P2 · fixed
**Evidence.** `e2e/pointing.cjs` failed now and then on "a whole column from its header": the click landed on
`.formulaHelp`, which appears under the formula bar exactly over the column letters while `=SUM(` is being typed.
**Fix.** The hint takes no pointer events; it only reads.

### UX-19 · Picking the caret's own style back pins it · P2 · fixed
**Evidence.** `e2e/styling.cjs`: after looking at Heading 1 and picking Body text back (UX-14's gallery), making the
paragraph bold "this paragraph only" created the new style, but the menu stayed on Body text — no invitation to name
the new style, and the next change went to Body text for everyone.
**Fix.** `StyleEditor.pick` treats the caret's own style as "follow the caret again". Test in
`web/tests/style-editor.test.ts`.

### UX-20 · The AI in computes does nothing and points at a switch no client has · P1 · fixed 2026-11-12
**Evidence (measured, `7e619a2`).** `web/e2e/demo.cjs` failed at "ai done": `@ai build an example budget` was
answered "You asked me in suggest mode … Switch to act mode". No client sends `ai_mode` yet, and `ai_mode.parse_mode`
read a missing mode as *suggest*, although `chat`'s own description and the E7.7 build note say "a client that sends
none gets act"; computes cannot propose yet (E7.8), so the AI wrote nothing, ever. **Fix (agreed 2026-11-12).**
`UNSAID_MODE = ACT` for a request without a mode; `DEFAULT_MODE` stays *suggest* for a client with the switch (D262).
Tests in `test_server_ai_account.py`; `demo.cjs` passes again.

### UX-21 · The chat promises an AI where none answers · P2 · fixed 2026-11-24
**Evidence (measured, screenshots of `slides.cjs`).** creates' chat says "Write to everybody, or @ai to ask the
assistant. Say @ai help to see what it can do", but creates has no AI user (no `ai` avatar; E7.9 is `todo`). Until
UX-20 the computes refusal also named "act mode", a switch that exists in no client. **Fix.** The hint comes from what
the server says it has (`hello`/`people` already list `ai`): no `ai` participant, no `@ai` in the hint. Any message
that names a control must name one the person can see. **Acceptance.** A web unit test of the chat hint with and
without an `ai` participant.

## Process and code

### UX-10 · An empty server greets everybody as computes, whichever app it serves · P2 · fixed
**Evidence (measured, `22d5fe4`).** `./start.sh all` runs three servers — computes 8765, composes 8766, creates 8767.
All three landing pages showed the computes headline, "Think with your data. Open a table, or start a new one", and
the top bar said only "claudia". Opening a document on each port gave the right app every time, so the servers and
the launcher were never wrong; only the greeting was. The effect was worst on a fresh machine, where every folder is
empty and all a person sees is three identical pages claiming to be the table app.
**Cause.** `OpenDialog.vue` worked the app out as `documents.value[0]?.app ?? 'claudia'` — from the *first listed
document*. With no documents there was nothing to read, and the copy fell through to the computes wording, which is
the fallback branch. `/api/docs` has answered `{"app": ..., "documents": [...]}` all along; the page took the
documents and dropped the app.
**Fix.** `appOfServer()` in `web/app/lib/open.ts`: believe the server, fall back to a listed document for an older
server that does not say, then to claudia in general. Extracted into `lib` rather than left in the component so it
could be tested — the web tests cover `lib`, and there is no component harness. Four tests in `web/tests/open.test.ts`.
Re-measured on all three ports with empty document folders: computes says "Think with your data", composes "Write
together", creates "Say it on a slide", and each top bar names its own app.
**Acceptance.** `tests/e2e/test_greeting.py` — the first test in the project that drives a real browser. It runs
`./start.sh all`, opens each of the three ports in Chromium and reads `data-app` and the headline off the page.
Confirmed to fail on `22d5fe4` for the right reason before the fix (all three said `app: claudia` and "Think with
your data"), and to pass after it. `scripts/check_debt.py` runs it as the `e2e greeting` step and skips it, saying
which is missing, where the web app is not built or there is no Chromium; CI has an `e2e` job that installs both.
**Why nothing caught it.** Every layer below the rendered page was correct — the launcher, the three servers,
`/api/docs` — and the web tests cover `web/app/lib`, not the page. The bug lived in the one place nothing looked.
**Not the cause, though it looks like one.** computes and creates show "No styles yet" under *Format*: those menus
are deliberately inert (D125) and the style UI for both is still to come.

### UX-15 · The PowerPoint exporter is dead, and loses every colour once it is not · P1 · fixed
**Evidence (measured, `441d6cb`).** `import claudia_creates_io.pptx` raised `ImportError: cannot import name
'Style' from 'claudia_creates'` — so every .pptx export and import failed on the first call, and nine of the
package's own tests failed. `ruff` had three errors at this commit for the same reason, and the catalogue's
`pptx-*` and `docx-*` entries were failing too.
**Cause.** Two branches met. The shared object layer (D177) removed creates' own `Style` dataclass, turned
`SlideObject` into a PEP 695 type alias — which cannot be called — and made an object's words a frozen
`Paragraph` whose runs must cover its text exactly (D181). The additive-io branch was written against the flat
object it replaced: it imported `Style`, called `SlideObject(...)`, read `.kind/.x/.text/.style` off a
`VisualObject`, indexed `BUILTIN_STYLES` as if it were a dict, and its tests and the catalogue's `spec.py` files
did the same. Nothing caught it because neither branch's own gate ran against the other's code.
**And a quieter one behind it.** Once it imported, `slides_to_pptx` read `computed` CSS and looked for a
`#rrggbb`. Since D201 every built-in style names a role: `fill: @accent/14` holds no hex, `_rgb` found none, and
the fill and the border were dropped silently. A deck exported from a brand-new presentation came out colourless.
**Fix.** The import half was fixed on `main` independently (the `xlsx-docx-pptx-additive-io` merge, #23): the
importer builds a body and an anchor, `apply_edits_to_pptx` reads `.body`/`.anchor`, and the catalogue's
`spec.py` files were rewritten the same way. When `shapes-n-images` was rebased onto `main` (2026-11-10) `main`'s
version of all of that was kept and this branch's duplicate (`_object`, `claudia_test_documents.edits`) dropped.
What this branch adds on top is the colour half: both `slides_to_pptx` and `apply_edits_to_pptx` resolve against
the document's own style book and palette (`_look`) instead of reading `computed`; `_rgb` reads `rgb()` and
`rgba()` as well as hex, and flattens a translucent colour over the palette's `page`, because a solid pptx fill
has nowhere to keep an opacity and dropping the 14% would export a pale wash as full-strength iris (D211).
**Two regression tests** pin the part no test covered: that a shape's colours reach the file at all, and that
changing a role changes what the file holds.
**Why nothing caught it.** The two branches were each green on their own. A merge that is clean to git can still
be broken in Python — a removed name, an alias that stopped being callable, a dataclass that became frozen — and
nothing runs the other side's tests until both are on one branch.

### PROC-01 · No CI workflow in the repository · P1 · fixed
`.github/workflows/ci.yml` exists at `54d1245`: a Python matrix over ubuntu, windows and macos running
`scripts/check_debt.py`, a web job (`npm ci`, `nuxt prepare`, `vitest`, `vue-tsc`), a Monday schedule and
`workflow_dispatch`. Whether it has ever run green on Windows and macOS is still unknown from the tree alone.

### PROC-02 · The quality gate prints "everything is clean" when half of it was skipped · P2 · fixed
**Evidence (measured, `54d1245`).** Run in a fresh clone without `npm install`:

```
-- ruff: ok      -- mypy: ok       -- vulture: ok    -- tests: ok      -- docs: ok
-- perf claudia-core: ok           -- perf claudia-computes: ok
-- web tests: skipped (run `npm install` in web/ first)
-- web types: skipped (run `npm install` in web/ first)
-- mypy linux client: ok           -- linux client tests: ok

Technical debt check: everything is clean.      [exit 0]
```

**Why it matters more than it looks.** `scripts/check_debt.py` has no `--ci` flag, and `.github/workflows/ci.yml` calls
it with no arguments. The Python job never runs `npm install`, so **in CI the web checks are skipped on all three
operating systems and the gate still reports clean and exits 0.** The separate `web` job does run vitest and `vue-tsc`
on ubuntu, so the checks are not lost — but the gate's own verdict is untrue, and the Linux-client tests skip the same
way wherever `/usr/bin/python3` lacks pytest and jsonschema.
**Fixed.** `check_debt.py`'s `verdict()` never reports "clean" over a skip — the summary is "clean except skipped: …"
whenever anything skipped, named, whether or not `--ci` allow-lists it. `--ci` turns any *unlisted* skip into a
failure. `ci.yml`'s Python job now runs `check_debt.py --ci --allow-skip "web tests" --allow-skip "web types"
--allow-skip "linux client tests"` — exactly the three checks the separate `web` and `linux-client` jobs cover for
real on their own runners; any other skip still fails the build. (D133)
**Acceptance — met.** `tests/test_check_debt.py::test_ci_catches_the_real_bug_with_no_node_modules` feeds this
checkout's own real skip (no `web/node_modules`) through `verdict(..., ci=True, allow_skip=set())` and asserts it
fails — the bug's own reproduction, now a standing regression test.

### PROC-03 · Work described as delivered is not in the repository · P2 · fixed
**Evidence (measured, `54d1245`).** `e4-e6-formulas-notes.md` describes point-and-click cell references for E6.3 as
built on 2026-11-03: `web/app/lib/pointing.ts`, `web/tests/pointing.test.ts` with 22 cases, `REFERENCE_COLORS`,
`slotAt`, and a nine-case browser scenario `npm run e2e:pointing`. None of it exists:

```
ls web/app/lib/pointing.ts          -> No such file
git log --all -- web/app/lib/pointing.ts -> no commits, on any branch
grep -rl "REFERENCE_COLORS\|slotAt" web/ -> nothing
grep "e2e:pointing" web/package.json -> nothing
```

**Why it matters.** The delivery model is "Claude produces a patch, the owner creates the branch and commits". A patch
can be lost in that gap without anybody noticing, and the notes then record a feature as done that nobody can use. It
also makes the notes an unreliable basis for deciding what to build next — which is exactly what they are for. This
one was caught only because the status of every backlog item was re-derived from the code in this round.
**Fixed.** The owner rebuilt and committed the E6.3 pointing work directly (confirmed in the tree at `13d1c80`:
`web/app/lib/pointing.ts`, 22 cases in `web/tests/pointing.test.ts`, the nine-case `web/e2e/pointing.cjs`), so this
round's patch covers only the second half: the rule that a note may only say "built" with the commit that carries it
(status lives in `backlog.md`, derived from the code), and the cheap guard —
`tests/test_notes_claim_built_files.py` greps every "built" paragraph under `claudiaoffice-log/` for a root-relative
path and fails if that path is not in the tree. `e4-e6-formulas-notes.md` and `backlog.md`'s E6.3 card are corrected
to match what is now actually in the tree.
**Acceptance — met.** The claim is true in the tree (`13d1c80`) and the note and `backlog.md` match it; the new guard
would have caught the original false claim (proved by temporarily reintroducing it and watching the test fail).

### CODE-01 · No coverage, no web lint; Playwright not declared · P2 · fixed (2026-11-10)
**Evidence (read, `54d1245`).** No `pytest-cov` or coverage settings in `pyproject.toml`; no eslint, prettier or Biome
in `web/package.json`; the `e2e` scripts run `node e2e/*.cjs`, which needs Playwright, and Playwright is not in
`devDependencies`.
**Why it matters.** `CONTRIBUTING.md` promises TDD. Without a coverage number and a trend there is nothing to check
that promise against — and the test suite is large enough (≈1,321 Python tests, 195 web tests) that the question is
now about where the gaps are, not whether tests exist.
**Fix.** `pytest-cov` with a floor per package, starting at the measured value and ratcheting up; a linter for `web/`;
declare Playwright.
**Done 2026-11-10.** Playwright was declared in the QA round. The gate's `tests` step now runs with `--cov` (it costs
nothing measurable on Python 3.14) and a new `coverage` step holds each of the fifteen packages to a floor in
`pyproject.toml` (`scripts/check_coverage.py`, `--ratchet` to raise them), from 83% (composes) to 100% (opc-io). The
floors are held on Linux with TeX, where every test runs; the check skips elsewhere and CI allows that skip only off
Linux. `web/` has ESLint (`@nuxt/eslint-config`, no stylistic rules; 172 findings fixed or turned off with a reason)
and `npm run coverage`, which holds `app/lib` to thresholds of 88% statements, 90% branches, 80% functions. Both run
in the gate and in CI's `web` job. Notes: `implementation-notes/implementation-notes-coverage-and-lint.md`.

### CODE-02 · 26 build files tracked in `web/dist` · P3 · fixed (2026-11-10)
**Evidence (measured).** `git ls-files web/dist` returns 26 files. `.gitignore` names `web/.nuxt` and `web/.output` but
not `web/dist`, and `docs/web.md` builds to `web/.output/public`, so `web/dist` is stale output.
**Fix.** `git rm -r --cached web/dist` and add it to `.gitignore`.

### CODE-05 · Dead branch in `Gateway.admit`; stale docstring in `state.py` · P3 · fixed (2026-11-10)
**Evidence (read, `54d1245`).** `app.py` lines 232–235 still hold the branch commented "(cannot happen; keeps verify's
checks)".
**Fix.** Remove the branch with its test, or replace the comment with an assertion that states the invariant.
**Update 2026-11-10.** The branch is not dead: the user directory is kept apart from the documents, so a creation that
died between adding the owner and writing the document leaves an account behind; `test_server_gateway_threads.py`
reaches it with a directory that knows the user. An assertion broke that test. The comment now says what the branch
is for. The `state.py` half is still open.
**Update 2026-11-10, later.** `state.py` said the folder held the server's "encryption key and its TLS certificate".
There is no server-wide encryption key — document keys live in memory only (`sealed.py`) — and the folder also holds
the admin settings and the list of administrators (`admin/`). The docstring now lists what is there and why it is
kept apart from the documents; `--state-dir`'s help said "its certificate" only and was corrected the same way.

### CODE-07 · `uv.lock.rej` committed at the repository root · P3 · fixed
**Evidence (measured).** `uv.lock.rej` is tracked at the root: rejected hunks from a failed `git apply` of a lock-file
update. It shows two things that did not land: `claudia-creates` as a dependency of `claudia-server`, and a
`cryptography` floor moving between `>=43` and `>=44`.
**Why it matters.** CI runs `uv sync --locked`, so a lock file that disagrees with the package metadata fails the build
for everyone. The `cryptography` floor is not cosmetic: Argon2id first appears in `cryptography` 44, and the container
depends on it, so a `>=43` floor allows an install that cannot open a document.
**Fixed.** `uv.lock.rej` deleted (and its deletion staged); `claudia-server`'s `pyproject.toml` floor corrected to
`cryptography>=44`; `uv.lock` regenerated with `uv lock` — its `claudia-server` block now correctly lists
`claudia-creates` as a dependency.
**Acceptance — met.** `uv sync --locked` succeeds from a fresh clone; `git ls-files '*.rej' '*.orig'` is empty; the new
`tests/test_repo_hygiene.py::test_no_rej_or_orig_files_are_tracked` fails the gate if a `.rej` or `.orig` file is ever
tracked again.

### CODE-08 · `ruff format --check` fails; the gate does not run it · P3 · fixed
**Evidence (measured, `54d1245`).** `uv run ruff format --check .` reports **1 file would be reformatted**
(`docs/conf.py`). `scripts/check_debt.py` runs `ruff check` but never `ruff format --check`, so the repository has no
enforced format and the drift is invisible.
**Fixed.** `docs/conf.py` reformatted; `ruff format --check .` added to `check_debt.py` as its own named check
("ruff format"), distinct from "ruff" (D133). `pyproject.toml` also excludes `claudiaoffice-log` from ruff's scope —
an illustrative code fence in a notes file was tripping the formatter with no source to fix.
**Acceptance — met.** `tests/test_check_debt.py::test_ruff_format_is_its_own_check` asserts the gate runs it as a
named check; `uv run ruff format --check .` now passes clean.

### CODE-09 · e2e scripts exist without `package.json` entries · P3 · fixed (2026-11-10)
**Evidence (measured).** `web/e2e/` holds `composes.cjs`, `demo.cjs`, `recovery.cjs`, `resilience.cjs`, `slides.cjs`
and `styling.cjs`. `web/package.json` has scripts for only four of them: `e2e`, `e2e:composes`, `e2e:slides`,
`e2e:resilience`. `styling.cjs` and `recovery.cjs` — the scenarios for the two newest features — can only be run by
typing the path.
**Fix.** Add `e2e:styling` and `e2e:recovery`, or one `e2e:all`; and a test that every file in `e2e/` has a script.

### CODE-10 · `main` at `558f429` has a real `SyntaxError` in 10 files: a buggy `ruff format` landed invalid syntax · P1 · fixed
**Evidence (measured, a fresh clone of `main` at `558f429` — "QA finding fixed: quality signals work", the commit
that landed D133/CODE-08).** Ten files parse with `python3 -c "import ast; ast.parse(open(f).read())"` to a real
`SyntaxError: multiple exception types must be parenthesized`, not a lint opinion:
`docker/healthcheck.py`, `packages/claudia-client/src/claudia_client/trust.py`,
`packages/claudia-computes/src/claudia_computes/formula/forms/reference.py`,
`packages/claudia-computes/src/claudia_computes/formula/operators.py`,
`packages/claudia-computes/src/claudia_computes/functions/base.py`,
`packages/claudia-computes/tests/test_computes.py`, `packages/claudia-core/tests/helpers.py`,
`packages/claudia-creates/tests/test_slides.py`, `packages/claudia-typeset/src/claudia_typeset/cache.py`,
`scripts/api_surface.py`. Every one is the same shape:
```
-        except (OSError, ValueError):
+        except OSError, ValueError:
```
`except A, B:` is Python 2 syntax; Python 3 refuses to parse it at all. `pyproject.toml` pins `ruff>=0.6` with no
upper bound, and `uv.lock` resolves **ruff 0.17.3** (2026-10-27); fed the valid, already-parenthesized form, this
`ruff` version's formatter reformats it into the invalid form above — confirmed directly with
`uv run ruff format --diff` on each file in isolation. This is almost certainly how it got into `main`: CODE-08's own
fix ran `ruff format .` to reformat `docs/conf.py`, and a real (non `--check`) run touches the whole tree, so the
same bug struck these 10 unrelated files and the broken result was committed alongside the intended fix. CODE-08's
"`ruff format --check .` now passes clean" was true only against whichever `ruff` resolved at that moment —
`ruff>=0.6` let a later, regressed release drift underneath it before anyone ran the check again.
**Why it matters.** This is not a style nit: a fresh checkout of `main`, exactly as the owner asked this round's work
to start from, fails to import `claudia_client.trust`, three `claudia_computes` modules, and the rest, in whatever
runs them first. It was caught only because this round's own gate run (`check_debt.py`, with CODE-08's check now
actually exercised) flagged `ruff format` as failing and the diff looked backwards from a real fix.
**Fixed.** The parens are restored in all 10 files; each now parses and matches its pre-breakage, correct form.
Bisected every published release: 0.6–0.14.x format this correctly, every 0.15.0–0.17.4 (the latest) strips the
parens — no upstream fix exists yet. `pyproject.toml` now pins `ruff>=0.6,<0.15`; `uv lock` resolved **0.14.14**,
which also wanted two small, unrelated, pre-existing reformats (a docstring's trailing space before `"""`, a blank
line after a `def`) — applied with `uv run ruff format`, since those two are genuinely correct under the pinned
version and not the bug.
**Acceptance — met.** The 10 files parse (`ast.parse`) and keep `except (A, B):`; `uv run python
scripts/check_debt.py --ci --allow-skip "web tests" --allow-skip "web types"` — CI's own invocation — exits 0, with
`ruff format: ok`.

### CODE-11 · Windows client: stale generated menu, and a test that depends on the folder name · P3 · fixed
**Evidence.** `generate_menu.py composes --check` failed (the manifest gained App Language and more since the file was
generated), and `defaultRepo` was tested with `endsWith('claudia')`, which fails in a clone called anything else.
**Fix.** Menus regenerated for all three apps (`--all`, as `npm run generate-menu` does); the test checks what is in
the folder instead of its name.

### CODE-12 · `.gitignore` ignored the tracked `docs/` sources · P3 · fixed
**Evidence.** `.gitignore` listed `docs` (meaning a documents folder), which matches `docs/`, the Sphinx sources: a new
page there would silently not be added. `docs-computes/docs/test125.claudia(.journal)` were committed although
`docs-*` is ignored, and the Obsidian line ignored plugin files that are tracked on purpose.
**Fix.** `.gitignore` rewritten by topic: `docs/_build` only, `web/dist` added (CODE-02), only Obsidian's per-person
`workspace*.json` ignored. The two test documents and `web/dist` are untracked.

### DOC-01 · Decision numbers are used twice for different decisions · P2 · fixed
**Evidence (measured, project context and `54d1245`).** Two blocks of decision numbers were allocated twice:

| Number | Meaning in `decision-log.md` | Meaning in the E2 / Linux-client notes |
|---|---|---|
| D70 | OpenDocument is the first interchange family | Threat model |
| D71 | Goal, audience and stage are suggestions | Key hierarchy |
| D72 | Material moves between apps through the client | User names are not visible |
| D73 | Styling is CSS in all three apps | Readable without a password |
| D74 | Cut, Copy, Paste in the Edit menu | Primitives: Argon2id, AES-256-GCM |
| D75 | Details of styling | Recovery key |
| D76 | Help system is a knowledge base | Write path (journal, group commit) |
| D77–D82 | creates first draft (shapes, styles, ids, locks) | container package, export, password rules, downloads, names, extension |
| D97–D99 | Windows sandbox, user's own LaTeX, help topic | Layout of native clients, shell contract versioning, local server |

The collision is **live in the source**, not only in documents: `claudia_container/crypto.py` cites D72, D73 and D74
meaning hidden names, the plain manifest and the primitives, while `claudia_server/composes.py` cites D73 and D75
meaning styling-is-CSS and the styling details. The same number means two things two directories apart.
**Why it matters.** The decision log is the project's memory and the thing stories are justified against. A reader who
follows a D-number from a docstring can land on the wrong decision, and any future "this rests on D73" is ambiguous.
**Fixed.** `decision-log.md` keeps the product numbering (it was first and is cited most widely); the E2 block moved
to **D100–D112** and the native-client block to **D113–D119**, with a mapping table in the log so old references
resolve. The code citations are now updated to match: `claudia_container/__init__.py`, `container.py`, `crypto.py`,
`slots.py`, `journal.py`, `passwords.py` and their tests, plus `CHANGELOG.md`; `claudia_server/auth.py`, `sealed.py`
and its test. `claudia-creates` and `claudia-server/composes.py` needed no change — both already cited D73/D75 in
their canonical (post-collision) meaning, styling-is-CSS, not the colliding one.
**Acceptance — met.** `tests/test_decision_log.py` adds two checks: no row in `decision-log.md` is allocated twice,
and every `D<number>` cited anywhere in `packages/`, `clients/`, `web/`, `scripts/`, `tests/`, `docs/` and the root
changelogs resolves to exactly one row (it deliberately excludes `claudiaoffice-log/` itself, which is the log and its
own historical account of the collision).

---

### PROC-04 · CI's Python job fails on every OS · P1 · fixed
**Evidence (2026-11-10, `301ded6`).** Run exactly as `.github/workflows/ci.yml` runs it, `check_debt.py --ci` ends
"FAILED: e2e greeting": the browser test (UX-10) skips where the web app is not built, and the job allowed only the
web and Linux-client skips. No job ran the browser test either.
**Fix.** The Python job allows that skip; the new `e2e` job runs it for real (PROC-06).

### PROC-05 · CI's web type check checks nothing · P2 · fixed
**Evidence.** `web/tsconfig.json` is `files: []` plus references to the generated projects, so `npx vue-tsc --noEmit`
(without `-b`) type-checks no file: with `export const broken: number = "x"` added it still exits 0, while
`npm run typecheck` (`nuxt typecheck`) exits 2. The type error in `Workspace.vue`'s `chartInserted` passed CI this way.
**Fix.** The web job runs `npm run typecheck`, as the gate does.

### PROC-06 · No CI job ran a browser or the Windows client · P2 · fixed
**Evidence.** Neither `tests/e2e` nor any `web/e2e/*.cjs` script ran anywhere, and Playwright was not a declared
dependency of `web/` (CODE-01). All seven scripts failed on `main`: six on selectors from before the connection
indicator and File ▸ Manage existed, one on a toast for formulas "not there yet". Behind them were four real bugs
(UX-16 to UX-19). The Windows client's 63 vitest tests and its menu `--check`, which its own docstring says "a CI job
runs", ran nowhere; one test and the generated menu were broken (CODE-11).
**Fix.** New `e2e` job (Chromium; `tests/e2e`, then the five scripts against `./start.sh all`, then the two that start
their own server; screenshots kept on failure) and `windows-client` job (vitest, `tsc`, menu `--check`, the tool's
pytest). The scripts were brought up to date and all pass.

### PROC-07 · A performance guard measures the garbage collector · P3 · fixed
**Evidence.** `test_opening_from_a_snapshot_is_linear_in_the_formulas` failed with 25.07x against its 25x bound.
Measured: 800 → 8,000 formulas takes 20–25x with the cyclic collector on and 11x with it off — a collection is
triggered by how much is allocated, so it lands in the large case.
**Fix.** Both timing helpers (`claudia-core`, `claudia-computes`) hold the collector off while timing, as `timeit`
does.

### PROC-08 · A test of the gate fails wherever `npm install` was run · P3 · fixed
**Evidence.** `test_ci_catches_the_real_bug_with_no_node_modules` asserted that *this checkout* has no
`web/node_modules`, so it failed on every developer machine and passed only in CI.
**Fix.** `web_checks()` takes the web folder; the test points it at an empty one.

### PROC-09 · Two branches both released claudia-core 0.13.0 · P1 · fixed 2026-11-12
`ai_server` added `Document.scratch` as 0.13.0 while `styling-suite` had released 0.13.0 and 0.14.0; the merge kept
both 0.13.0 headers and `_version.py` at 0.14.0, so `test_changelog_versions.py` failed the gate. Renumbered the
scratch release 0.15.0, raised `_version.py`, regenerated `tests/api/claudia_core.json`, fixed the reference in the
E7.8 story. **Prevention:** the version is the last thing a branch sets, after merging `main` (CONTRIBUTING).

### PROC-10 · The Sphinx build fails on three unresolved types · P1 · fixed 2026-11-12
`ModelEngine`'s signature names `model_engine.Budget` and `lens.Lens` (and `Lens.recorder` names `lens.Recorder`);
none was in `docs/api/claudia_server.rst`, and `nitpicky` turns that into an error. Added the three under
"Assistant".

### PROC-11 · The LibreOffice check broke silently · P2 · fixed 2026-11-12
`scripts/odf_libreoffice_check.py` built its deck by hand and gave a shape's words the outline style `plain-shape`;
since D310/D316 an outline cannot style words, so `new_deck()` raised. Its CI job is `continue-on-error` and nothing
else ran the script, so nothing turned red. It now takes the styles the server gives a new object
(`STYLE_OF_KIND`, `PARAGRAPH_STYLE_OF_KIND`), and `tests/test_odf_libreoffice_check.py` builds the three new files and
every library case in the normal suite, without LibreOffice. Verified with LibreOffice 24.2: 31 of 31 read.

### PROC-12 · The Linux client's end-to-end test reads the address too early · P1 · fixed 2026-11-12
Since the page cache is emptied before every load (`WebPage._load_current`, asynchronous, commit 08ffcb9) the window
shows the web view before the view has an address, and `view.get_uri()` is `None` for a moment. The test now waits for
the address. 558 passed, 6 skipped under `xvfb-run` on Python 3.12 with GTK 4 and WebKitGTK 6.0.

### PROC-13 · Nothing pinned Python 3.14 · P2 · fixed 2026-11-12
`requires-python = ">=3.14"` lets `uv` take the newest Python it finds; with 3.15 on a machine the environment was
made with it, and `openvino-genai` has only cp314 wheels and no sdist in `uv.lock`, so `--ai` could not be installed.
`.python-version` (`3.14`) now decides, and `tests/test_python_version.py` keeps it, every `requires-python`, the CI
workflows, the Dockerfile and `build-deb.sh` on the same version.

### PROC-14 · Two browser scripts fail on `main` · P2 · fixed 2026-11-12
`web/e2e/styling.cjs` read the gallery's font weight from `.name`; the look moved to `.name .look`. `demo.cjs` failed
on UX-20. All seven scripts and `tests/e2e` pass against `./start.sh all` (Chrome for Testing 153).

### PROC-16 · The undo guard measured one sample and failed now and then · P3 · fixed 2026-11-12
`test_undoing_the_latest_step_does_not_depend_on_the_history_before_it` (claudia-core perf) timed a single run of 50
undos and failed once in this round at 4.04x against a 4.0x limit (0 of 15 reruns). Undo uses up its steps, so it could
not repeat on one document; it now takes the best of three fresh documents per size. Same kind as PROC-07.

### CODE-13 · `WorkerPool` has no callers · P2 · fixed 2026-11-19
**Evidence (read).** `workers.py` (E3.5) says it exists for PERF-02 and D37, `Hub` makes one and stops it, but nothing
in `packages/*/src` calls `submit`. Meanwhile every edit still `fsync`s on the event loop (PERF-02) and threshold
packing runs there (PERF-06). **Fix.** Either use it — journal append and packing via `asyncio.to_thread` (I/O, a thread
is enough), formula recalculation of large structure edits via the pool (PERF-07, E4.4) — or remove it until a caller
exists. **Acceptance.** A test that a slow `fsync` (monkeypatched to sleep 50 ms) on one document does not delay a
`cells` request on another.
**Re-checked 2026-11-20 at `f34365f`.** `app.py` sends every import to `hub.workers` (since 2026-11-16) and
`heavy_dispatch.py` sends a formula's heavy call (D1314, salvaged from `worker-pool` on 2026-11-19). Nothing in the
library is heavy yet, and the what-if outcomes still run on the loop: PERF-10. Timeouts and a memory cap are SEC-19.

### CODE-14 · The Windows and macOS shells are one design kept as two copies · P2 · fixed 2026-11-15
**Evidence (read, `d696927`).** At `7e619a2` the Windows shell (7 files, 975 lines) had none of macOS's connection,
trust or server list. The branch `win-client-complete` (merged as `d696927`) rebuilt it on the macOS design, which
closes that feature gap, by copying: `clients/windows/src` and `clients/macos/src` now have the same 22 file names,
11 of them byte-identical (bridge, connection, connector, contract, core, core-entry, core-protocol, extension,
servers, settings, shell-page-entry: about 1,550 lines) and the rest differing only where the OS does
(paths, launch, server, menu). Every fix to the shared part now has to be made twice, and nothing checks that it is.
**Recommendation:** move the identical files into one `clients/neutralino/` package (or `clients/shared/`) that both
build from, keeping per-OS `paths`, `launch`, `server`, `menu`; until then, a test that the shared files stay
byte-identical, so a fix in one copy fails the build until it is in the other.
**Re-checked at `7994b00` (2026-11-15, measured):** 11 of 22 source files byte-identical (1,658 lines), 10 test files
identical (1,233 lines), and the two `tools/generate_menu.py` copies write byte-identical `src/generated/menu.*.json`.
Still nothing checks the copies stay equal. Merging them needs D113 ("one package per OS") amended: asked in
`notes/code-review-2026-11-15.md`.
**Fixed (2026-11-15, D660, superseding D113):** one package, `clients/neutralino/`. Everything is shared but
`src/platform/` (folders, interpreter, binary and window start, dialogs, menu and shortcuts, ending a process tree),
behind `HostPlatform` and `PagePlatform`; each bundle is made for one platform (`build:macos`, `build:windows`). The
platform tests run for both systems on any host, so the Linux CI checks the Windows code too; one
`tools/generate_menu.py` writes the menus once. The macOS client gained the Windows client's `bin/` scripts; the
Windows window now closes through the page, as on macOS (to be tried on a real Windows machine).

### CODE-15 · `./start.sh` folder layout · P2 · fixed 2026-11-12
**Evidence.** Documents in `<repo>/docs-<app>` (before 2938f0a: `demo-docs`, `demo-docs-<app>` — the folders people
still find), `--dir X` meaning X for one app but `X/<app>` for `all`, and no `--state-dir`, so the three dev servers
shared one certificate and one administrator list in `~/.local/share/claudia`, the tree where the Linux desktop app
keeps `~/.local/share/claudia/<app>/documents`. **Fix (agreed 2026-11-12).** `.claudia/<app>/documents` and
`.claudia/<app>/state` per checkout (ignored); `--dir DIR` means `DIR/<app>/…` always; old folders are named at start,
never moved. Not changed: the server's own default state folder on Windows is `%APPDATA%` (roaming) while the Windows
shell uses `%LOCALAPPDATA%`; and every server puts a `docs/` folder inside `--dir`, one level more than anybody expects.

### UX-24 · A named style could not be applied to another text box from where people look for it · P1 · fixed 2026-11-12
**Evidence (measured, `e56e8f9`, owner's report).** Restyle a text box, name the new style "Callout", select another
text box: right-click ▸ Style… or Format ▸ Edit this style… opens the style popover, and clicking "Callout" there only
*shows* its look (UX-14, as in composes) — nothing is applied, and a click on B next changes Callout everywhere. The
only working way was Format ▸ Apply style ▸, which nobody found, because composes ("Body text ▾") and computes
("Style ▾") have a picker in their bar and creates had none. **Fix (agreed).** `StylePicker` in creates' insert bar
(`InsertBar.vue` has a slot for it, `SlideWorkspace.vue`): the selected object's main slot (a text box's words, a
shape's outline, a picture's box), and a second picker "Label" for a shape's words (`objectStyleHost(styling,
'label')`). The popover stays preview-only, consistent with the other apps. **Test:** `web/e2e/creates-styles.cjs`
(the reported case, a shape's two pickers, the counts of UX-25).

### UX-25 · All styles… counted uses with the selection's noun · P3 · fixed 2026-11-12
"Body text … 1 shape" (used by a text box) whenever a shape was selected: `StylesDialog` used `host.noun` for every
row. `StyleHost.usesNoun` ("object" for an object host) now names what the counts count.

### UX-26 · The AI mode switch · P2 · fixed 2026-11-12
**Evidence (owner's report, measured).** The segmented control used the page's `--text`, ink, on the always-dark
panel: with *suggest* chosen, "Act at once" was ink on ink in the light theme. And it sat inside the chat section.
**Fix.** Directly above the History & Chat | Help tabs, in the panel's own light inks (unchosen half ≥ 4.5:1, checked
by `demo.cjs`), a real radio group (arrow keys, one tab stop).

### UX-27 · A new object lands exactly on the previous one · P3 · fixed
**Evidence (measured).** Text ▸ Text puts the second text box on the first; the browser scripts move them apart by
dragging. **Fix.** Offset each new object by one grid step (or place it in the first free spot) when another object
sits exactly there.

### UX-28 · The page declares no language · P2 · fixed on `bitv`, awaiting commit
**Evidence (read, 2026-11-13).** No `lang` on `<html>`: `nuxt.config.ts` set none and nothing in `web/app` did, so a screen
reader chose its voice by guesswork, for a UI that is German or English (WCAG 3.1.1, level A). **Fix.** `lang="en"` in the
build, and `useI18n` declares the language once its catalog has loaded (`languageOf`, `setPageLanguage` in
`web/app/lib/i18n.ts`): a German browser whose catalog did not load stays `en`, because that is what is on the screen.
The open dialog and the admin pages are English only; `app.vue` puts `en` back when a document is left. **Test:**
`web/tests/i18n.test.ts`; `web/e2e/regions.cjs` checks `en`, and a `de-DE` browser was checked by hand to give `de`.

### UX-29 · A keyboard user cannot leave the grid · P2 · fixed on `bitv`, awaiting commit
**Evidence (read, 2026-11-13).** `SheetGrid.vue`'s `onKey` takes Tab and Shift+Tab for stepping between cells and
`preventDefault`s them, and nothing else moved focus out (WCAG 2.1.2 no keyboard trap, 2.4.1 bypass blocks). **Fix.** F6 and
Shift+F6 go to the next and previous part of the window (menus, toolbar, document, panel, footer; hidden or empty parts
are skipped; wrapping round), in all three apps, and from the formula bar. `web/app/lib/regions.ts` (`cycleRegions`),
`regionShortcuts` in `shortcuts.ts`, wired once in `DocumentFrame.vue`; parts are marked `data-region`. Listed in
Config ▸ Shortcuts. **Test:** `web/tests/regions.test.ts`, `shortcuts.test.ts`, `web/e2e/regions.cjs` (Chrome only).
**Left.** F6 does not work while a cell is being edited in the grid (the editor keeps its keys: finish with Enter or Esc);
in a browser tab F6 may also be claimed by the browser (Firefox not tried); no menu item carries it.

### UX-30 · The tab title does not name the document · P3 · fixed on `bitv`, awaiting commit
Every tab of one app read "Claudia Computes" (WCAG 2.4.2). `tabTitle(app, documentName)` now gives
"budget 2027 – Claudia Computes". **Test:** `web/tests/shell-bridge.test.ts`, `regions.cjs`.

### UX-31 · Pictures, charts and shapes had no description of their own · P2 · fixed on `bitv`, awaiting commit
**Evidence.** An image had its alt text only from the import (and the import dialog of the sheet insisted on one); a shape,
a text box and a chart had none; nothing said that an object is only decoration, so a screen reader read "image" for
every flourish (WCAG 1.1.1, BITV 1.1.1 Nicht-Text-Inhalte).
**Fix.** Every object has `description` and `decorative` (`claudia_core.ObjectBody`, command schema 2 with an upcaster, so
old documents replay), a new undoable command `DescribeObject`, and the server method `describe_object` in computes and
creates (composes has no objects yet). A picture still needs words or the decorative mark; for anything else a description
is optional. Format ▸ Describe Object… (Ctrl+Alt+D, `format.describe`, also on the Windows/macOS menus) and the object's
context menu on a slide ("Describe…") open one dialog with a 300-character counter and a "Decorative" box; the import
dialogs have the box too. The accessible name of an object is its kind plus its description ("Picture: …", "Picture
(decorative)", "Picture (no description)"); a decoration is `role="presentation"` and hidden. Ctrl+Alt+PageDown/PageUp step
through the objects of a sheet, which only the mouse reached. A chart tab is named by its chart.
**Export.** PPTX: `descr` on `p:cNvPr` and the decorative extension (`adec:decorative`, from memory of the 2017 extension:
**verify in PowerPoint**). ODP: `svg:desc`; ODF 1.3 has no attribute for decorative, so the export reports a loss
(`odp_export_losses`). ODS and XLSX write no floating objects yet. Import of descriptions from those files is not built.
**Test:** `packages/claudia-core/tests/test_object_description.py`, `claudia-creates/tests/test_descriptions.py`, the server
tests of both apps, `claudia-creates-io` pptx/odp tests, `web/tests/descriptions.test.ts`, `object-menu.test.ts`,
`object-cycle.test.ts`, `clients/linux/tests/test_manifest.py`, `web/e2e/describe.cjs`, `describe-creates.cjs`.
**Design to confirm:** `notes/mockups/describe-object-and-grid-structure.svg` (built before it was agreed).

### UX-32 · The workspace pages have no landmarks · P3 · fixed
axe (best-practice rules, not WCAG ones) finds no `main` landmark and content outside any landmark on the computes page.
F6 and the skip link (UX-29) are the bypass the page has; landmarks would give screen readers the same jump list: `header`
for the menu and toolbar, `main` for the document, `complementary` for the panel, `contentinfo` for the footer. Needs a look at
how `DocumentFrame.vue` is laid out in all three apps before touching it.

### PROC-17 · `demo.cjs` fails once the client sends *suggest* · P2 · fixed 2026-11-12
The switch (E7.7) made every client send *suggest* by default; computes cannot propose yet, so `@ai build an example
budget` was refused and the script waited for "Done." in vain. It now chooses "Act at once" first and checks the switch.

### CODE-16 · The macOS client's generated creates menu was stale · P2 · fixed 2026-11-12
`clients/macos/src/generated/menu.creates.json` had no Format ▸ Apply Style… (the Linux manifest has had it); the
Windows job runs `generate_menu.py --all --check`, but no job does that for macOS. Regenerated with this round's menu
changes, and the `windows-client` job now runs the same `--check` for `clients/macos` (Python, no Mac needed).

## Round of 2026-11-13 at `cfa2d91`

### SEC-18 · A search pattern the static guard lets through freezes the whole server · P1 · fixed 2026-11-13
**Evidence (measured).** `claudia_core.search` refuses patterns that "could backtrack without end" by looking at their
shape (`_backtracks`), because Python's `re` cannot be interrupted. Two shapes pass it and are exponential: `(a|a?)+!`
takes 12.5 s on 24 characters, `(x\w*)*!` 1.2 s, each doubling with every further character (`(\w|\d)+!` and
`(.|\s)*!` pass too, Python happens to optimise them). `search_find` checks its 2 s budget *between* cells, and every
method runs synchronously on the event loop, so one request from anybody who can open a document stops every document on
that server for minutes. The AI user searches through the same methods (D261). D284 asked for "a time budget in the worker
pool"; the as-built note replaced it with the guard.
**Fix (to agree, see the recommendations).** Make the search interruptible instead of making the guard longer: either
the `regex` package with its `timeout=` (also gives `\p{L}`; D287 is still open for exactly this), or the search in the
`WorkerPool` (CODE-13) with a hard deadline that kills the worker. Keep the guard as a quick early answer while typing.
**Test:** `packages/claudia-core/tests/test_search.py::test_a_pattern_the_guard_lets_through_still_cannot_hold_the_server`
(strict `xfail` until fixed; remove the mark with the fix). Add a server test that `/api/health` answers while a search
runs.
**Fixed (D288).** The engine moved to the new package claudia-search and runs patterns on `regex` with a deadline inside
the pattern (`re` still reads them, so syntax and messages are unchanged); the shape guard is gone. One deadline per
request, 2 s. Measured: `(a|a?)+!` and `(x\w*)*!` now finish at once on 10,000 characters; `(?:a|aa)+!`, which `regex`
cannot shortcut, stops at its deadline. **Tests:** `claudia-search/tests/test_engine.py` (every former freezer within
its deadline, every method keeps it, the default limit), `test_scan.py`, and in the server
`test_a_pattern_that_could_run_forever_stops_at_the_deadline_and_says_so`.

### PERF-09 · Making a webfont blocked every request of every document for seconds · P2 · fixed 2026-11-13
**Evidence (measured).** `GET /api/fonts/{sha256}.woff2` made the WOFF2 file on first use inside an `async` handler:
2.4 s for DejaVu Sans (740 KB), 37 s for a 10 MB font. A page asks for several fonts on first load after a deploy.
**Fix.** The route is a plain function, so FastAPI runs it in its thread pool (`claudia_server/fonts.py`). **Test:**
`test_server_fonts.py::test_making_a_webfont_does_not_hold_up_the_rest_of_the_server`.

### PERF-11 · Search preview and replace have no time budget · P3 · fixed 2026-11-13
`_plan` (`search_preview`, `search_replace`) scans the whole scope with no deadline; only `search_find` has one. With
SEC-18 fixed this is linear, but a large workbook still holds the loop. **Fix:** the same budget, or the same worker.
**Fixed.** The same deadline: `search_preview` answers `timed_out`, `search_replace` refuses (`command_error`) rather
than replace part of it. **Test:** `test_a_preview_that_ran_out_of_time_says_so_and_a_replace_refuses`.

### UX-33 · A new document starts with an undoable step · P2 · fixed 2026-11-13
**Evidence (measured, screenshots).** In a new workbook Edit's first item is "Undo Add sheet"; Ctrl+Z leaves "This
document has no sheet yet." In a new text or deck it is "Undo Language" (D915: the maker's client sets the language right
after creating). A person's first Ctrl+Z undoes something she never did. It also broke the Linux client's end-to-end
test (PROC-20).
**Fix.** Make the first sheet and the starting language part of creating the document (a `create` parameter, or a
setup step the log marks as not undoable), not a command in the person's undo stack. **Test:** per app, a new document
has nothing to undo; a browser script presses Ctrl+Z in a new workbook and still sees Sheet1.
**Fixed (D362).** The server runs the app's `setup_commands` once when it creates a document, as one `core.Setup` entry
by its maker that is never an undo step (claudia-core 0.20.0): computes adds Sheet1, composes and creates set the
language from the `locale` of `hello`. The web client no longer does either. **Tests:**
`claudia-server/tests/test_server_setup.py`, the Linux client's end-to-end test (Undo off in a new text again),
`web/e2e/keys.cjs` (Ctrl+Z in a new workbook keeps Sheet1; Undo disabled in a new text).

### UX-35 · Menu entries without a shortcut · P2 · fixed 2026-11-13
**Evidence (measured).** The project rule is that every menu entry has a key shortcut. In the shared manifest 30
(composes), 37 (computes) and 33 (creates) entries have none. Part of that is display only: Save, Undo, Redo, Copy, Cut,
Paste are handled by the page and therefore not bound natively (`test_keys_the_page_handles_itself_are_not_bound_a_second_time`),
so the GNOME menu shows no key for them. Truly without a key: New, Open, Save New Checkpoint, Download, Manage ▸ (6),
Close, Paste As ▸ Plain Text, Apply Style, All Styles, Colours, the View toggles, Ask the Assistant, Help ▸ (4),
computes' New Sheet, Row ▸, Column ▸, Clear Cells, Image, Chart, Names, SQL; creates' New Slide, Text Box, shapes.
**Fix.** Designer: one key table for the three apps (GNOME HIG first: Ctrl+N, Ctrl+O, Ctrl+W, Ctrl+Shift+S, F1, F10…),
with an explicit, short list of exemptions (the language picker). Shell: show the page's keys in the native menu with
GMenu's `accel` attribute (display only, no binding). **Test:** a manifest test "every action has an accelerator or is
on the exemption list", and the same over the web menus.
**Fixed (D360).** One key table for every app and client in the manifest; `scripts/generate_keys.py` writes the web's
copy and the table for people (`notes/keyboard-shortcuts.md`). The page listens for every key in every client (its menu
entries run as if clicked); GTK binds only the shell's own (Quit, About, Shift+F10) and shows the rest with `accel`; the
Windows menu shows every key. **Tests:** `test_every_menu_entry_has_a_key_but_the_language_names`,
`test_one_action_has_one_key_in_every_app`, `test_only_the_shells_own_keys_are_bound_natively`,
`test_no_key_is_one_a_browser_keeps_or_alt_gr_types`, `tests/test_keys_generated.py`, `web/tests/shortcuts.test.ts`,
`web/e2e/keys.cjs`. **Left:** a Mac variant (Cmd+M is Minimize, Cmd+Option+H Hide Others), D122's per-OS sets.

### UX-36 · Features of this round are missing from the native desktop menus · P2 · fixed 2026-11-13
**Evidence (measured: web menu ids against `manifest.for_app`).** The desktop shells hide the web menu bar and show the
manifest's menu instead, so these are not in the desktop menus: File ▸ Print… (composes, creates), Format ▸ Bulleted /
Numbered List, Edit ▸ Soft Hyphen, Non-breaking Hyphen (composes); Edit ▸ Image…, Chart…, Format ▸ Clear Cell Style,
Tools ▸ Names…, SQL… (computes); Edit ▸ Image…, View ▸ Grid (creates). Some are reachable by toolbar or key, Print only by
Ctrl+P. The project rule "check whether the desktop clients need adapting" was not caught by any test, because the
existing test checks only the other direction (native ids exist in the web source).
**Fix.** Add the actions to `manifest.py`, regenerate the Windows and macOS menus, translate. **Test:** the reverse
check: every web menu `id` of an app is in its manifest, or on a named list of web-only items with the reason.
**Fixed (D361).** All added, regenerated and translated; also Format ▸ List ▸ (every app) and composes' Edit ▸ Insert ▸
for the two hyphens, which had keys and no entry. **Test:** `test_every_web_menu_entry_is_in_the_desktop_menus_too`.

### UX-37 · composes shows an act/suggest switch that changes nothing · P3 · fixed 2026-11-16
The switch is live in composes and says beneath it "Text documents: the AI suggests either way." A control that does
nothing should not be offered. **Fix:** show the line in place of the switch (or disable it), the same component as
UX-34 (b).
**Re-checked 2026-11-20 at `f34365f`.** The line "Text documents: the AI suggests either way." went with `b66fae0`
(composes gets its AI, D640, D680, D681): in composes *suggest* proposes with `suggest`/`suggest_words` and *act*
writes.

### UX-38 · Dialogs are stretched to the window's height in the Linux client · P2 · fixed 2026-11-14
Reported by the owner on the recovery-key dialog (2026-11-14): oversized round buttons, big gaps, a dialog as tall as the
window. **Measured** in the web inspector of the Linux client (WebKitGTK 2.52.3): the `<dialog>` was exactly its
`max-height` (742 px) with 456 px of content, every auto row of its grid stretched (`lead` 148 px for 80, `buttons`
82 px for 35). `max-height: none`, `height: fit-content` and `height: max-content` changed nothing; `align-content: start`
brought it to 456 px, and so did docking the inspector (a shorter window), which is why it "snapped into position".
Firefox does not do it. **Fix:** `Modal.vue` says `height: fit-content`, `align-content: start`,
`grid-auto-rows: max-content`; the dialogs' own `.buttons` rows need no change. **Test:** `web/tests/modal-layout.test.ts`
reads the stylesheet (the stretching only happens in WebKitGTK, which no test here runs); a measuring check in WebKitGTK
itself would need the Linux client under Xvfb in CI.

### UX-39 · A dialog or the search panel cannot be moved; the panel's help link did not reach its topic · P2 · fixed 2026-11-15
Reported by the owner on the composes panel (2026-11-15). **Read:** neither `Modal.vue` nor `SearchPanel.vue` had any
moving, and the log had no decision for it. The panel's ⋯ ▸ "About searching and patterns" opened the Help tab at the
how-to list, under the panel, and the Help panel drew a topic's Markdown as typed (`**`, `##`, a line break in every
sentence). Also on the panel: "in x texts", five switches that filled it, links for what are the main actions.
**Fix:** D520 (moving, `lib/dragging.ts`, `lib/use-draggable.ts`), D521 (the panel's quick path), D522 (Markdown in help
topics, the topic opened by `SearchHost.helpTopic`). **Tests:** `dragging.test.ts` (where a box may go; the keys),
`help-markdown.test.ts`, `search-panel-wording.test.ts` (the Look-in line and the match line), the hosts' tests for
`helpTopic`; the component wiring was run in a headless Chrome page only, not in `e2e/` (see the implementation note).

### PROC-18 · The gate fails on every fresh clone · P1 · fixed 2026-11-13
`tests/test_notes_claim_built_files.py` read `web/public/wasm` in `notes/e9-print-and-layout.md` as a claim about the
tree; that folder is made by `npm run build`, so CI's Python job (no build) failed on all three OSes. The check now
skips paths `.gitignore` names (build output). **Test:** `test_a_build_output_named_in_gitignore_is_not_expected_in_a_fresh_checkout`.

### PROC-19 · Browser scripts and a client that CI never ran · P2 · fixed 2026-11-13
`e2e:lists`, `e2e:regions`, `e2e:grid-a11y`, `e2e:describe`, `e2e:describe-creates` and `e2e:macos-shell` were in
`web/package.json` and in no workflow; the macOS client's vitest, type check and build ran nowhere; `docker.yml` and
`deb.yml` did not run for a change in `layout/`, which the web app links. All added (all 18 scripts pass locally in CI's
order). **Test:** `tests/test_ci_workflow.py`.

### PROC-20 · Two end-to-end tests on `main` fail · P1 · fixed 2026-11-13
`demo.cjs` counted the grid's empty active cell (`.cell.blank`, drawn for `aria-activedescendant`, UX-02) as a cell; the
Linux client's test asserted that a new text has nothing to undo, which D915 changed (UX-33). CI's `e2e` and
`linux-client` jobs were red at `cfa2d91`. Both tests corrected.

### PROC-21 · The demo deployment checked the wrong domain · P2 · fixed 2026-11-13
`deploy-demo.yml` defaulted `DEMO_URL` to `demo.claudiaoffice.de`; the domain is `claudia-office.de`. Without the
repository variable set, the last step failed after a good deployment (or checked somebody else's host).

### PROC-22 · The LibreOffice job may still fail silently · P3 · new, open
`odf-libreoffice` is `continue-on-error` "until it has a track record". It has read 31 of 31 files in every round since
PROC-11. **Fix:** make it blocking; pin the LibreOffice version in the log line so a distribution update is visible.

### CODE-17 · Three names for "use this browser" · P3 · fixed 2026-11-22
`tests/e2e` reads `CLAUDIA_CHROMIUM`, five `web/e2e` scripts `CHROME`, five `CHROMIUM`, the rest nothing. **Fix:** one
`web/e2e/browser.cjs` (`launch()` reading `CLAUDIA_CHROMIUM`, with `--no-sandbox` where needed) used by every script.
**Fixed 2026-11-22** (D1453): exactly that; Playwright passes `--no-sandbox` itself. Of the 30 scripts at that point, 8
read `CHROME`, 9 `CHROMIUM`, 2 `CLAUDIA_CHROMIUM` and 11 nothing; on a computer that cannot download Playwright's
browser most could not run. **Test:** `tests/test_run_e2e.py::test_every_browser_script_starts_its_browser_one_way`, red
before, green after; the whole local regression then ran with only `$CLAUDIA_CHROMIUM` set (33 passed).

### CODE-18 · The search "for all three apps" speaks only in sheets · P2 · fixed 2026-11-13
`SearchPanel.vue` says it is one panel for all apps (D284), but matches, `leave`, `skipped` and `left_out` are
`{sheet, row, col}` in the panel, in `session.ts` and in the protocol. Composes (paragraph, offset) and creates (slide,
object) will not fit. **Fix before search reaches composes:** an opaque `where` (a key and a label from the host) in the
panel and the protocol; computes maps it to its cells. Discuss first: it changes the method signatures (API version).
**Fixed (D289).** Every answer names its place as `at` (`{sheet, row, col}` in a workbook), `leave` is `{at, match}`; the
search over a document's texts is app-neutral (`claudia_search.scan`, `plan`); the web panel reads places only through
its host (`keyOf`, `where`, `jump`, `scopeLabel`). Left: the panel's words ("Whole cell") and kinds are computes'.
**Tests:** `claudia-search/tests/test_scan.py` (places that are not cells), the server's
`test_every_answer_names_a_cell_by_its_at` and `test_leave_takes_only_cells_it_can_read`, `web/tests/sheet-search-host.test.ts`.

### CODE-20 · The image's build tool is not pinned · P3 · fixed
`COPY --from=ghcr.io/astral-sh/uv:latest`: a new uv can change the image without a commit. **Fix:** pin a version (and
digest), updated by Dependabot.

### DOC-02 · Stale launcher name · P3 · fixed 2026-11-13
`start-client.sh` became `start-linux-client.sh` (148610e); `clients/linux/README.md`, the script's own usage text and
the macOS and Windows launchers' comments still named the old file. Changelogs and dated notes keep the old name.

### CODE-22 · xlsx from today's Excel: the import failed, an edit dropped what openpyxl does not know · P2 · fixed 2026-11-13
**Evidence (measured)** on two real workbooks the owner supplied (kept out of the repository): `xlsx_to_workbook`
failed on a planning model with `'ArrayFormula' object has no attribute 'strip'` (openpyxl hands an array formula
over as an object); on a classroom game, editing one cell and saving removed the sheet's list of choices from another
sheet (`x14:dataValidation`), and on the planning model the same save path drops the spill marks (`cm`), icon sets
(`x14:cfRule`) and a picture in a cell (`vm`) of the edited sheet. Formulas with functions Excel added after 2007 were
written without `_xlfn.`, so Excel showed `#NAME?`.
**Fix.** D370 (read from the XML, never fail, a formula the model cannot calculate comes in as Excel's value) and D371
(write the edited cells into the original sheet's XML). Tests first: `packages/claudia-computes-io/tests/test_xlsx_real_world.py`
and `test-documents/xlsx/beyond-claudia/excel-today`.

## Round of 2026-11-15 at `078d19d`

All of the day's branches merged (clients, search-ui, file-handling, dock, containers). The report is
`implementation-notes/qa-2026-11-15.md`; the Python gate, the web, layout and client unit tests were clean at
`078d19d`, so everything below was found by running the end-to-end tests and by reading.

### UX-40 · The first slide of a new presentation had no name · P2 · fixed 2026-11-15
**Evidence (measured)** with the new `tests/e2e/test_things_have_names.py`: the slide an empty presentation starts with
is part of the empty model, so no `add_slide` named it (D550); the next slide got the first free name, "Slide 1", and
the tab of the unnamed one says "Slide 1" by its place. **Fix:** the server names what an empty document holds in the
same `Setup` entry that sets its language, in the maker's language (`thing_names.naming_steps`, `app._set_up`). Test
first: `test_server_setup.py::test_a_new_decks_first_slide_has_a_name_in_its_makers_language`; in the browser,
`web/e2e/dock.cjs`.

### UX-41 · Paragraphs of a text could not be tagged · P2 · fixed 2026-11-15
Reported by the owner. **Fix (D554):** a paragraph is a thing (`TextModel.block_names`, state schema 11; kinds
`heading`, `item`, `paragraph`), named when first pointed at (`name_thing`); `#` offers the named paragraphs, the
headings and the caret's paragraph; Edit ▸ Reference in Chat tags the caret's paragraph.

### CODE-23 · The neutralino shells' menus were stale · P2 · fixed 2026-11-15
**Evidence (measured):** `tools/generate_menu.py --all --check` failed in `clients/windows` and `clients/macos`: the
containers merge added Insert ▸ Container (LaTeX, Mermaid, Typst) to the manifest and nobody regenerated, so CI's
`windows-client` job is red on `main`. **Fix:** regenerated; `scripts/check_debt.py` now runs the check as `menus
windows` and `menus macos`, so the gate on a laptop says it before a push (`tests/test_check_debt.py`).

### CODE-24 · `add_object` failed inside on kinds it cannot make · P3 · fixed 2026-11-15
**Evidence (measured):** `add_object` with `kind: "rendered"` (or `"diagram"`) passed the check against
`OBJECT_KINDS` and failed with a `KeyError` on the style of the kind. **Fix:** only text and shape are made there; the
others are refused with where they come from. Test: `test_server_creates.py`.

### PROC-23 · The browser tests on `main` were red after the dock merge · P1 · fixed 2026-11-15
**Evidence (measured)** against servers started as CI starts them: `demo.cjs` and `composes.cjs` looked for the chat box
as an `input`, which `ChatInput.vue` (a `contenteditable` combobox) replaced; `keys.cjs` expected creates' View menu
without Replay History…. `details.cjs` (D530) was never run anywhere but on the branch. **Fix:** the selectors and the
expected menu; `e2e:details` and the new `e2e:dock` are npm scripts and CI steps. All other web e2e scripts, the
Windows and macOS shell scripts and `tests/e2e` passed.

### DOC-03 · The decision log contradicts itself in places · P3 · fixed 2026-11-17
**Read:** current decisions that later current ones overrule without a supersession: D2 (each app its own doc server,
a GTK client) against D430, D445, D42, D156; D84 (a server hosts one app) against D430; D115 (a new port at every start)
against D504; D44 (File, Edit, Tools, Help) against D120; D242 (checked from `/api/docs`) against D444. `ranges.md`
listed D300–D319 twice. `_rounds.md` had no entry for the file-handling, dock and containers rounds. **Fixed:** the
`ranges.md` row, the rounds, stale lines in two implementation notes and a stale comment in the Windows client.
**Needs a decision:** whether to mark D2, D44, D84, D115 and D242 superseded (proposed: D84 by D430, D115 by D504, D44
by D120; D2 and D242 partly, with a sentence each).
**Fixed 2026-11-17** in the log audit, the code being the truth: D44, D84 and D115 are superseded as proposed, D2 and D242
carry a sentence each (`implementation-notes/log-audit-2026-11-17.md`).

## Reported 2026-11-15, after `078d19d`

### CODE-26 · Closing a window crashes the macOS app · P1 · fixed 2026-11-15
Reported by the owner with a crash report (macOS 27.2, MacBook Air M1): every click on a window's close button ends
claudia-composes with `EXC_BREAKPOINT (SIGTRAP)`, "BUG IN CLIENT OF LIBDISPATCH: dispatch_sync called on queue already
owned by current thread". **Read** (the crash's stack against Neutralino's v6.8.0 source): `windowShouldClose:` in
`lib/webview/webview.h` → `windowStateChange(WEBVIEW_WINDOW_CLOSE)` → with `exitProcessOnClose: true`, `app::exit()` →
`window::_close()`, which does `dispatch_sync` on the main queue while on the main thread. Neutralino's main of
2026-10-29 is unchanged. Quit (Cmd+Q) is not affected: `app.exit` from the page arrives on Neutralino's server thread.
**Fix (D506):** `exitProcessOnClose: false` in the three macOS configs; the shell page ends the app on `windowClose`
with `app.exit`, like Quit, and registers that listener first. Tests first: `tests/shell-page.test.ts` ("closing the
window"), and `tests/build-shell.test.ts` checks the flag in each config. **Not yet measured** on a Mac: the fix is
checked by the unit tests only; the acceptance is closing each of the three windows with the close button, before and
after a document is open, and the app ending without a crash report. Upstream: worth a Neutralino issue (run the block
directly when already on the main thread).

## Code review of 2026-11-15 at `7994b00`

Owner's request: duplication, separation of concerns, naming, convoluted solutions. Overview, order of work and open
questions: `notes/code-review-2026-11-15.md`. Evidence is **read** at `7994b00` unless it says **measured**.

### CODE-27 · The object methods are written once in the kernel and three times on the wire · P2 · fixed 2026-11-19
`claudia_core.objects` says an app "does not bring its own copy of place-an-object, take-it-away, stack-it, size-it"
(D177), and in the kernel that holds. One layer up it does not: `add_image`, `describe_object`, `move_object`,
`resize_object`, `rotate_object` and `remove_object` are written per app in `claudia_server/computes.py` (786–870),
`creates.py` (129–210) and partly `composes.py` (495–520). The bodies are the same; only the anchor
(`CellAnchor`, `SlideAnchor`, `BlockAnchor`) and the container check differ. Around them: `_rev(ctx)` three times
(computes 501, composes 137, creates 110); a fresh-id generator in `creates._fresh(prefix, taken)` (115), a copy of it
in `rendered.py` (115), and four single-prefix copies in `computes.py` (214–248); "execute, then answer the revision"
spelt out 25 times in `computes.py` where `creates.py` has `_done` (124). The apps also register methods two ways
(decorators in computes and composes, `_add_*_methods(table)` in creates).
**Recommendation:** one `claudia_server/object_methods.py` on the model of `search_methods.py`: an app supplies a
small adapter (anchor from the request's parameters, which container it is in) and the shared handlers are registered
once on its table. `fresh_id(prefix, taken)` and `done(ctx, command, base, **extra)` live there too. Test first: one
parametrised test that runs the six methods against all three apps.
**Fixed on the server (2026-11-15):** `claudia_server/object_methods.py` registers `images`, `add_image`,
`describe_object`, `move_object`, `resize_object`, `rotate_object` and `remove_object` once; each app gives a
`Placement` (`CELLS`, `ON_SLIDE`, `IN_TEXT`), which `add_rendering_methods` takes too. `wire.py` holds `fresh_id`,
`done` and `current_revision` (six, three and three copies before). Tests first: `tests/test_server_object_methods.py`
holds every app's wire words for these methods and runs one object through all of them in each app; it failed for
composes, which now has `add_image` and `describe_object` on the wire. **Still open:** composes' menu entries and
screens for them (Edit ▸ Image…, Format ▸ Describe…), to be agreed as mock-ups first; the web sessions' copies
(CODE-35).
**Re-checked 2026-11-20 at `f34365f`.** composes has Edit ▸ Image… (`02bfc03`, 2026-11-17, one import dialog for the
three apps) and Format ▸ Name & describe…, Ctrl+Alt+D (`467614e`, 2026-11-19, D1317).

### CODE-33 · `claudia-client` is a package no client uses · P3 · fixed 2026-11-16
"What every client of a Claudia server shares": `TlsPolicy`. Only its own tests import it. The Linux shell cannot
(`clients/linux/README.md`, point 3: it needs Python 3.14 and `claudia-core`) and has its own `trust.py` and
`x509.py`; the other clients are TypeScript. But `claudia_client/trust.py` imports only the standard library: the
`claudia-core` dependency in its `pyproject.toml` is unused, and it is exactly what keeps the shell from using it.
**Decision needed:** delete the package, or drop the dependency, target 3.12 and let the Linux shell use it instead of
its own copy.
**Fixed (2026-11-16, D700):** deleted. Each client trusts a server with its own platform's TLS; the Linux shell keeps
its `trust.py` and stays without dependencies.

### CODE-34 · Atomic writes are written seven times; five lack the Windows retry · P3 · fixed 2026-11-16
`state._replace` (`claudia_server/state.py` 65) and `journal._replace` (`claudia_container/journal.py` 171) retry
`os.replace` on Windows, where antivirus and indexing hold just-written files. The plain `os.replace` in
`claudia_fonts/starter.py` (107), `claudia_fonts/webfonts.py` (65), `claudia_server/hyphenation.py` (206) and
`claudia_typeset/cache.py` (64) runs in the same server, which the Windows client starts, so those writes can fail
the way the other two did. Separately, `starter.py` and `hyphenation.py` share `FetchError`, `read_lock`, `_download`,
`_write` and `fetch` nearly verbatim (pinned downloads checked against a lock file).
**Recommendation:** `write_atomically(path, data)` with the retry in one shared place (`claudia_core` or a small
utility module) used by all seven; one pinned-download helper for fonts and hyphenation patterns.
**Fixed (2026-11-16, D701):** a new package, `claudia-file-writer` (not `claudia_core`: the kernel does no I/O). Every
writer of the server uses it, the container's document file (an eighth copy) included; `trust.py` went with
`claudia-client` (D700). The retry runs in the Linux tests too (a fake `replace`). Two things the count missed: the
fetches run only when an operator asks, so the real Windows exposure was the web font cache and the typeset cache; and
a web font file being sent is held open on Windows longer than any retry, so it is written once (`write_once`),
finding it there being success. `starter.py` and `hyphenation.py` share `fetch_pinned`.

### CODE-35 · The web sessions repeat their write call 57 times and three shared methods · P3 · fixed
`(await this.attempt('<method>', { …, base: this.state.revision })) !== false` appears 24 times in `lib/session.ts`,
16 in `text-session.ts`, 15 in `slide-session.ts` and 2 in `base-session.ts`. `replacePalette` and `checkCss` exist
in all three sessions (identical in computes and creates). composes' session checks `denied()` and wraps writes in
`act()`; the other two do neither.
**Recommendation:** `protected write(method, params)` in `BaseSession` that adds `base` and answers a boolean; palette
and CSS checks moved into `BaseSession`; one write path for all three, or a comment saying why composes differs.

### CODE-36 · `localStorage` is guarded six times over · P3 · fixed
`safeStorage()` is defined in `lib/ai-mode.ts` (35), `server-bookmarks.ts` (21), `admin-session.ts` (37),
`show-prefs.ts` (25), `grid.ts` (27) and `theme.ts` (39); `OpenDialog.vue`, `TextWorkspace.vue`, `StyleSpec.vue`,
`locale.ts` and `mine.ts` have their own try/catch, and `remembered()` exists three times with different signatures (`OpenDialog.vue`, `TextWorkspace.vue`, `StyleSpec.vue`).
**Recommendation:** `lib/storage.ts` with `safeStorage()` and `remembered(key, allowed, fallback)`.

### CODE-37 · Two image dialogs that differ in one prop · P3 · fixed
`ImageImportDialog.vue` (creates) and `SheetImageImportDialog.vue` (computes) are the same 160 lines, CSS included;
they differ in the session type and in `frameFor` versus `anchorFor`. The first one's header comment still says
"Insert ▸ Image"; the menu entry is Edit ▸ Image… (`manifest.py` 1020).
**Recommendation:** one dialog with a `place(data) => Promise<string | null>` prop each app supplies.

### CODE-40 · An orphaned build file in the macOS creates app · P3 · fixed 2026-11-15
`clients/macos/apps/creates/inject/claudia-bridge.js` (16 KB) is an esbuild bundle of `src/menu.ts`, `src/page-bridge.ts`,
`src/file-dialog.ts` and `src/inject-entry.ts`; the last three no longer exist, and no config, script, test or source
names the file. composes and computes have no such folder. It is the leftover of the superseded D159 adapter.
**Recommendation:** delete it once a build of the creates bundle confirms nothing picks it up.
**Fixed (2026-11-15):** not carried over into `clients/neutralino/` (D660); the creates build and its tests pass without it.

### CODE-42 · Exports named a generic font family by a font Claudia does not show · P3 · fixed 2026-11-16
**Measured** (found while building E3.13 a and b): a third copy of the generic families,
`claudia_composes_io._style_look._GENERIC`, wrote a style whose font is `serif`, `sans-serif` or `monospace` into
docx and odt as Liberation Serif, Sans and Mono; `system-ui` was skipped for the next family and `ui-monospace` was
written as a font name. computes wrote the first family as it was, so `serif` or `system-ui` became a font name in xlsx
and ods. Claudia shows and prints those styles in Fraunces, Inter and JetBrains Mono (D905), so the exported file
looked different from what the person saw. Small in practice: only styles whose list starts with a generic family.
**Fixed (2026-11-16, branch `font-server-ui`):** the table moved into the kernel (`claudia_core.stand_ins`: generic
fonts, CSS names for a generic family, same-width stand-ins); both exporters call `file_font`; `claudia-fonts` and the
layout library's generated copy read the same table. Tests on the shared sample `test-documents/xlsx/stand-in-fonts`
(`generic_families`) for docx, odt, xlsx, ods and print (`implementation-notes/e3-13-font-stand-ins.md`).

### CODE-43 · docx and odt import ignored the file's fonts and reported no loss · P2 · fixed 2026-11-16
**Measured** (found while building E3.13 a and b, reported as bug 1): `docx_to_text` and `odt_to_text` read no font,
so every imported text showed in the app's own fonts, and `docx_import_losses` / `odt_import_losses` said nothing
about it. Exactly the case E3.13 is about: a Word file in Arial came in as Inter.
**Fixed (2026-11-16, branch `font-server-ui`):** both importers give Body text, Title, the headings and Quote the font
their style has in the file (docx: own or theme font along `basedOn` and the document defaults; odt: font face or
`fo:font-family` along the parents and the default style), as `css_family` makes it; the exporters write it back. New
in the libraries: `claudia_opc_io.ThemeFonts`, `claudia_odf_io.font_faces` and `font_of`. Tests on
`test-documents/docx/` and `odt/stand-in-fonts`.

### CODE-44 · pptx and odp import did not read fonts · P2 · fixed 2026-11-16
**Measured** (reported as bug 2): `pptx_to_slides` and `odp_to_slides` read no font, and a run or span naming one was
reported as `formatting`. A deck in Arial and Georgia came in as Inter.
**Fixed (2026-11-16, branch `font-server-ui`):** Body text takes the deck's body font (theme minor font; odp: default
style of drawn things); a box in another font gets a style of its own based on Body text, named by the font until
somebody names it. `slides_to_pptx`, `slides_to_odp` and `apply_edits_to_odp` write the fonts. A font is no loss;
words in two fonts in one box are `formatting`. Tests on `test-documents/pptx/` and `odp/stand-in-fonts`. **Left:**
placeholders of a pptx are not imported at all (reported separately).

### CODE-46 · The slides importers do not read text size and colour, so most boxes are a `look` loss · P2 · fixed 2026-11-17
**Measured** (reported as bug B, size 2): `pptx_to_slides` and `odp_to_slides` read the words and (since CODE-44) the
font of a box, not its size or colour, so a box with PowerPoint's 18 points or a coloured title comes in as Body text
and is reported as `look`. **Acceptance:** sizes and colours of the stand-in-fonts sample's boxes come in as the
styles' `font-size` and `color` (a provisional style per look, as for fonts) and are no loss.
**Re-checked 2026-11-20 at `f34365f`.** `_pptx_looks.read_look` reads `sz` and the run's `solidFill`, `_odp_looks` reads
`fo:font-size` and `fo:color`; the look book makes styles of them (D467). Placeholders are still not read (CODE-45).

### CODE-48 · After naming the first administrator, the server settings stayed on the setup form · P3 · fixed 2026-11-17
**Measured** (found while building Server settings ▸ Fonts, reported to the owner as bug D, size 3): `AdminApp.vue`
chose the setup form from the status read when the page loaded (`administrator: null`) and never read it again, so
after "Create administrator" signed the new administrator in, the form stayed until the page was reloaded. Every new
server is set up this way.
**Fixed (2026-11-17, branch `font-server-ui`):** `adminScreen` (`web/app/lib/admin-api.ts`) chooses the screen, and
somebody signed in always sees the settings; once somebody is signed in, signing out asks who signs in instead of
offering the setup again. Tests in `tests/admin-api.test.ts`; `e2e/admin-fonts.cjs` names the first administrator on
a new server and goes on without a reload.

### CODE-49 · Add fonts… stayed blocked for 30 minutes after too many files were chosen · P2 · fixed 2026-11-17
**Measured** (by the owner on 2026-11-17, reported as bug E, size 2): the dialog sent the chosen files one by one,
so choosing too many filled the server's room for waiting files (64 files or 128 MB) before the refusal came. Nothing
let go of them: not "Start again", not Cancel, not closing the dialog. Every later try, even with one font, was
refused with "too many fonts are waiting to be added" until they ran out after 30 minutes or the server restarted.
**Fixed (2026-11-17, branch `font-server-ui`):** the page sends the limits (`limits`) and the dialog says them before
anything is sent; a failed upload, "Start again", Cancel and closing let go of the held files
(`DELETE /api/admin/fonts/files`); the server holds files per administrator, so one person's leftovers never block
another; the refusal names the limits and what to do. Tests in `test_server_admin_fonts.py` and
`tests/admin-fonts.test.ts`; `e2e/admin-fonts.cjs` chooses 65 files (refused before sending) and starts again (let go).

### CODE-50 · LaTeX formulas ignored fonts added while the server ran · P2 · fixed 2026-11-17
**Measured** (by the owner on 2026-11-17, then reproduced): after adding the Latin Modern fonts under Server settings ▸
Fonts, a LaTeX container still said the font was missing. `FontService.reload()` makes a new `Catalogue`, but the
LaTeX plugin (and the typesetter it builds, with its fontconfig) kept the one it was made with at server start. The
fonts page listed Latin Modern Roman; the container's own list did not have it. The Fonts page itself said LaTeX
would use added fonts "after the server restarts".
**Fixed (2026-11-17, branch `font-server-ui`):** `builtin_registry` and `LatexPlugin` take a function that gives the
catalogue; the plugin asks on every job and makes a new typesetter when the catalogue changed. The server passes
`lambda: fonts.catalogue`; the page no longer mentions a restart. claudia-render 0.2.0 (API change, 0.x). Tests:
`test_render_latex_fonts.py` (no TeX needed) and `test_server_fonts_latex.py` (adds Latin Modern through the page's own
`add_collection`, reloads, and sets a formula with the real XeLaTeX).
**Which files LaTeX needs:** a font of the family "Latin Modern Roman" (the family name is what counts; every design
size, `lmroman5` to `lmroman12`, has it; at least `lmroman10-regular.otf`, for bold and italic also
`lmroman10-bold.otf`, `lmroman10-italic.otf`, `lmroman10-bolditalic.otf`) and the math font `latinmodern-math.otf`
(in TeX Live under `fonts/opentype/public/lm-math/`). `lmsans`, `lmmono` and `lmromancaps` are other families.

### CODE-51 · A container whose picture was never made stayed on "Drawing…" for ever · P2 · fixed 2026-11-17
**Measured** (by the owner on 2026-11-17, reproduced in `test_server_rendering_jobs.py`): a picture is made only when a
container's text changes (`Hub._schedule_render`). A container that never got one (the tool failed, a font was
missing, the server stopped first) was saved without it, and opening the document again drew nothing. The client says
"Drawing…" for a container with no picture and no outcome, and the outcome (`render_result`) was an event only: a
window that joined later never heard that the try had failed.
**Fixed (2026-11-17, branch `font-server-ui`):** a loaded document draws each container that has text and no picture
(`HostedDocument.render_unfinished`, called when the hub opens it); the last outcome of each container is kept and
sent with `renderings` (`outcome`, additive), so a window that joins later says "could not draw it" with the reason.
A new text clears the old outcome. A container with a picture is left alone. Tests: `test_server_rendering_jobs.py`
(six), `tests/rendering.test.ts`.

### CODE-52 · A TeX error was cut at 79 characters · P3 · fixed 2026-11-17
**Measured** (reproduced with the real XeLaTeX): TeX cuts a line of its log at 79 characters and goes on in the next
line; `parse_log` took the first line only, so a container said "Package fontspec Error: The font \"Latin Modern Roman\"
cannot be f" or just "Fatal Package", which is why the owner could not tell that the `xetex` program was set where
`xelatex` belongs ("Fatal Package fontspec Error: The fontspec package requires either XeTeX or LuaTeX").
**Fixed (2026-11-17, branch `font-server-ui`):** the engine runs with `max_print_line` set high and `parse_log` joins the
lines a message goes on in (the lines that begin with the package's name in brackets, and the line after one cut at the
width). Tests: `test_typeset_source.py` (real samples), `test_typeset_engine.py`, `test_typeset_real.py`.

### CODE-54 · A finished picture is kept without the fonts in its key · P3 · fixed
**Read** (`RenderService.render`): the key of the cache of pictures has the source, settings and the tools, not the font
catalogue. The typesetter's own cache has the catalogue digest, but the service's cache answers first. After a font of
the same family and style is replaced (or added in front of a stand-in), a formula drawn earlier is still shown as it
was drawn until the cache is cleared. Recommendation: a plugin may give a `cache_token()` (the LaTeX plugin gives the
catalogue digest) that goes into the key. Acceptance: draw, replace a font, draw again: a new picture.

### CODE-55 · A tool path changed in Server settings was used only after a restart · P2 · fixed 2026-11-17

Found: an administrator set `xetex` instead of `xelatex`, corrected it, and the container still failed until the
server was restarted. Cause: `cli._renderings` copied the typeset paths into the `ToolRegistry` once at start, and the
registry also kept every tool it had found. Fix: the registry takes a function for its table, asks it on every use and
forgets what it found when the table changed; the server passes the live settings. Test: a tool found under the old
setting is not used after the setting changes; the server's table follows `settings.typeset`. Open: `rsvg_convert`
(`render.tools`, not editable in Server settings) is still read at start; Server settings has no check that the
program is a LaTeX engine (`xetex` is not one).
## Reported 2026-11-17, found while building the text structure (step D)

### CODE-56 · A new sheet can get the id of a removed sheet · P3 · fixed
**Read** at `5dbccde9`: `_fresh_sheet_id` in `claudia_server/computes.py` (used by `add_sheet` and `define_pivot` with
a new sheet) starts counting at the number of sheets, so an id that a removed sheet had is free again. Sheets `s1`,
`s2`, `s3`; Ann removes `s3`; Ben adds a sheet, which is `s3`; Ann's undo of her removal brings back a second `s3`
(or is refused), and history entries that name the old `s3` now mean Ben's sheet. Objects had the same flaw and were
fixed on `main` with `wire.fresh_id` (bug 5 of the text-structure work, 2026-11-16).
**Acceptance (the test to write first):** add three sheets, remove the last, add one: the new id is not the removed
one, and undoing the removal brings the removed sheet back beside the new one.
**Fix:** take sheet ids from `wire.fresh_id` (or a counter in the workbook that never goes down), as objects do.

### CODE-57 · Undoing typing after an undone delete that cut into it removes the wrong characters · P2 · fixed 2026-11-17
**Found** while building step G (typing in text boxes); older than it, in composes and creates alike. "a note"; Ben
types " short" after the "a"; he deletes "a " (which takes the start of his typing with it), undoes that, then undoes
his typing: "a sote". `Document._step` followed the undo through every later step, the delete and its own undo too;
a delete loses where inside the cut words a span began, so putting them back moved the span to the wrong place.
**Acceptance:** `test_undoing_typing_after_an_undone_delete_that_cut_into_it_takes_out_exactly_the_typing` (creates
and composes): the second undo gives "a note", and a redo gives "a short note" again.
**Fix:** a step undone (or redone) by the very next entry of the log is left out with that entry when an older step is
followed forward (`document._standing`): the two together changed nothing.

## Website

### WEB-02 · Download buttons are `#` placeholders · P3 · closed

---

## Round of 2026-11-17 (stabilisation, `main` at `f150f0d`)

### PROC-24 · `main` was red after the merge of all branches · P1 · fixed 2026-11-17
Two tests failed: `test_backlog` (story id E3.13 used by the font story and by the redaction screens) and
`test_decision_log` (D730–D735 numbered twice: Windows packaging and another branch). **Fix:** the redaction screens are
E3.14, the Windows decisions are D740–D745 in every file that names them (workflow, packaging, clients, tests, tasks).
**Process.** A merge of several branches needs `scripts/check_debt.py --fast` before it is pushed; number clashes are
the typical result of parallel branches, so `ranges.md` should hand each branch its own range up front.

### PROC-25 · The demo deployment was not gated on CI · P2 · fixed 2026-11-17
`deploy-demo.yml` ran on the image workflow, so a red `main` still went live. **Fix:** it now runs on `workflow_run` of
`CI` (success only) and waits for the image with a retry. `tests/test_ci_workflow.py` pins both.

### PROC-26 · No dependabot · P3 · fixed 2026-11-17
`.github/dependabot.yml` watches uv, npm (web, layout, neutralino), the Dockerfile and the actions; a test fails when a
lockfile is added that is not watched.

### PROC-27 · Supply chain in CI · P2 · fixed 2026-11-17 (D762)
Actions were referenced by tag; the image workflow tagged `latest` before CI was green; no CodeQL, no `pip-audit` (SEC-08).
**Fixed.** All 44 `uses:` of other people's actions are `@<sha> # v<version>` (the latest release of the major version
they followed); `promote-image.yml` points `:latest` and `:main` at the commit's image after a green CI (`docker.yml` now
pushes `sha-…` and the release tags only); `codeql.yml` (Python, TypeScript); `pip-audit` job in `ci.yml`.
Tests: `tests/test_ci_workflow.py` (pins, tags, promotion, CodeQL, pip-audit).
**Not seen:** the first runs. Needs on GitHub: Code scanning enabled, CodeQL's "default setup" off. Open from here:
`signpath/github-action-submit-signing-request` pinned to v1.3 (the major it used); the workflows could move to the
newer majors (checkout 7, setup-node 7, setup-uv 9, …) through dependabot's pull requests, one grouped PR a week.

### CODE-58 · The creates exporters drop style properties without saying so · P2 · fixed 2026-11-17 (D760)
`StyleDef.css` of a creates style may hold `border-left`, `padding-left`, `line-height`, `letter-spacing`; the pptx and
odp exporters write size, colour, alignment, family, weight and background only (`_styling.py`), yet `_unwritten.py`
lists `styles` as written, so `pptx_export_losses` and `odp_export_losses` both return `()` for a model with those
properties (probe 2026-11-17). The composes exporters do write border, padding and spacing, so the two apps differ.
**Fix.** Either map the properties (pptx `a:lnSpc`, `a:ln`, insets `lIns`; odp `fo:` equivalents) or make `styles` a
partial facet and report each unwritten property under a loss code. **Acceptance.** A bordered, padded style exports
with a loss entry naming the property, or is written and read back unchanged.
**Fixed (D760): reported.** `style-property` is a loss, with the property as detail and the number of objects as count,
judged against the built-in defaults (`_styling.unwritten_properties`, tests `test_unwritten_styles.py`). Not done:
writing the properties (the list of losses is what is left to map).

### CODE-60 · Drift: facts written twice and drawn in one place only · P2 · fixed 2026-11-17 (D761)
(1) The web has its own list of built-in style ids and `'body-text'` literals while `claudia_composes.model.BUILTIN_STYLES`
and the creates styles are the source; (2) `layout/src/apps/objects.ts` `VisualObject.kind` has no `rendered`, which the
server allows (CODE-24); (3) `TextEditor.vue` draws list leader dots in CSS while the display list and the exporters
differ. **Fix.** The server sends flags with the style list (built-in, heading level, default) and the web reads them;
the kind set comes from the generated layout fixtures (`scripts/generate_layout_fixtures.py`) like the headings
(`test_one_source_of_headings.py`). **Acceptance.** A test that fails when a kind or built-in style id exists in only one place.
**Fixed (D761).** (1) `scripts/generate_style_ids.py` writes `layout/src/styles.generated.ts` (each app's default style,
the style of a shape's words); layout and web import it; `tests/test_style_ids_generated.py` refuses the literals.
(2) The layout has `ObjectKind` (= `claudia_core.OBJECT_KINDS`, `tests/test_object_kinds_agree.py`) and prints a
`rendered` object as its picture, or leaves it out; the web's two copies of that rule are gone, and the web types import
`ObjectKind`. (3) `layout/src/text/leader.ts` has the gap, step and size of the dots once; the printed pages use it and
the screen draws the leader with `leaderCss` (the editor's was 0.4 em and a dotted border, the agenda's 0.3 em: both
now as the pages draw them). **Left:** the Format menu names three called-out styles (CODE-63); the exporters' name
tables stay as they are (they map to other programs' names).

### CODE-61 · Stale backlog statuses · P3 · fixed
E9.30, E10.21 and probably E9.31 say open where code and tests exist. **Fix.** Check each against the tests it names and
set its status; `tests/test_backlog.py` could require a test path in every story marked done.
**Re-checked 2026-11-20 at `f34365f`.** E9.30 and E9.31 say `done`, E10.21 `in-progress`. The test that a story marked
done names its tests is not built.

### CODE-64 · The browser editor does not draw the text wrap · P2 · fixed 2026-11-18
The engine lays out the lines round the objects for print and View ▸ Page (D1062). The flowing editor view
(`TextEditor.vue`, contenteditable) cannot: the browser lays out its lines. A new picture, shape or box defaults to
*above and below* (D1061), so in the flowing view it overlaps words that print beside or around it.
**Fix.** Stage 2 of D1062: either put the editor on the engine's rows in a mode of its own, or give the browser the
same exclusions with a CSS `shape-outside` float per object. **Until then** decide whether new objects default to
*over* in the flowing view. **Acceptance.** An object with *around* shows the same line breaks on screen as in the print preview.
**Fixed** with one float per object (D1068), checked in a real Chrome (`npm run e2e:composes-wrap`). What the browser's floats cannot do is in D1068.

### CODE-65 · `dx`/`dy` of an object is not exported · P2 · fixed 2026-11-18
`composes_io` writes the anchor character and the wrap, not the offset an object has been moved by. **Fix.** DOCX
`wp:posOffset`, ODF `svg:x`/`svg:y` with `text:anchor-type="char"`; import the same. **Acceptance.** Round trip keeps the offset within one pixel.
**Fixed** (D1067): round trips for text boxes and pictures in every wrap mode, rotated pictures and a kept file's move; the positions were checked by rendering with LibreOffice.

### UX-44 · Blinking dots ignored reduced motion · P3 · fixed 2026-11-17
`SidePanel.vue` `.dots i` now stops animating under `prefers-reduced-motion: reduce` (WCAG 2.3.3).

---

## Round of 2026-11-19 (object interaction, branch `object-interaction`, D1221–D1231)

### CODE-67 · The pictures of an XLSX or ODS are not read into the model · P3 · fixed 2026-11-24 (D1478)
A picture in an imported workbook stays in the file untouched and is counted as `picture` on import, but computes does not
show or select it. **Fix.** Read `xdr:pic` / `draw:image` frames (size from the anchor and the widths and heights the sheet
has, as for charts; `rot`, `descr`, `name`) as image objects with the asset decoded from the media part, as `file_charts`
does for charts. **Acceptance.** An imported picture is on the sheet, has the file's size and turn, and writes back to the
same place (`test_pictures.py`, a round trip for each format). Found while building D1233. **Fixed** on
`e6-31-slides-in-computes` (E6.31 step 5b, D1478): `xlsx_pictures.file_pictures` and `ods_pictures.file_pictures`, on
sheets and on slide tabs; an edit of a kept file keeps them where they are (a picture moved or changed in computes is
still reported as `object` until the patch learns pictures, CODE-66).

### Second list of 2026-11-19: every open point of `object-interaction`

Entered at the owner's request, from the decision log, the contract note and the delivery reports of the branch.
Evidence is **read** unless it says otherwise; none of these was run in a browser (see PROC-28).

### CODE-69 · A shape's text is a plain string · P3 · superseded
The shared object layer keeps a shape's text as `str` (`implementation-notes-shared-object-layer.md`, "Not done"). Promoting
it to composes' `Block` would give it styles and authorship, but needs an overflow policy per host (a paragraph in a fixed
box cannot push anything down). **Acceptance.** A shape's paragraph has a style and a run with an author in all three apps;
an overflowing box shows its overflow by the host's rule (clip or grow), tested per host.

### CODE-71 · The context menu types its key hints by hand · P3 · fixed
`web/app/lib/object-menu.ts` writes "Enter", "Ctrl+X", "Ctrl+C" and "Del" as strings where the other entries use `hintOf`; the manifest owns the keys
(`keys.generated.ts`). The two can drift, as the missing Delete entry shows (UX-47). **Fix.** Hints come from the generated
table by action id. **Acceptance.** A unit test fails when a hint differs from the manifest's key.

### PROC-28 · `objects.cjs` has never run · P2 · fixed 2026-11-20
D1231 wrote `web/e2e/objects.cjs` (and its guard `tests/test_object_kinds_agree.py`, which runs) and wired it into
`npm run e2e:objects` and CI; the sandbox it was written in has no browser, so no step of it has run, and the table step
and the Rotate steps of patches 9–10 are as untested. **Acceptance.** `npm run e2e:objects` is green on a machine with a
browser; every red step is a bug of this list or a new one, entered here.
**Re-checked 2026-11-20 at `f34365f`.** `objects.cjs` ran first on 2026-11-20 (branch `fix-table-exit-object-sizes`):
one stale step of its own (`rotateOff`) was fixed there; steps 1–4 pass in computes and creates; what still fails is the
app's: UX-56 (creates), UX-57 (computes), UX-58 (composes).

### PROC-29 · The holder's outline and name tag are not asserted · P3 · new, open
Step 8 of the battery (D1231: a second window sees the holder's outline and name tag while the object is selected, no drag
live, only the result, D1223) asserts only that the object, its removal and its return arrive. **Acceptance.** Two pages,
page 1 selects an object: page 2 shows an outline with page 1's colour and name tag, and page 2's move is refused or waits;
page 1 deselects and the tag goes. For every kind and every app.

### PROC-31 · `po/claudia.pot` goes stale at every merge of `main` · P3 · fixed
Merged onto `main` at `85109b8`, `extract_i18n.py` rewrote 43 lines of `po/claudia.pot`, **all `#:` source references**, no
msgid (measured). The i18n check of `check_debt.py` fails on that, so every merge needs a regeneration commit. **Fix.** Write
the catalogue without locations (`--no-location`) or let the check compare msgids only. **Acceptance.** Merging a branch
that moves a line of a translated file leaves the check green.

### PROC-32 · `claudia-menus.xlsx` is not in the repo · P3 · fixed 2026-11-19
The project says behaviours and keys are kept in `claudiaoffice-log/notes/claudia-menus.xlsx`; the file is not there (the
versions the owner sent in chat were not committed). What the branch changed is in the generated `keyboard-shortcuts.md`
only. Still to enter, from `notes/object-interaction-contract.md` ("For the workbook"): the table rows of the context menu
(D1224), "not for a chart or a table" on *Rotate by…*, the wrap entry (D1225), Format ▸ Rotate in composes and
computes, Delete (UX-47), the table commands in Tools (D1229). **Acceptance.** The workbook is in the repo and a test
compares its key column with the manifest.
**Re-checked 2026-11-20 at `f34365f`.** `claudiaoffice-log/notes/claudia-menus.xlsx` was added in `496b3db` (2026-11-19)
and has been kept up to date by every round since (the keys of D1330–D1334 and D1350–D1352 included). The test that
compares its key column with the manifest is not built.

### PROC-33 · Patches 9–11 failed the lint gate · P3 · fixed 2026-11-19
The last step of the series, the gate on the merged tree, found `ruff` errors (lines over 120 characters in `manifest.py`,
`clients/linux/tests/test_manifest.py` and `tests/test_object_kinds_agree.py`) that earlier steps had not run it
for. Fixed in patch 12. **Lesson, kept as the rule:** `scripts/check_debt.py` runs on the final tree of every series, not per patch.

---

## Round of 2026-11-19 (E2 second round, branch `e2-document-sec`)

### SEC-20 · Behind a proxy every client had the proxy's address · P2 · fixed 2026-11-19
**Evidence (read, then tested).** `Gateway.serve`, the lookup throttle and the upload desk took `client.host` from the socket.
With `--behind-proxy` that is the proxy. **Fix.** D1275: the `X-Forwarded-For` entry the nearest trusted proxy appended
(`--proxy-hops`, default 1). Tests: `test_server_client_address.py`, `test_server_cli.py`, `test_server_uid.py`.
**Not run:** a real proxy in front of a real server.

### SEC-21 · Password-confirming methods hash on the event loop · P2 · fixed 2026-11-19 on branch `e2-document-sec`
**Fixed (D1277).** Hashed in a worker thread behind the cap before the request is handled (`Method.hashes`, `Gateway.prepare`, the one-shot cache in `claudia_container.crypto`). `test_server_password_methods.py` failed first (the other window waited 0.19–0.42 s) and passes (under 50 ms, at most 2 hashing at once).

**Evidence (read).** `Connection.handle` is synchronous and runs in the loop; `SealedDocuments.set_details`,
`delete_document`, `leave`, `change_password`, the owner transfer and the new `sealed_copy` call `unlock` (one Argon2id run)
inside it. Logins are different: `Gateway._hello` runs `verify` in a thread behind the hashing cap (SEC-03). Today a run takes
0.1 to 0.4 s, at the 0.75 s of D1267 every one of these calls stops every connection of the server for that long, and a
person with a password can do it in a loop.
**Fix (proposal).** Make the handlers that take a password asynchronous, or move their hashing to the same thread pool and
cap as the login; with D1266's back-off for wrong passwords. Acceptance: while one of them runs, another connection's
`ping` is answered within 50 ms.

### CODE-72 · `KdfParams`' docstring was wrong · P3 · fixed 2026-11-19
Words only; D1267 says what is true.

### DOC-04 · The versioning page named protocol version 1 · P3 · fixed 2026-11-19
`tests/test_docs_versioning.py` fails when the page and `PROTOCOL_VERSION` differ.

### PROC-34 · The backlog branch broke the story/epic check · P3 · fixed 2026-11-19
The Obsidian project-manager plugin renamed the file after a title change (`e0.3-shells--gtk-with-webkitgtk-6.0-and-neutralino.md`).
The epic names `e0.3-shells-gtk-with-webkitgtk-6-0`; the file name is restored. It will happen again whenever a story title
is edited in Obsidian: `tests/test_backlog.py` is what finds it.

### CODE-73 · File ▸ Download did not write the sealed file · P2 · fixed 2026-11-19
D110 (current since 2026-11-02) and the workbook say Download is the sealed `.claudia` file; the code wrote the
unencrypted content JSON. Built as E2.12. The unencrypted export is now missing from the menus until E2.9 (owner accepted).

### PROC-35 · The e2e tests fail together and pass alone · P3 · fixed 2026-11-19 on branch `e2-document-sec`
**Fixed.** The spec runner's `browser` fixture was session-scoped, so its Playwright kept an event loop open for the rest of the run; it is module-scoped now. `uv run pytest tests/e2e` passes in one run (30 passed, 89 skipped, 2 xfailed). It was not compared with `main`; the cause was in this branch's runner or the one on `main`, which is the same file.

**Evidence.** `CLAUDIA_CHROMIUM=/usr/bin/google-chrome uv run pytest tests/e2e` (one process): `test_greeting.py` (2 tests) and
`test_computes_grid.py` fail with "It looks like you are using Playwright Sync API inside the asyncio loop"; run one file at
a time, all pass (greeting 2, grid 1, names 7). The new `tests/e2e/specs` run on their own (3 passed, 3 skipped).
**Likely cause (read).** `test_documents_between_servers.py` runs first and leaves a running loop. **Acceptance:** the
whole directory passes in one run, as CI runs it (`uv run pytest tests/e2e`). Check on `main` first: it may not be new.

## Verified positives (so nobody "fixes" them)

- The Python gate is genuinely green at `54d1245` on Python 3.14.6: ruff, mypy, vulture, **≈1,321 tests** (8 skipped,
  the Windows-only sandbox ones), Sphinx with warnings as errors, both performance guard suites, and the Linux client's
  own mypy and tests. Web: **195 vitest tests** in 14 files, `vue-tsc` clean.
- The container's cryptography is conservative and correct in shape: Argon2id with bounded parameters read from an
  untrusted file, HKDF with distinct labels per purpose, AES-256-GCM with a fresh random nonce and additional
  authenticated data naming document, domain and position, and a hash chain plus head record that detects a changed,
  swapped, moved or truncated block. Known-answer tests come from RFC 5869, RFC 9106 and the GCM vectors.
- The container reader defends against hostile files: entry count, entry size, total size, compression ratio, name
  pattern, no absolute paths or `..`, never extracting to disk.
- The typesetting sandbox is defended in depth and the defences are *mutation-tested*: weakening `-no-shell-escape`,
  `shell_escape`, `openin_any` or `openout_any` makes six hostile tests fail. 15 hostile-input tests run against the
  real engine.
- The formula engine is incremental and well-indexed: a dependency index with ranges filed by 256-row blocks per
  column, depth-first ordering with an explicit stack (so a 20k-deep chain is fine), cycle detection to `#CIRC!`, and
  `math.fsum` so sparse iteration order cannot change a sum.
- `PEP 758` syntax (`except A, B:`) is used deliberately and is valid on the project's Python 3.14; any tool that
  parses the tree needs 3.14.
- Credentials travel in the first WebSocket frame, never in a URL; the name `ai` is protected Unicode-aware; message
  size, text length, region count and `set_cells` size are limited; slow clients are dropped rather than buffered.

## Not reviewed (and why), round of 2026-11-13
Firefox (no Firefox here; every browser script ran in Chromium 153 only), the Windows and macOS clients on their own
systems (their window scripts ran with Neutralino faked), a screen reader, a real language model, the live demo, the
Docker image (no Docker daemon here: the Dockerfile was read, not built), the print output on paper or in Acrobat.

## Not reviewed (and why), round of 2026-11-12

A real language model (no model could be downloaded here; `./start.sh --ai` was run up to loading a stand-in folder,
which OpenVINO GenAI 2026.4 then refused as expected); Windows and macOS clients (nothing runs them here; the Windows
client is reviewed by reading only); the live demo at demo.claudia-office.de (not reachable from here, so SEC-12 there
is likely, not seen); screen readers; Firefox (the browser scripts ran in Chrome for Testing 153).

## Not reviewed (and why), round of 2026-11-05

The website (out of scope this round); the Neutralino shell (does not exist); a real language model (no model could be
downloaded); Windows and macOS (nothing was run there, and the Windows sandbox layer has still never executed); the
browser e2e scenarios (not run here); screen-reader behaviour (UX-01/02/03 are measured by reading and by script, not
by listening); the history panel's contrast on its dark background; ODF and OOXML (no code exists).

## Method, this round

Cloned `main` at `54d1245`, synced the environment with `uv sync --locked` (Python 3.14.6), ran the full test suite,
ran `scripts/check_debt.py`, installed the web packages and ran vitest and `vue-tsc`, and ran `ruff format --check`.
Read the server's gateway, hub, protocol, computes and composes method tables, the assistant and AI agent, the
container's crypto, container and journal, the calculation engine, the web menu, modal, grid and token files, the
Linux client's notes and manifest, the CI workflow and the quality gate. Wrote and ran three probes: a scaling
benchmark for the grid window and the sheet extent, a WCAG contrast calculation over the real tokens, and an
inspection of the AI's authorisation path. Cross-checked every claim in the implementation notes that asserted a file
or feature exists.

### SEC-23 · Two objects that hold keys printed them in their text · P3 · fixed 2026-11-22 on branch `e2-7-close`
**Fixed.** The key fields of `_Held` (`claudia_server/sealed.py`) and `Renewed` (`claudia_document_file/renewal.py`) are
`field(repr=False)`, as `Unlocked`, `KeyPair` and `PrivateNotesKey` already were. Tests:
`test_server_keys_stay_out_of_logs.py` (the text of `_Held`, and a whole session through the server's door at DEBUG:
create, invite, edits packed on the way, a wrong password, a removal that renews the keys, leaving and coming back; no
key in the log as bytes, hex or base64) and `test_renewal.py::test_what_a_renewal_returns_does_not_show_its_keys_in_its_text`.

**Evidence (read, then measured).** Found while checking E2.7's "keys never appear in logs": no code logs these
objects, so nothing has leaked; the two dataclasses used the default `repr`, which prints every field.

### PROC-36 · A global `ruff` is not the project's · P3 · fixed 2026-11-19
`ruff 0.16.9` outside the project rewrote `except (A, B):` into `except A, B:` in five files and reformatted six others
that were not touched. `pyproject.toml` pins `ruff>=0.6,<0.15` for this reason. Use `uv run ruff`. **Fixed:** rule 5 of
`CONTRIBUTING.md` says so.

### UX-54 · The server settings pages have no keyboard shortcut · P3 · closed
The pages of Server settings (AI model, Typesetting, Fonts, Security, Access & documents) are buttons in a sidebar with no
shortcut, and the menu workbook does not list them. The project asks for a shortcut for every menu entry; these are
navigation, not menu entries, so the owner may want to decide whether the rule covers them.

### UX-55 · A window was not told of its own export · P2 · fixed 2026-11-19
Found by the first end-to-end run of `export-and-record.feature`: the scenario "Ann exports the document without protection"
failed because the History & Chat panel had no line. The server publishes `audit_recorded` to the other windows and not to
the sender; the unit test on the server only looked at another window. **Fixed:** `BaseSession.recorded` reads `audit_log`
again after the window's own export, print or PDF (owners and editors); `web/tests/session.test.ts` has the case.

### PROC-38 · A timing test needs a slower machine than the one it runs on · P3 · fixed 2026-11-21
`test_another_window_is_answered_quickly_while_a_password_is_hashed` first checks that hashing takes longer than 0.15 s, so that
"answered quickly" means something. On a fast machine, with the suite running in parallel, it measured 0.1499 s and failed;
alone it passes. Size 3: the test should set a cost of its own that is slow enough, not read the clock of the machine.

**Fixed 2026-11-21.** It was not only a fast machine under load: on the runners of CI the hash took 0.12 s every time, and the test failed on Linux, Windows and macOS in every run since it was written, which made the job "Python" red. The test now uses `claudia_container.kdf.calibrate` (the server's own measuring, D1267) with the old cost as its floor, aiming for twice the time it needs. The threshold of 0.15 s stays: what it says is the same.

### PROC-39 · The e2e server's output pipe was never read · P2 · fixed
`live.server()` started the server with `stdout=PIPE` and read it only when the server stopped early. A run with enough scenarios
(slice C added six) wrote more than the pipe holds, and the server's next `print` blocked inside the event loop: the next page load
timed out after 30 s. It showed as three failing `test_viewer` scenarios that pass alone. Found by bisecting which module had to
run before them; fixed by writing to a file. Size 2 (it would have hidden every later regression behind a timeout).

---

## Round of 2026-11-20 (tracker update, `main` at `f34365f`)

Every open item was re-checked against `main` at `f34365f` (after the merges of `e1-core`, `e2-document-sec`,
`fix-table-exit-object-sizes` and `fix-stale-tests-caret-drag`). Closed: SEC-08, SEC-11, SEC-17, CODE-13, CODE-27,
CODE-46, CODE-61, UX-37, PROC-28, PROC-32 (each with a line "Re-checked 2026-11-20" in its section). Still open after a
look at the code: SEC-12, PERF-02, PERF-10, CODE-19 (the scan moved to `claudia_file_writer/atomic.py`), CODE-20,
CODE-25, CODE-31, CODE-45, CODE-56, CODE-63, UX-21, UX-27, UX-45 to UX-47, UX-51, CODE-71, PROC-22, PROC-31. The rest
were not re-checked one by one: nothing on `main` names them as fixed. New items below.

### UX-56 · Enter in Rotate by… is taken by the slide in creates · P2 · fixed 2026-11-21
**Measured** (`web/e2e/objects.cjs`, 2026-11-20, while fixing the stale `rotateOff` step): with a text box selected,
Format ▸ Rotate by…, type an angle and press Enter: the key reaches the slide, which starts editing the box's words, and
the angle is not applied. The dialog should own its keys (Enter applies, Esc closes). Keyboard users cannot turn an
object by a given angle in creates. **Acceptance.** `objects.cjs` step "Rotate by…" in creates: Enter applies the angle,
one history entry, the box's words unchanged.

**Fixed 2026-11-21.** The popover sits inside the element that listens for keys, so every key typed in its field bubbled up: Enter began editing, and Backspace or Delete **deleted the selected object**; the arrow keys moved it. The slide and the cell grid (where Enter began a cell edit and so cancelled the form's submit) now leave a key that comes from a dialog inside them to the dialog. `objects.cjs` presses Backspace in the angle field and sees that the object stays (red without the fix), then Enter applies the angle. Both apps.

### UX-57 · The turn handle of a picture does not turn it in computes · P2 · fixed 2026-11-21
**Measured** (`objects.cjs` step 5, 2026-11-20): turning a picture by its turn handle times out waiting for the handle in
computes; steps 1–4 (select, drag, resize handles) pass. Cause not looked into: the handle may be missing for a picture
in a cell, or hidden under the grid. **Acceptance.** `objects.cjs` step 5 passes in computes.

**Fixed 2026-11-21.** The cause was one step earlier: the handles are drawn beside the picture, not inside it, so the `mousedown` that follows the press on a handle was not stopped as the picture's own is, and reached the grid's cell selection. That let go of the picture and selected the cells under the pointer (the screenshot showed D6:D7), so the next step found no turn handle. The wrapper of the handles stops the `mousedown` now.

### UX-58 · A press on a text box moves the caret below it in composes · P3 · fixed 2026-11-21
**Measured** (`objects.cjs` step 1, 2026-11-20): a press on a text box selects it, but the words of the paragraph under
it also take the press and move their caret. D1221: a press on an object is not heard by what lies below. **Acceptance.**
`objects.cjs` step 1 in composes: the caret's place before and after the press is the same.

**Fixed 2026-11-21.** The browser's own action on a press put the selection into the object's markup (the stem of its turn handle), out of every paragraph. A press on an object is now the object's (`preventDefault` on the pointer down), unless its words are being written in.

### UX-59 · Up between paragraphs may be undone by a re-render · P3 · closed
**Measured once** (2026-11-20, `caret.feature` "Up from Second to First"): one run in four ended with the caret still in
the second paragraph. The scenario now waits for the caret to be placed before it presses a key, and has passed since.
The guess, not confirmed: a paragraph saved a moment before re-renders and puts back the caret the browser had just
moved. **Acceptance.** The scenario without its wait passes 20 runs in a row; or the race is shown and fixed in
`TextEditor.vue`.

### PROC-40 · Four spec files run nowhere · P2 · guarded 2026-11-22, three files still wait (see the round of 2026-11-22, E2E guard)
**Measured** (2026-11-20): of the `.feature` files in `claudiaoffice-log/specs`, four are bound by no `scenarios(...)` in
`tests/e2e/specs/` and none of their scenarios has `@unit:`, `@io:` or `@e2e:`: `objects/names.feature` (28 scenarios,
`@pending:e1.13`), `container/requirements.feature` (6, `@pending:e1.9`), `invariants/objects-in-composes.feature` (12),
`computes/pictures-in-files.feature` (5). So they are not even counted as skipped: "all E2E specs pass" says nothing
about them. E1 is merged, so its `@pending` tags are also stale. **Fix.** A test in `tests/` that fails when a feature
file is neither bound nor has a test tag on every scenario; then bind the four (step code first for names and
requirements). **Acceptance.** That test, red today, green after.

### UX-61 · The access secret was called a recovery key · P3 · fixed 2026-11-20
Found while drawing the mock-up for SEC-12. `FirstAdminSetup.vue` said "The access secret you set earlier stays as a
recovery key — only needed if every administrator is ever locked out", and the hint under Access & documents began "A
recovery key, not needed day to day". The server has no recovery of administrators at all (today only deleting
`admins.json` in the state folder brings back the first-administrator page), and nobody signs in with the access
secret: it lets people make documents and read their list. **Fixed:** the setup page says to keep the password safe
and that only someone with access to the computer the server runs on can name a new first administrator (true now, and
with SEC-12's reset); the hint says what the secret does. German translations included. **Test:**
`web/tests/admin-wording.test.ts` (scenarios in `specs/server/administrators.feature`).

## Round of 2026-11-21 (the red CI after SEC-12, `main` at `2fc8b1b`)

The jobs "Python" (three systems) and "End to end (Chromium)" had been red since 2026-11-17 and 2026-11-20. Python had one cause (PROC-38). The end-to-end job was red because each first failure hid the one behind it: the Python step failed first, then `objects.cjs`, and the scripts after it had not run in CI for days. All of them were run on one computer in CI's order, with CI's fonts and hyphenation, and all pass now; the Python suite of `tests/e2e` too.

### UX-62 · ← and → did nothing on a selected object in composes · P3 · fixed 2026-11-21
The contract (`object-interaction-contract.md`, Arrow keys) says the arrow keys nudge a selected object and that in composes ↑↓ hang it from the previous or next paragraph and ←→ change its offset. ↑↓ were built; ←→ were not, and `objects.cjs` step 6 ("an arrow key nudges it") was red for composes. **Fixed.** ←→ move the object off the character it hangs from by 10 units, with Shift by 1, as in creates (D1390); the step is one constant for both apps now (`NUDGE`, `NUDGE_FINE` in `lib/geometry.ts`).

### PROC-41 · A launcher's server outlives the test that started it · P3 · fixed 2026-11-21
**Found** while reporting SEC-12 (a `claudia_server` was still there after the run of `tests/e2e`, with fonts and hyphenation folders): `test_computes_grid.py` starts `scripts/start.py`, which starts the server as its child, and killed only the launcher. **Fixed.** The process group is killed. After the run nothing is left.

### PROC-42 · The CI step for the Fonts script had no setup code · P2 · fixed 2026-11-21
My change for SEC-12 made the first administrator ask for the server's setup code. `scripts/run_e2e.py` was given it, the step "Server settings ▸ Fonts" of `ci.yml` was not: it would have been the next red step. **Fixed.** The step reads the code from `state-8768/admin/setup-code` (the file the server writes at its start).

### PROC-43 · Four stale lines in `objects.cjs` · P2 · fixed 2026-11-21
Behind UX-56 to UX-58 the script itself was out of date in four places, all made right **by the contract, not by the app's luck**: (1) *Proportions kept* was asked of every shape; a Rectangle has no aspect and may change its proportions (`null` in `shapes.py`), and creates only passed because its 3:2 shape moved by 2.6 %, under the 3 % allowed. It is asked of what shows corner handles only. (2) A table's menu is called "Table menu" (D1228, translated), not "Object menu". (3) `editable` for creates said every kind has words; a picture has none (D1225), and its menu already agreed. (4) After Delete the object leaves the screen at once and its history entry comes with the answer: the script waits for it (it failed one run in six). Business outcomes are as before.

## Round of 2026-11-21 (architecture improvements, branch `architecture-improvements`)

### CODE-75 · A viewer's change was sent in computes, and in creates only sometimes refused first · P3 · size 3 · fixed 2026-11-21
**Found** in the architecture review: composes refused every change of someone who may only look before sending it
(`denied()`, 33 places), creates checked `readOnly` in 9 places, computes in none, so a viewer's change in a workbook
went to the server and came back as `forbidden`. The words a person saw were the same; the round trip, the places that
were left out and the difference between the apps were not (the clients must not differ in function). Evidence: read,
then **measured**: `web/tests/object-layer-session.test.ts` fails on `main` for computes and creates. **Fixed.** Every
change goes through `BaseSession.write()`, which refuses before anything is sent (D1432). Escaped because: missing test
(each app's session was tested on its own).

### CODE-76 · The sheet session did not take in outlines · P3 · size 3 · fixed 2026-11-21
**Found** by the same test: the `shape` event was reduced by the text and the slide session, not by the sheet's. **Fixed**
with the one reducer of D1432. Escaped because: missing test (three copies of the reducer, each tested where it was).

### DOC-05 · The docs build failed on the asset store's type parameter · P3 · size 3 · fixed 2026-11-21
**Found** when the gate was run before the holder slice of E1.18: `docs` failed with ten warnings since `8874e30a` ("A
typed read-back in the asset store"), which made the store generic (`AssetStore[T: Asset]`). Sphinx links every type
in a signature (`nitpicky`), and `T` and the module's own protocol `Asset` are not documented classes. Evidence:
**measured** on the branch before any change of the slice. **Fixed.** Both are ignored in `docs/conf.py`, as the type
parameters `M` and `A` already are. Escaped because: test passed but wrong (the gate was run before that last commit).

## Round of 2026-11-22 (CI of `main` after merging `architecture-improvements`; the E6.31 mockups)

### PROC-45 · The Linux client's end-to-end test looked for the old paragraph attribute · P2 · size 3 · fixed 2026-11-22
**Found** in the CI of `main` after `architecture-improvements` was merged (run 45011761530): the job "Linux client
(Python 3.12, GTK 4)" failed on `test_composes_starts_its_server_shows_the_page_and_the_native_menu_drives_it` with
"gave up waiting for the text to take a word". The paragraph slice of E1.18 (D1430) renamed the attribute every
paragraph carries in the page from `data-block` to `data-paragraph`; the test's script still asked for `[data-block]`,
found nothing and never typed. Evidence: **measured**, red locally on `main` and green after the fix (713 passed, 6
skipped). **Fixed.** The selector names `[data-paragraph]`. Escaped because: test not run (the slice's gate does not run
the GTK client's tests, and GTK 4 and WebKitGTK were not installed in the agent's environment; they are now, as in CI).

### PROC-49 · The Penpot generator made the Python jobs red · P2 · size 3 · fixed 2026-11-22
**Found** in the CI of `main` (runs 45029955355 and 45031675372, the three Python jobs): "Design files, first setup"
brought `penpot/generator` with an npm lockfile and Python tools. `test_no_package_lock_in_the_repository_escapes_the_audit`
and `test_every_lockfile_is_watched_by_dependabot` failed (the lockfile was in neither list), and ruff and ruff format
failed on `tools/transplant.py`, which also ran `zip` through the shell with an unquoted path. Evidence: **measured**
(the CI logs, then the same failures locally). **Fixed.** `scripts/check_npm_audit.py` audits the generator's lockfile
(no advisory at moderate or above), `.github/dependabot.yml` watches it, and `transplant.py` is clean and calls `zip`
without a shell (checked on a real file, an output path with a space). The number skips PROC-46 to PROC-48, which the
range of `e2e-guard` names. Escaped because: test not run (the gate was not run before the design files were pushed).

## Round of 2026-11-22 (Penpot file of the Styles dialog and the Search & replace dialog, branch `penpot`)

Found while the two dialogs were drawn in `penpot/claudia.penpot` from the running web app (screenshots of the live
dialogs next to the design). The Penpot file is not part of the bugs: it follows the app.

### UX-66 · A hard-coded colour in the Styles dialog · P3 · size 3 · fixed
**Read:** the `.flag` pill in `StylesDialog.vue` uses `color: #7a4710`, a literal that no token carries. The same
colour is `color.apricot-dark` in the Penpot design system, where it had to be mapped by hand. It will not follow a
theme change and is the same kind of fault as the 2026-11-06 contrast report. **Acceptance.** A test over the
dialogs' styles finds no colour literal outside `tokens.css`.

### UX-67 · Native selects in the Styles dialog · P3 · size 3 · fixed
**Read:** "Heading" and "Numbering" in the paragraph part of the style editor are native `<select>`s with the
browser's own look; the other controls (font, size, colour) are the app's own. Consistency fault, and a possible
BITV divergence (visible focus, contrast and target size of the native control were not tested). In the Penpot file
the control is drawn as the "Select / native" variant to show it. **Acceptance.** Either a decision that native
selects are the standard (and the other selects follow), or a styled select with the same keyboard behaviour; BITV
check of the result.

## Round of 2026-11-22 (E2E guard, branch `e2e-guard`, E11.8)

From the tester review of 2026-11-21 (recommendations 1 and 2; the plan is `notes/e2e-rework-plan.md`). Measured on
`main` at `f216c15` and on the branch.

**PROC-40, re-measured.** `computes/pictures-in-files.feature` is not lost: its `Feature:` line carries
`@io:packages/claudia-computes-io/tests/test_pictures.py`, which covers all five scenarios. Three approved files run
nowhere: `objects/names.feature` (28), `document-file/requirements.feature` (6), `invariants/objects-in-composes.feature`
(12); a fourth, `objects/the-same-in-all-three-apps.feature` (4), is a draft for the owner's review and now says so
(`@draft`, D1451); the owner approved it the same day, and it waits too. `tests/test_specs_are_bound.py` (D1450) fails
for any new file in that state; the waiting files stand in its `NOT_BOUND_YET` with the story that binds each, and the
entry has to go when that happens. PROC-40 is closed when its entries are gone.

### PROC-50 · `./run-e2e.sh regression` ran fewer browser scripts than CI · P2 · size 2 · fixed 2026-11-22
**Measured** (2026-11-21, `d18c4e4`): the runner's lists named 27 scripts, CI's job 30; `objects.cjs` (the object
contract of all three apps, D1221–D1230) and `windows-shell.cjs`, `macos-shell.cjs` ran only in CI. The `@e2e:objects.cjs`
scenarios of `specs/objects/` were therefore "checked by" a script that "use it before delivery" never ran.
**Fixed** (D1452): one list, `SCRIPTS` in `scripts/run_e2e.py`; CI runs `./run-e2e.sh setup` and `./run-e2e.sh
regression`. **Test:** `tests/test_ci_workflow.py` (`web/package.json` and `SCRIPTS` agree; CI calls no script by
itself) and `tests/test_specs_are_bound.py` (an `@e2e:` tag names a script the runner runs). Escaped because: two lists,
and no test compared them.

### PROC-46 · `./run-e2e.sh --list`, its help and `running.md` said the step code was not built · P3 · size 3 · fixed 2026-11-22
**Measured** (2026-11-21): `--list` printed "specs (written, under review; step code not built yet)", the help said
"core" and "extended" would stop, and `running.md` said "11 of 97" while 76 scenarios passed. **Fixed:** `--list`
counts the scenarios by collecting them with pytest each time; the stale sentences are gone, and the dead branch of
`specs()` for a missing `tests/e2e/specs` with them. Escaped because: hand-written counts.

### PROC-47 · Firefox never runs in CI · P2 · size 2 · open
**Measured** (2026-11-21): 20 scenarios are tagged `@firefox` and every `@core` scenario should be (specs/README.md),
but CI installs and runs only Chromium; Firefox is the owner's main browser. Left for later on purpose (recommendation 3
of the review, held back because of parallel work). **Fix.** A job that runs the `@firefox` scenarios on every push and
every `@core` one nightly (proposal in `notes/e2e-rework-plan.md`, WP3).

### PROC-48 · Without the browser, the spec scenarios failed instead of skipping · P3 · size 3 · fixed 2026-11-22
**Measured:** with `$CLAUDIA_CHROMIUM` pointing at nothing, `tests/e2e/specs/test_caret.py` gave "5 failed" (Playwright's
launch error), while `test_greeting.py` skips with a reason in the same situation, as `specs/README.md` promises.
**Fixed:** the `browser` fixture of `tests/e2e/specs/conftest.py` skips with "no chromium for playwright (`uv run
playwright install chromium`, or set $CLAUDIA_CHROMIUM)", or the same for Firefox. Evidence: red then green by hand
(5 failed → 5 skipped); a fixture's reaction to a missing browser is not worth a test of its own. Escaped because: the
fixture launched the browser itself and did not share `test_greeting.py`'s check.

### PROC-51 · `./run-e2e.sh regression` stopped after the shared servers with "port 8766 is in use" · P2 · size 2 · fixed 2026-11-22
**Measured** (2026-11-22, `main` at `f216c15` and the branch): every full local run ended with exit 2 after the scripts
against the three shared servers, before the scripts with servers of their own, the fonts server and the client
windows. Nothing listened on 8766: the runner's port check bound a socket without `SO_REUSEADDR`, which Linux refuses
while the stopped server's connections wait in TIME_WAIT; the server itself (uvicorn) binds with it and would have
started. CI never noticed because it started its servers by hand; with D1452 CI runs the runner, so this had to be fixed
here. **Fixed:** `_free` sets `SO_REUSEADDR` (not on Windows, where it would let the probe share a listening port).
**Test:** `tests/test_run_e2e.py`, red before, green after. Escaped because: test not run (nobody ran the whole local
regression to its end; the summary was never printed).

## Round of 2026-11-22 (step code for the cross-app spec; branch `e2e-guard`; CODE-17 fixed above)

### CODE-77 · Undoing a chart leaves it in the workbook, and the page reports an error · P2 · size 2 · fixed
**Measured** the same way: after inserting a chart on a sheet and undoing it, the object goes, but the server sends no
event that forgets the chart (it does for a picture, a shape and a container, D1431), and the browser's console has
`Error: DOM element provided is null or undefined` from Plotly's `getGraphDiv`. **Test:** the row `workbook | a chart`
of the undo scenario, in an `Examples` block of its own tagged `@pending:CODE-77`; it waits with the chart renames of
E1.18.
Measured again with the step code of `specs/objects/names.feature`: insert a chart on Sheet1, add a sheet and go back
to Sheet1; the same Plotly error is in the console. The scenario "A new object, slide, sheet and chart have names"
carries `@pending:CODE-77` as well as `@pending:UX-76`.
**Fixed** 2026-11-23 on `e6-31-slides-in-computes` (E6.31 step 3, D1475): a chart and its definition are made in one
step (`insert_chart`, `claudia_computes.chart_steps`), so the undo forgets the definition; `ChartView.vue` checks that
its element is still there once Plotly has loaded. The row `workbook | a chart` is in the scenario's examples now.
With E6.31 the names scenario "A new object, slide, sheet and chart have names" lost `@pending:CODE-77`
(it keeps `@pending:UX-76`).

## Round of 2026-11-22 (E6.31 step 2: slides in computes, branch `e6-31-slides-in-computes`)

Found while building and reviewing step 2 (a workbook's slides: tabs, the slide view, print, files). The owner chose on
2026-11-22: UX-70 and UX-71 are filed; CODE-78, UX-72 and UX-73 are fixed.

### UX-72 · Search in a workbook does not look at its slides · P2 · size 3 · fixed
**Found** in the review of step 2: computes' search goes through the cells of the sheets; the words of a slide's text
boxes and shapes are never found, and with a slide shown "This sheet" searches the sheet behind it. Evidence: **read**.
**Acceptance:** a search finds words on a slide (and shows the slide with the object marked), and with a slide shown the
scope is that slide. **Fixed** 2026-11-22: `workbook_texts` (`claudia_computes/search.py`) reads
the words of the boxes and shapes of the slides in tab order with the cells, a replacement changes cells and words in
one step (`replace_command`), and the scope `{slide}` is "This slide" while a slide is shown; a match is shown on its
slide, marked in the words. **Tests:** `test_search_on_slides.py`, `test_server_computes_slides.py`,
`sheet-search-host.test.ts`, the Rule "Search looks at the words on the slides too" of `specs/computes/slides.feature`
and `web/e2e/computes-slides.cjs`.

### UX-73 · The print bar calls a slide a sheet · P2 · size 3 · fixed
**Found** in the screenshots of `web/e2e/computes-slides.cjs`: with a slide shown, File ▸ Print… offers "This sheet",
and the status line of the whole workbook says "2 pages · 3 sheets" for two sheets and a slide. Evidence: **measured**.
**Acceptance:** "This slide" while a slide is shown, and the status line counts sheets and slides apart. **Fixed** 2026-11-22: "Contents" offers "This slide" and "Whole
workbook" while a slide is shown (a slide has no cells to select), and the status line says "2 sheets and 1 slide"
(`describeSheets` in `web/app/lib/print/sheet.ts`). **Tests:** `print-sheets.test.ts`, the scenario "The print bar
speaks of the slide shown as a slide" and `web/e2e/computes-slides.cjs`.

### CODE-78 · Refusals of the models reach a German user in English · P2 · size 2 · fixed
**Found** in the review of E6.31 step 2: the core and the apps refuse with a `ValueError` and an English sentence (for
example "a slide needs a name", "There is already a sheet called “…”"); the server sends it on as it is
(`claudia_server.i18n.localized` translates only its own `msg(...)`), so a person who works in German reads English.
About 365 refusals in core, computes, composes and creates. Evidence: **read**. **Acceptance:** a refusal the person
meets is in her language (a scenario with the language German and a name that is taken). **Fixed** 2026-11-23 (D1510):
typed refusals (`claudia_core.Refusal`, `N_`), said by the server in the connection's language (`message_of`), for the
refusals a person can meet (about 140 sites); checks that only a wrong client can fail stay English, as agreed.
**Escaped** because the server's i18n (D322) covered its own messages only, and no test spoke German to a model.
**Tests:** `specs/server/refusals.feature` (`tests/e2e/specs/test_refusals.py`), `test_refusal.py`,
`test_server_i18n.py`, `test_server_thing_names.py`, `test_extract_i18n.py`, `test_catalogs.py`.

### CODE-83 · Writing in a text box on a workbook's slide is an internal error · P2 · size 2 · fixed
**Found** while binding the @core rule "A slide holds text boxes, shapes and pictures beside its chart" of
`specs/computes/slides.feature` (E6.31 step 3): the words typed into a text box on a slide never arrive; the server
answers `write_words` with an internal error, because `WorkbookModel` has no `text_regions` (the core's `TypingHost`),
which creates has for the words of its objects. Evidence: **measured**. **Test:**
`test_the_words_of_a_text_box_on_a_slide_are_written_as_in_creates_and_undone` (computes) and the scenario "A text box
beside the chart stays after the page is loaded again". **Fixed** 2026-11-23 on `e6-31-slides-in-computes`: the typing
of an object's words moved from creates into the core's `ObjectModel`; composes, whose text has paragraphs of its own,
still answers it itself.

## Round of 2026-11-22 (Claude as a provider of the `@ai`, branch `e7-11-claude-provider`, E7.11)

### CODE-79 · The provider of an answer was fixed when the question began · P2 · size 2 · fixed 2026-11-22
**Found** by the owner's review of the architecture note (X1): the router chose the provider once per question, so a
question that took several rounds went on with Claude after the administrator had switched it off, or after the owner
had withdrawn the document's consent, and the answer then claimed the wrong source. **Fix.** `AiRouter` asks the
`ProviderDesk` before every round (D1497); a switch ends the question before its next step with "Stopped: Claude was
switched off." The first router test was written red. **Test:** `test_server_ai_router.py` and the scenarios
"The owners switch Claude off while a question is running" and "The administrator switching to another provider
stops a running question the same way" in `server/claude-answers.feature`.

### CODE-80 · What Claude is sent before it asks for anything · P2 · size 2 · fixed 2026-11-23
**Read** in code review of the branch (not measured with a real sheet): `WorkbookLens.orient` puts the sheet list and
a preview of the first `PREVIEW_SHEETS` sheets into the first message for every provider. For the local model that stays
on the machine; for Claude it is content of sheets the question does not name. **Fix, if the owner wants it now.** For a
remote provider send names and sizes only and let Claude `look` for cells (the scenario's own wording: "what the ai looked
at"); the lens needs to know the answer goes out (`Via.remote`). **Test:** the @core scenario above, with a "Salaries"
sheet and the fake Anthropic's recorded requests.

**Fixed 2026-11-23** on `e7-2-skills-and-persona` (D1568), test first: `tests/test_server_remote_orientation.py`. Each lens has
`orient` (the start, for the local model) and `outline`; `ModelEngine` wraps the lens in `OutlineLens` for a remote runner, so
there is no flag; for a remote provider each lens gives counts and ids and no word a person wrote
(sheet names, cells, headings, style names, paragraph and slide text), and says to look. The local model's first message is
unchanged (a test keeps that). The @core scenario "Claude is sent what the dialog says and nothing else" is the acceptance.

### CODE-81 · The model is shown doubled braces · P2 · size 2 · fixed 2026-11-24
**Measured** 2026-11-23 (printing the system message): `HOW_TO_ASK` goes out with `{{"method": ...}}`, and the computes and
creates lens examples are inserted into a formatted template with their `{{ }}` doubled; composes' example was right. This fits
the owner's real-key test: composes answered with nothing, creates pasted a JSON list into the chat. **Fix** (D1566): single
braces. **Test first:** `tests/test_server_ai_prompt.py` reads every request the system message shows, in each app, as JSON; it failed
for all three apps before the change.

### CODE-82 · An empty answer, and Claude's answer length · P2 · size 2 · fixed 2026-11-24
**Read** (and confirmed by the owner's real-key test): `ModelEngine._converse` returned `turn.say or "I have nothing to add."`;
`AiSettings.max_tokens` (512) was also Claude's limit. **Fix** (D1564, D1565): an empty final answer is "I could not comply." (nothing
changed) or "I made these changes: set_cells x2."; Claude has `claude.max_tokens` (4096). **Tests first:**
`test_server_ai_loop.py` (empty answer, empty after a change, a short answer unchanged) and `test_server_ai_provider_settings.py`
(default 4096, set to 8192, 0 refused, old settings read as 4096). The AI page field comes with E7.2.

### UX-74 · An owner cannot withdraw consent while Claude is off · P3 · size 3 · fixed
`consentDialog` answers `no-remote` when `offered` is false and shows no choice. The consent is only a permission (D1491),
so nothing leaves; but it stays on and comes back with the administrator's next switch. **Fix.** Show the check box
(checked, can be cleared) when a consent exists.

### UX-75 · The badge of an open window does not follow the administrator's change · P3 · size 3 · fixed
The badge and the dialog read `ai_consent` at join and on `ai_consent_changed` only. **Fix.** Publish the same event to
the open documents when the provider changes (`AiRuntime.apply`).

### CODE-84 · creates I/O keeps its own copy of the box code · P3 · size 3 · fixed 2026-11-24 (D1480)
Found while sharing the box code of texts and spreadsheets (E6.31 step 5c, D1479). `claudia_creates_io/pptx.py` and
`odp.py` have their own preset names of the outlines, their own reading of a shape's fill and line, and their own
`_graphic_styles` (which keeps the first style of a name where `claudia_odf_io.graphic_styles` keeps the last).
**Fix.** Use `claudia_opc_io.drawingml` (`PRESET`, `SHAPE_OF`, `look_in`, `solid`, `outline`) and `claudia_odf_io`
(`graphic_styles`, `box_look`, `held_box`). **Acceptance.** The pptx and odp tests pass unchanged; no second copy of
those names or readers in creates-io.
**Fixed** on `e6-31-slides-in-computes` (D1480): odp takes `graphic_styles`, `odf_properties`, `OUTLINES`,
`outline_element`, `put_words`, `fill_and_line`, `hex_of` and `CM_PER_INCH` from `claudia_odf_io`; pptx takes `PRESET`,
`mark_decorative`, `add_svg`, `is_decorative`, `shown_part`, `turn_of`, `DRAWINGML` and `EMU_PER_POINT` from
`claudia_opc_io`. The look readers of `_pptx_looks` and `_odp_looks` stay: they turn theme colours and dashes into
styles (D467), which `look_in` and `box_look` do not. The pptx and odp tests pass unchanged.

## Round of 2026-11-22, second part (step code for the names spec, E1.13; branch `e2e-guard`)

### UX-76 · The New sheet dialog proposes no name · P3 · size 3 · open
**Measured** with the new step code of `specs/objects/names.feature` (computes, Chromium): the footer's "+" opens
*New sheet* with an empty Name field (placeholder "Forecast") and *Add Sheet* is off until a name is typed. The spec
says a new sheet has a name like "Sheet 2", and the server gives default names to things that have none
(`thing_names.py`). **Fix.** Fill the field with the next free default name in the maker's language, selected, so
Enter takes it and typing replaces it. **Test:** "A new object, slide, sheet and chart have names",
`@pending:UX-76` (strict). (Filed as UX-70 on `e2e-guard`; renumbered when
`main` had given UX-70 to another bug.)

### PROC-52 · A failed run of the specs does not say which test failed · P2 · size 3 · fixed 2026-11-23
**Measured** on CI run 45072645568 of `e2e-guard`, twice: "1 failed, 140 passed, 125 skipped, 26 xfailed", and the 20
lines the runner printed were all skipped scenarios; the log is only in the run's artifact. `scripts/run_e2e.py` ran
`pytest -rs`, which leaves failures out of pytest's summary. **Fix.** `pytest -rfEs` (`pytest_command`), and on a
failure the runner prints pytest's `FAILED`/`ERROR` lines before the last lines of the log. **Test:**
`tests/test_run_e2e.py::test_a_failed_pytest_run_names_the_tests_that_failed`.

## Round of 2026-11-23 (the first real install of the Windows installer, branch `win-installer-fix`)

Found by the owner, who installed the Windows installer for the first time ("for my profile only"). The server (as a
service) installed and answered in a browser; no icon opened a window. The owner ordered the fixes: CODE-93 and PROC-57,
one commit each.

### CODE-93 · The installed Windows client opens no window · P1 · size 1 · fixed
**Found** by the owner: every shortcut ran `node.exe client\bin\composes.mjs`, which printed "This app has not been built
(missing index.html, shell\shell.js, ext\core.mjs in `C:\Users\m\AppData\Local\Programs\clients\neutralino\apps\composes`)".
That folder does not exist after the install, nor after clicking the icon. **Cause** (**measured** on Linux with the
launcher compiled from `main` and a folder laid out like an installation): `run()` built the app folder from
`defaultRepo()`; an installation has no repository, so the fallback "three levels up from `client\dist`" named
`Programs\clients\neutralino\apps\composes`. The marker `packaged.json` is read from the app folder, so it was never
reached. **Fixed** 2026-11-23 (D746): `appFolder` is `apps/<app>` beside the launcher's own folder, in a checkout and
in an installation alike. **Tests:** `clients/neutralino/tests/paths.test.ts` (red before: `appFolder` did not exist), `launch.test.ts` (the launcher's default, red when it goes back to `defaultRepo`),
`tests/test_windows_packaging.py::test_the_launcher_finds_the_apps_where_the_stage_and_the_checkout_have_them`, the
scenario of `specs/desktop/windows-installer.feature`. **Escaped** because: test passed but wrong (every launcher test
injected the app folder, none used the default) and the CI window step did not fail (PROC-57).

### PROC-57 · The Windows install test did not fail when the launcher could not start · P2 · size 2 · fixed
**Found** with CODE-93: `windows.yml` started the installed launcher in one step, "A window opens, and starts the server
it needs", which is `continue-on-error: true` because a runner may have no display for WebView2 (D742). A launcher that
exits with its own error ("This app has not been built") is the same to that step as a runner without a display. Evidence:
**read** (the workflow); that CODE-93 reached the owner with a green CI is the proof. **Fixed** 2026-11-23 (D747): a step of
its own, *The launcher finds the installed app and prepares its window*, which needs no display and is not advisory.
**Test:** `tests/test_windows_packaging.py::test_a_launcher_that_cannot_prepare_its_window_fails_the_install_test`, red
before (the step did not exist). **Not run on Windows:** the first run of the workflow on the branch is the check.
**Escaped** because: spec gap (nobody had said which part of "a window opens" may fail).

## Round of 2026-11-24 (the first real use of the installed Windows client, branch `win-installer-fix`)

Found by the owner on the Windows install that works since CODE-93: three usability bugs (CODE-94, UX-81, UX-82) and a
question about the look of the native menu (not a bug: see the note).

### CODE-94 · Help ▸ About opens nothing on the start page · P2 · size 2 · fixed
**Found** by the owner: the native About entry showed nothing; in an open document it works, on the start page it does
not. **Cause** (**read**): the manifest keeps `help.about` on the start page's short menu (`_START_ACTIONS`), the shell sends
it to the page, and `OpenDialog.vue`'s handler had no case for it. **Fixed** 2026-11-24 (D748): `startPageAction` knows it
and the start page mounts the About dialog of the window's app. **Test:** `web/tests/open.test.ts` (red before), the
scenarios of `specs/desktop/about.feature`. **Not run** in a real window. **Escaped** because: spec gap (nothing said
that every entry the shell keeps on a page must do something there).

### UX-81 · The window is too small on a scaled display · P2 · size 2 · fixed
**Found** by the owner (screenshot, 3840 × 1994 at 200%): the window looks like a browser window too small for the page.
**Cause** (**read**, and the screenshot: about 640 × 430 CSS pixels for 1280 × 860): Neutralino takes window sizes in
physical pixels on Windows; the config's size was written as CSS pixels. **First fix** (2026-11-24, D749 as first written): the
shell page asked the window for a larger size with `window.setSize`; **it had no effect** on the owner's machine (the window
never answered: CODE-95). **Fixed** 2026-11-24 (D749, rewritten): the launcher writes `modes.window.useLogicalPixels: true` into the
copy of the config the window starts from, on Windows only, and puts it back; the `setSize` code is gone. **Tests:**
`launch.test.ts` and `core-command.test.ts` (red before), `build-shell.test.ts` (the allow-list without the two entries), the
scenarios of `specs/desktop/window-size.feature`. **Not run on Windows or on a scaled display:** the owner's next install is the
check. **Limits:** at 125% or 150% on a 1080p screen the window can be taller than the free screen; the minimum size stays
physical. **Escaped** because: spec gap (no one had said that a window's size is in CSS pixels), a unit no test on a Mac or
on Linux can see, and a first fix that could only be tried on the owner's machine.

### UX-82 · A console window stays open for as long as an app runs · P2 · size 2 · fixed
**Found** by the owner: the window of node stays open (after closing the app too) and prints only what the start prints:
the note that the core is started as a plain `node`, and Neutralino's `NE_RS_TREEGER` (`resources.neu` missing) and
`NE_RS_UNBLDRE` (`/favicon.ico`). **Cause** (**read**): the shortcuts started `node.exe`, a console program. **Fixed**
2026-11-24 (D750): `claudia-start.exe`, a small C program of the GUI subsystem, starts node without a console window and
writes what it prints to `%LOCALAPPDATA%\Claudia\<app>\state\launcher.log`; the shortcuts and the post-install start use it.
**Tests:** `tests/test_windows_packaging.py` (the shortcuts, the stage, the compile command, the workflow; red before), the
step *The launcher program hides node and keeps a log of what it prints* of `windows.yml`, the scenarios of
`specs/desktop/windows-launcher.feature`. **Not run on Windows:** the program was compiled here for Windows (Zig's cc, x86-64,
no warnings, GUI subsystem checked in the file header) but never run; the CI step is its first run. **Not understood:** why
the console stayed open *after* closing the app (a `node` left alive, by the launcher or by the core?); if one is left in
the task manager now, it is invisible. **Escaped** because: spec gap (nobody had said that a shortcut must not show a console).

### PROC-58 · The window step of the Windows install test left the core's node running · P2 · size 2 · fixed
**Found** by the first run of `windows.yml` on `win-installer-fix` with the three fixes of this round (run 45346029894): the
build and every step passed, *Uninstall, standard* failed on windows-2022 and windows-2025 ("C:\Program Files\Claudia Office
is still there after the uninstall"); the run of 2026-11-23 failed at the same step. **Cause** (**measured**, the process list of the failing
run): the advisory step *A window opens...* started a window on the runner, and a core `node.exe` of the installation was still
running, holding `node\node.exe`. Both steps looked for that node by its path, which Windows reports in the short form
(`C:\PROGRA~1\CLAUDI~1\node\node.exe`), so neither ever found it; the step before the window step never ended it either.
**Fixed** 2026-11-24: both steps find it by its command line (`...\Claudia\run\...`), the window step also ends `claudia-server`; the
uninstall check now says what is left and which processes there are.
**Test:** `tests/test_windows_packaging.py::test_the_window_step_ends_the_core_of_its_window_before_the_uninstall`, red before.
**Seen, not a bug:** in that run the step waited 120 s for a server on `127.0.0.1:8765`; later runs show it is the window's
own server that answers there (the core starts it at that port), so the check was right.
**Escaped** because: the advisory step had never run a window until CODE-93 was fixed.

### CODE-96 · Neutralino logs two errors on every start · P3 · size 3 · fixed, unverified
**Found** in the launcher's log (UX-82): `NE_RS_TREEGER` and `NE_RS_UNBLDRE` on a start that works. **Cause** (**read**, Neutralino's
documentation of resource modes since v6.3, not measured): started without `--res-mode`, Neutralino looks for its resources in
its own binary and in a `resources.neu`, which an app folder served from files does not have; the web view asks for `/favicon.ico`,
which the folder does not have. **Fixed** 2026-11-25 (D752): `--res-mode=directory`, and `<link rel="icon" href="/icon.png">` in
the shell page. **Tests:** `launch.test.ts` and `build-shell.test.ts` (red before), the scenario in
`specs/desktop/windows-launcher.feature`. **Unverified:** not run with the real Neutralino, and the CI log of a green run does not print `launcher.log`; the log of the owner's next start is the check.
**Escaped** because: nothing read the log of a start until UX-82 kept one.

### CODE-97 · A node.exe stays after its window is killed · P2 · size 2 · fixed
**Found** by the owner ("leftover node process"; first seen as a node that held the files at the uninstall, PROC-58).
**Cause** (**measured**, CI, windows-2022, 2026-11-25): the step that ends a real window `Stop-Process -Force`; 90 seconds
later the core (`node.exe`, started by Neutralino as its extension) was still running, and its `shell.log` had no line about the
link having broken. Neutralino does not end extensions (its release notes, v4.0.0), the core ended only when its link to Neutralino
broke, and on Windows the link stayed up. A window **closed** with `CloseMainWindow` left nothing (same step). **Fixed** 2026-11-25 (D753):
the page tells the core the pid of its window (`NL_PID`) and the core watches it (a watch on the core's parent alone was
tried first and failed in CI: on Windows the core's parent is a shell, not Neutralino). **Tests:** `shell-page.test.ts`, `parent-watch.test.ts` and `core-process.test.ts` (the window process killed outright, link still up; red before), the CI step *The core of a window ends when its window is closed or killed*
(red before on windows-2022 and 2025 in runs 45574749911 and the first of 45576250762; green after on both: run 45577231183, 2026-11-25). **Not known:** why the link stays up. **Open (size 3):** a window killed in its first second or two, before its page has sent `start`, leaves its core (seen once in CI).
**Escaped** because: the core's end was only tested with a link that closes politely.

### UX-83 · The installer shows composes' icon for the whole suite · P3 · size 3 · fixed
**Found** by the owner: the icon of the setup file and of the entry in Programs is the icon of composes; the three-dot icon
stands for the suite. **Cause** (**read**): `claudia.iss` set `SetupIconFile` and `UninstallDisplayIcon` to `composes.ico`.
**Fixed** 2026-11-24 (D751): `icons\claudia.ico`, made by `build.py stage` from `clients/neutralino/suite-icon.png` (drawn as the web
app's favicon). **Tests:** `tests/test_windows_packaging.py` (red before), the scenario in `specs/desktop/windows-installer.feature`; CI
checks that the file is installed. **Not run on Windows.** **Escaped** because: spec gap (the design system names a suite icon
and nothing said where it is used).

### CODE-95 · Every app stays on "Starting…" · P1 · size 1 · fixed
**Found** by the owner on the first install with the fixes of this round: all three apps stayed on "Starting…"; the server ran and
answered in a browser. **Cause** (**measured**, the owner's `shell.log`: the core connected at 20:36:41 and no `<- page: start`
followed, while the starts before show it a second after the connection): UX-81's resize (`window.setSize`, then `window.center`)
was awaited before the page asked the core to start, and the window never answered. **Fixed** 2026-11-24 (D749, as first written): the page asks
for the size and does not wait for the answer. **Since then** the page no longer asks at all (UX-81's second fix, D749 rewritten): the cause is gone with the code. **Test** (red before: it timed out): *does not wait for the window to answer* in `shell-page.test.ts`, removed with the code.
**Not understood:** why `window.setSize` or `window.center` never answers on the owner's machine; the call is gone with the second fix of UX-81. The page's console says (`--debug`). **Escaped** because: the unit test
answered immediately, and no test can ask a real window; the CI step that starts a window has no display.

## Found in batch 1 of the bug eater (2026-11-24; branch `batch-1`)

### UX-80 · The word "hidden" is light on light in dark mode · P3 · size 3 · fixed
(Called UX-79 in the commits of patches 0037 and 0041; renumbered because `win-installer-fix` gave UX-79 to another item the same evening.)
**Measured** (`web/tests/tokens.test.ts`): the Styles dialog's `.hiddenflag` pill keeps its light ground
(`color-mix(in srgb, var(--mist) 60%, white)`) in both schemes but took `var(--text)`, which the dark scheme makes light:
1.04:1 (BITV 1.4.3). **Fix** on `batch-1`: `var(--ink)`, as the apricot pill of UX-66. **Test:** "the word "hidden" reads on
its light pill in the light and in the dark scheme".

### CODE-92 · The server settings answer only in English · P2 · size 2 · fixed
**Read** while fixing SEC-16: the administrator API's refusals were plain strings (`HTTPException(400, "...")`), so a
German page showed English sentences; D31 gave a language only to a document's connection. **Fix** on `batch-1` (D2003):
the pages send their App Language as `Accept-Language`; the server's own refusals are messages and are said in it; a
refusal from another package stays English. **Tests:** `test_server_admin_i18n.py`, `admin-api.test.ts` ("asks to be
answered in the App Language of the page").

### PROC-55 · A spec pressed Create before the kinds of document were listed · P2 · size 2 · fixed
(Called PROC-53 in the commits of patches 0040 and 0041; renumbered because `win-installer-fix` gave PROC-53 and PROC-54 to other items the same evening.)
**Measured** (seen once in `./run-e2e.sh core`, scenario "what one person does … the other sees at once", text-insert a
picture: 30 s waiting for the recovery key). `Person.create` in `tests/e2e/specs/conftest.py` looked once, without
waiting, for the choice of document kind, which the suite server's page shows only after its `GET /api/docs` answered.
Margin when idle: 58–72 ms; the list slows as the server fills (1 ms empty, 20 ms at 120 documents); delaying it by 300 ms
fails every time with "Choose Table, Text or Slides first.". The password hashing was measured and ruled out (1.9 s idle,
11.7 s at most under 8 busy processes, never near 30 s). **Fix** on `batch-1`: `create` reads the kinds from the page's own
`/api/docs` answer and clicks the kind's button, which waits for it. **Test:**
`tests/e2e/specs/test_person.py::test_a_person_makes_a_document_of_her_kind_when_the_list_of_kinds_comes_late`.
**Follow-ups under the same id** (the owner's yes, 2026-11-25): the step that adds a sheet expects its dialog instead of
skipping the sheet when none is seen (the other unwaited checks were read and are not races); the test servers hash
passwords at the lowest cost the settings allow (`tests/e2e/hashing.py`, `test_live_servers.py`), which also leaves a
race less time to hide in. Not covered: the servers that six Node scripts, the two desktop-shell scripts and
`test_computes_grid.py` start themselves; each makes a few documents.

### PROC-56 · The examples of one outline wrote one screenshot file · P3 · size 3 · fixed
**Seen** while chasing PROC-55: its first failure's screenshot was overwritten by the next example. `looked_after` (and
two helpers of the administrator and Claude specs) cut the test's name at 80 characters, and the examples of an outline
differ only at the end of theirs. **Fix** on `batch-1`: `shot_name` keeps a long name's start, its end (the example) and a
short digest. **Test:** `tests/e2e/specs/test_shot_names.py`.

## Round of 2026-11-24 (bug eater, batch 1; branch `batch-1`): marked 2026-11-25 with the owner's agreement

Proposed by the bug eater and agreed by the owner on 2026-11-25; the index above says so. Each item has its commit on `batch-1` and a test that was seen to fail first; the details are in
`implementation-notes/bug-eater-batch-1.md`.

| Item | Proposed status | Evidence |
|---|---|---|
| PROC-15 | partly fixed: the index guard is in (`tests/test_bugtracker.py`: counts, no fixed row under *Open*, priority order) and the triage's stale points are corrected; the backlog's placeholder 50 % and "a branch changes its row in the same commit" stay open (the owner marks items fixed after agreeing) | `tests/test_bugtracker.py` |
| SEC-06 | fixed (D2001) | `test_server_certs.py` |
| SEC-14 | fixed | `test_server_api_docs.py` |
| SEC-16 | partly fixed (D2002): the server runs only a program that names itself; showing what it answered on the settings page is left out | `test_server_admin_api.py` |
| CODE-20 | fixed (the version is pinned; the digest is not, the registry is not reachable from here) | `tests/test_dockerfile.py` |
| CODE-54 | fixed | `test_render_service.py`, `test_render_latex_fonts.py` |
| CODE-56 | fixed | `test_server_computes.py` |
| UX-75 | fixed | `test_server_ai_provider_settings.py` |
| PROC-31 | fixed | `test_extract_i18n.py` |
| CODE-36 | fixed | `web/tests/storage.test.ts` |
| CODE-71 | fixed | `web/tests/object-menu-hints.test.ts` |
| UX-63 | fixed | `web/tests/print-preview-wording.test.ts` |
| UX-66 | fixed | `web/tests/tokens.test.ts` |
| UX-67 | fixed | `web/tests/style-spec-selects.test.ts` |
| UX-74 | fixed | `web/tests/ai-provider.test.ts` |
| UX-32 | fixed | `web/e2e/grid-a11y.cjs` |
| UX-80 | fixed (found in this batch) | `web/tests/tokens.test.ts` |
| PROC-55 | fixed (found in this batch); the test servers hash at the lowest cost too | `tests/e2e/specs/test_person.py`, `tests/e2e/test_live_servers.py` |
| PROC-56 | fixed (found in this batch) | `tests/e2e/specs/test_shot_names.py` |
| CODE-92 | fixed (found in this batch, D2003) | `test_server_admin_i18n.py`, `web/tests/admin-api.test.ts` |

Also proposed for closing from the triage (`notes/bug-eater-queue.md`, section 1): CODE-35, CODE-37, CODE-69, UX-06,
UX-09, UX-27, UX-07, WEB-02, UX-54, UX-59.

## Found in batch 2 of the bug eater (2026-11-25; branch `batch-2`)

The object lock was called UX-81 in chat (2026-11-25). `win-installer-fix` reached `main` the same day with UX-81 to UX-83,
CODE-93 to CODE-95, PROC-57 and PROC-58, so this batch's items were renumbered before anything was pushed.

### UX-84 · An object selected in computes or composes was neither locked nor shown to colleagues · P2 · size 2 · fixed
**Read** while writing PROC-29: D1223 says selecting an object holds it in all three apps, and others see the holder's
coloured outline and name tag. Only creates (and a slide in computes) did. A sheet's selected object was local to the
grid, and a text's was only in the session's state: nobody saw it, and nothing stopped a colleague changing it.
**Fix** on `batch-2`: `BaseSession.lockObject` locks the selected object (for a viewer it only shows it) and unlocks it
back to where the person rests, which is nowhere in creates and composes and her cells in computes. Creates'
`SlideActions`, computes' `SheetGrid` and composes' `TextSession.selectObject` all use it. One component,
`OtherOnObject.vue`, draws a colleague's selection in the three apps, tables included. Composes no longer holds the words
round the caret while an object is selected, since that would unlock it. **Tests:** `web/tests/session.test.ts`,
`text-session-objects.test.ts` and `text-object-layer.test.ts` ("… locks it, as in creates (D1223)"), and step 1b of
`web/e2e/objects.cjs` (PROC-29).

### UX-85 · Name & describe… on a table does not keep its description · P2 · size 2 · fixed
**Measured** (by the helper binding `invariants/objects-in-composes.feature`, scenario "A table has a name nobody else
has …"). The dialog opens with the name "Table 1", but Save keeps no description. The server refuses it with the
developer sentence "an object is described with DescribeObject, which also says whether it is decoration", in English
only. No history entry is made, and the table's accessible description stays empty. The scenario is tagged
`@pending:UX-85`. **Fix** on `batch-3`: `name_and_describe` describes every object with `DescribeObject`; a table gets words and never the tick. **Test:** `test_server_thing_names.py::test_a_table_is_named_and_described_and_one_undo_takes_both_back`; the composes invariant runs again (no longer `@pending`).

### UX-86 · A colleague's name tag in row 1 of a sheet is hidden · P3 · size 3 · fixed
**Seen** in the screenshots of PROC-29 (`objects-computes-image-watched.png`). The tag of a colleague's cell outline, and
now of an object she selected, sits above the box. In row 1 that is under the column header, so the outline shows but
her name does not. **Fix** on `batch-3`: where a box's top is less than a tag's height below the top of the sheet area, the tag goes inside its top edge (`lib/name-tag.ts`, for cell outlines and objects). **Test:** `web/tests/name-tag.test.ts`.

### UX-87 · A new workbook's first sheet is "Sheet1" in every language · P3 · size 3 · fixed
**Read** (helper, while fixing UX-76): `WorkbookModel.setup_commands` ignores `language`, so a German person gets
"Sheet1" next to the offered "Blatt2". **Fix** on `batch-3`: `DocumentModel.setup_commands` takes `translate` (the
packages carry no catalog; the server passes its own in, as for the function help, D323), and computes calls the first
sheet by the catalog's "Sheet" (the web's word for the next one) with a 1: "Blatt1" in German, "Sheet1" otherwise.
**Test** (red before: "Sheet1" != "Blatt1"): `test_server_setup.py::test_a_new_workbooks_first_sheet_is_named_in_its_makers_language`
and the two `first_sheet` tests of `test_computes_thing_names.py`. **Escaped** because: spec gap, the setup tests only
asked a text and a deck for the maker's language.

### UX-88 · A notice may not be announced by a screen reader · P2 · size 3 · fixed
**Read** (helper, while fixing UX-69): the toast is a `role=status` element created together with its text. Screen
readers may not announce a live region that appears with its content already in it (BITV 4.1.3). **Fix** on `batch-3`: a `role=status` region that is always on the page says the notice (`lib/notice-said.ts`: emptied, then filled, so the same words twice are said twice); the visible toast is `aria-hidden`. **Test:** `web/tests/notice-said.test.ts`. Not heard with a screen reader.

### UX-89 · A table's accessible name includes "Options…" · P3 · size 3 · fixed
**Measured** (helper, PROC-40): the table is read as "Table 1 Options…", because the Options… button is inside its
caption. **Fix** on `batch-3`: the table is labelled by its tab and described by its description. **Test:** the invariant's step asks for the exact name and the description (`test_objects_in_composes.py`).

### CODE-98 · The look-only notice is repeated in about 25 components · P3 · size 3 · fixed
(Called CODE-96 in the batch-2 commit that logged it; `win-installer-fix` reached `main` with another CODE-96 the same day.)
**Read** (helper, UX-69): `session.notice(t('You can only look at this document.'), 'warning')` is written out about 25
times; `session.tellLookOnly()` says it once. **Fix** on `batch-3`: `BaseSession.tellLookOnly()`, used in 21 places; a guard test lets no other file say the sentence. **Test:** `web/tests/look-only.test.ts`.

### PROC-59 · The @firefox scenarios were never run in Firefox · P3 · size 2 · fixed
**Read**: CI ran the specs in Chromium only, so the `@firefox` tag had no effect there. **Fix** on `batch-2`: the job
`e2e-firefox` installs Firefox and runs `./run-e2e.sh specs --browser firefox`. **Test:**
`tests/test_ci_workflow.py::test_ci_runs_the_firefox_specs_in_firefox`. Not run here (Firefox cannot be downloaded in
this workspace); its first run on CI is the check.

### PROC-60 · An expression given to `wait_for_function` breaks on the page's CSP once it polls · P2 · size 3 · fixed
**Measured** (helper, PROC-40): Playwright evaluates a predicate given as a string with `eval`, which the page's
Content-Security-Policy forbids. It only works when the condition already holds at the first check.
`Person.wait_until_open` in `tests/e2e/specs/conftest.py` uses that form for `.health.open`. **Acceptance:** a test that
opens the page with the health dot delayed. **Fix** on `batch-3`: the eight such waits wait for a locator or give a function. **Test:** `tests/test_e2e_waits.py` reads the browser tests for the bare form; measured against a page served with `script-src 'self'`.

### PROC-61 · The chain test of computes' performance fails now and then on CI · P3 · size 3 · fixed
**Measured:** CI of `main` at `e5bb76fa`, job "Python (ubuntu-latest)": "a chain 10x as long took 44x as long to
calculate", after the test's own second try. The rerun of the job passed. On this workspace the ratio is 14x to 16x.
Either a shared runner stalls both tries, or the slope really is steeper on a smaller machine (cache, garbage
collection). **Acceptance:** the ratio measured in operations counted, not in seconds, or a third try that is
recorded when it is needed.
**Measured** (helper): the time per formula grows with the chain here too (3.4 µs at 1,000, 6.3 µs at 10,000, 11.4 µs
at 30,000): part of it is a real quadratic step done in C (reported apart), the rest is the memory caches, so the ratio
of two times depends on the machine. **Fix** on `batch-3`: the guard counts the work (`work_of`: the Python lines
started and the turns of loops, through `sys.monitoring`), 9.96x for a 10x chain on every machine; the bound is 15.
**Tests** (red before: "the guard read the clock"): `test_the_chain_guard_does_not_read_the_clock`, and
`test_the_chain_guard_catches_a_calculation_that_is_quadratic_in_the_chain` (a stand-in that looks at every waiting
formula gives 49x). The counted guard does not see work done inside C. The file's other five guards still measure time.

## Reported 2026-11-25, while designing the macOS installer (E8.5)

Both read in `clients/neutralino/src/desktop-server.ts` at `a5f5aa14`, not run. Its comment names
`clients/linux/.../desktop_server.py` as the twin, so the Linux client is taken to behave the same; that is to be
confirmed by the failing scenarios. Fix agreed with the owner: a person's apps use only her own server, and a service is a
place of its own (glossary, "Place"; E8.5).

## Found in batch 3 of the bug eater (2026-11-25; branch `batch-3`)

### PROC-59, again · The first Firefox job ran nothing and was green
**Measured** on CI of `main` at `3cbfaad3`: "End to end (Firefox)" took 1 minute and reported "71 skipped in 5.80s". The
specs skipped unless Chromium started (`test_greeting.SKIP`), and that job installs only Firefox. **Fix** on `batch-3`:
the specs ask only that the web app is built (`NOT_BUILT`); the browser fixture starts the browser the run asked for.
On CI a pytest run in which nothing passed fails (`run_e2e.py`, D1452). **Tests:** `tests/test_run_e2e.py`
("on CI a pytest run in which nothing passed fails", "on a computer a run that only skipped is not a failure").

### PERF-13 · Calculating a chain of formulas is quadratic · P3 · size 3 · fixed
**Measured** (helper, PROC-61): `Waiting.done` in `claudia_computes/calc.py` deletes from the front of a sorted list once
per formula. Per formula a chain costs 3.4 µs at 1,000 formulas, 6.3 µs at 10,000 and 11.4 µs at 30,000; without that
step 2.8 µs and 4.9 µs. It is 0.2 s of 0.83 s in a profile of a 30,000-formula chain. The counting guard of PROC-61
does not see it (the deletion runs in C); the old timing guard saw it in part. **Fix** on `batch-3` (it made `main`'s CI red: 44x and 45x, after
batch 2 was merged): a formula done stays in its column's list until half of the list is done (`Waiting.done`). The
chain now measures 7x to 12x here, 15x before. **Tests:** `test_letting_formulas_go_one_by_one_in_order_is_linear`
(73x before the fix; timed, since the work is in C) and `test_the_formulas_still_waiting_are_found_after_others_were_let_go`.

## Rounds of 2026-11-25 (bug eater, batches 2 and 3; branches `batch-2`, `batch-3`): marked 2026-11-25 with the owner's agreement

Proposed by the bug eater and agreed by the owner on 2026-11-25; the index above says so. Each item has its commit and a
test that was seen to fail first; the details are in `implementation-notes/bug-eater-batch-2.md` and `-batch-3.md`.

| Item | Batch | Evidence |
|---|---|---|
| PROC-22 | 2 | `tests/test_ci_workflow.py`, `tests/test_odf_libreoffice_check.py` |
| UX-76 | 2 | `web/tests/tags.test.ts`, `web/tests/session.test.ts`; the names scenario |
| PROC-40 | 2 | every approved spec file bound (`NOT_BOUND_YET` is empty); `requirements.feature` still skips for want of step code |
| UX-84 | 2 (scenario in 3) | `web/tests/session.test.ts`, `text-session-objects.test.ts`, the object battery, the approved scenario |
| PROC-29 | 2 | step 1b of `web/e2e/objects.cjs` |
| PROC-59 | 3 (2 ran nothing) | `tests/test_run_e2e.py`; the Firefox job on `main`: 44 passed |
| UX-85 | 3 | `test_server_thing_names.py`; the composes invariant |
| UX-89 | 3 | the composes invariant's step |
| PROC-60 | 3 | `tests/test_e2e_waits.py` |
| UX-86 | 3 | `web/tests/name-tag.test.ts` |
| UX-88 | 3 | `web/tests/notice-said.test.ts` (no screen reader was heard) |
| CODE-98 | 3 | `web/tests/look-only.test.ts` |
| UX-87 | 3 | `test_server_setup.py`, `test_computes_thing_names.py` |
| PROC-61 | 3 | `test_formula_performance.py` (counted work) |
| PERF-13 | on `main` before 3 | `test_formula_performance.py` (timed, 73x before) |

Still open from these batches: UX-90 (other status messages, BITV 4.1.3) and UX-91 (Firefox, the down arrow into a new
table). Released with them on 2026-11-25: claudia-core 0.38.0, -computes 0.13.0, -composes 0.19.0, -creates 0.21.0.

## Round of 2026-11-25 (bug eater, batch 4; branch `batch-4`): marked 2026-11-25 with the owner's agreement

Proposed by the bug eater and agreed by the owner on 2026-11-25; the index above says so. Each item has its commit and a
test that was seen to fail first; the details are in `implementation-notes/bug-eater-batch-4.md`. CODE-47 was postponed
(D2004); the bugs found in the batch are logged in `bugtracker-open.md` ("Found in batch 4").

| Item | Evidence |
|---|---|
| CODE-25 | `test_pptx.py`, `test_odp.py` (names of slides and objects, round trip and kept-file patch); D2006 |
| UX-70 | `web/tests/export-losses.test.ts`; `tests/test_loss_words.py` (every code an export reports has words); used in the browser |
| CODE-45 | `test_pptx.py` ("Title and Content" deck: places, heading font, the master's bullet, no loss, patch keeps the placeholder); used in the browser |
| UX-90 | `web/tests/live-regions.test.ts` (no status region made by a condition, written out or bound; no screen reader was heard) |
| PROC-62 | `clients/neutralino/tests/files.test.ts` waits for the answer (reproduced with no time to settle); CI's Windows job green |
| CODE-66 | `test_pictures.py` (add, move, turn, rename, describe, remove in a kept xlsx and ods); LibreOffice reads the files |
| CODE-70 | `test_xlsx_pivots.py`, `test_ods_pivots.py` |
| PROC-37 | `test_server_export_import.py`; D2005 |

### CODE-25 · Object names are lost in pptx and odp without a word · P2 · fixed 2026-11-25 (`batch-4`)
**Evidence (measured):** renaming a slide and exporting reports `not-written: names`; renaming an object reports
nothing, because the `objects` facet counts as written. **Fix:** write the names (`p:cNvPr/@name`, `draw:name`; and the
slide names: `p:cSld/@name`, the page's `draw:name`), read them on import (suffixing duplicates), then drop `names` from
the unwritten facets. Until then every presentation's export lists `names` as not written.
**Measured** again on `main` at `a2e9cf1f`: since slide names moved into the slides' records (D1470), not even
`not-written: names` was reported any more; a round trip lost every name without a word. **Fix** on `batch-4`: the names
are written (`p:cNvPr/@name`, `p:cSld/@name`; `draw:name` of an object and of a page) and read back, duplicates told
apart as `Name (2)` (`distinct_name`); a page called `page<n>` has no name; an unnamed slide's page gets the first free
`page<n>`. **Tests:** `test_pptx.py` and `test_odp.py`, "the names of slides and objects go out and come back", the
kept-file patch, duplicates, a picture's name.

### UX-70 · What an export could not keep is never shown · P2 · size 2 · fixed 2026-11-25 (`batch-4`)
**Found** while writing the slide's loss (`slide_plan.py`): `export_office` answers with `losses` (`{kind, detail,
count}`) for xlsx and ods, and composes and creates have their own, but no client reads them (`ExportedFile.losses` in
`web/app/lib/base-session.ts` is never shown). The person is not told that a chart tab became a sheet, that a formula
was written as its value, or (since E6.31) that a slide was written as a sheet. Evidence: **read**. **Acceptance:** after
an export that lost something, the person is told what, in words, once per kind (the scenario "Downloading as xlsx or
ods says that a slide became a sheet" of `specs/computes/slides.feature` is one of them).
**Fix** on `batch-4`, to the design the owner agreed on 2026-11-25 (`notes/mockups/export-dialog-tracked-changes.svg`,
panel B): after Export the dialog says "The file does not hold:", one line per kind (with how many when more than one)
and a sentence why or what to do, then "Everything else is in the file."; a format that reported nothing lost says
"Everything is in the file."; a format that does not report says nothing more. The words of every code are in
`web/app/lib/export-losses.ts`; a code nobody has put into words is still said, with its code. The result is in a
`role=status` region that is always in the dialog (BITV 4.1.3). **Test:** `web/tests/export-losses.test.ts`; used in
the browser once (odt of a typed text: "Who typed which words"). The export of a kept file reports three more kinds,
which have words too: `not-patched` (written anew), `removed-…` (what went with a deleted part, by the kind of thing)
and `stale-reference`. **Guard:** `tests/test_loss_words.py` reads the codes the Python sources report and finds words
for every one an export can report (the import-only ones are named there).

### CODE-45 · pptx placeholders (titles, body text) are not imported at all · P2 · fixed 2026-11-25 (`batch-4`)
**Measured** (found while fixing CODE-44, reported to the owner as bug A, size 1): `pptx._classify` takes text boxes,
auto shapes and pictures only, so a placeholder — the title and the body text of nearly every slide made from a
layout — is left out of the model, and with it its words and its font. Most decks from PowerPoint come in nearly empty.
The stand-in-fonts sample uses a text box for its title for that reason. **Acceptance:** a deck made from the default
"Title and Content" layout imports with its title and body as objects (in their placeholder's place and size, the
title's words in the theme's heading font), round-trips through `apply_edits_to_pptx` keeping the placeholder, and
`pptx_import_losses` reports nothing for them. Touches the object ids, the losses and the export; its own patch.
**Fix** on `batch-4`: a title, subtitle or body placeholder with words is read as a text box in its layout's place and
size (the title in the heading font, a body's first paragraph with its master's bullet, read through the layout's and
the master's list styles); an empty one shows nothing and is no loss; footers, dates and slide numbers stay `object`.
The patch keeps the placeholder and writes `buNone` for a bullet taken away. Left out (new bug, see the batch-4 note):
the size and alignment a placeholder inherits (a title's 44 pt, centred) are neither read nor reported.

### UX-90 · Other status messages may not be announced either · P2 · size 3 · fixed 2026-11-25 (`batch-4`)
**Read** (helper, UX-88): about 25 elements with `role="status"` are made with `v-if` together with their text, among
them `AdminFonts.vue`, `AdminLogin.vue`, `OpenDialog.vue`, `PrintPreview.vue`, `RecoveryKeyDialog.vue`,
`StylesDialog.vue`, `FontReportBanner.vue` and the redaction banner in `DocumentFrame.vue`. A live region that appears
with its content may not be read out (BITV 4.1.3). UX-88 fixed the notice only.
**Fix** on `batch-4`: 28 such regions in 23 components (one with a bound role: `ContainerFace.vue`, status or alert). The
`role="status"` is now on a wrapper that is always on the page,
and the condition is on what it says inside it; an empty one takes no room (`[role="status"]:empty` is placed
absolutely in `app.css`, not hidden, so it stays in the accessibility tree). **Test:** `web/tests/live-regions.test.ts`
reads every template with Vue's own parser and finds no `role="status"` or `aria-live="polite"` element made or shown by
a condition, written out or bound. `role="alert"` is left as it is: an alert is announced when it appears. A region
that comes with a whole new view (a dialog that opens, the part of the Import dialog for a chosen file) is read with that
view and is not changed. Not heard with a screen reader.

### PROC-62 · A test of the Neutralino client fails now and then on Windows · P3 · size 3 · fixed 2026-11-25 (`batch-4`)
**Measured:** CI of `main` at `ebeed301`, job "Neutralino client on Windows": `tests/files.test.ts` › Files › "opens a
PDF to print in the computer's viewer, from a folder of its own, without asking where (D502)" failed with
`expected [] to deeply equal [ Array(1) ]` (432 ms). The push did not touch `clients/`, the same test passed at
`30e69f2b`, and the job passed when it was run again. Not read further. **Acceptance:** the test waits for what it
expects instead of for a time, and passes on Windows repeatedly.
**Cause** (reproduced on Linux by giving the tests no time to settle: four tests fail, this one with the same
`expected [] to deeply equal [ Array(1) ]`): the tests waited 10 ms for real files to be written, which a slow disk
does not always manage. **Fix** on `batch-4`: each test waits (up to 5 s) until the core has answered its requests, and no
longer for a time. Run ten times in a row here; Windows is CI's.

### CODE-66 · A picture added to an imported workbook is not written into it · P3 · fixed 2026-11-25 (`batch-4`)
`apply_edits_to_xlsx` / `apply_edits_to_ods` change only the cells, looks, names, widths and charts of the original file's XML;
a picture added in computes after an import is reported (`object`) and not in the file (a fresh export has it, D1233).
**Fix.** The patch adds an `xdr:pic` and its media part to the sheet's drawing (`Drawings.add_picture` is there for it) and a
`draw:frame` and its `Pictures/` part to the sheet's `table:shapes`; moving, turning or describing a picture changes its frame
or anchor; removing one takes it and its part out. **Acceptance.** Import a workbook, add, move, turn and remove a picture,
export: the file has what the model has and `xlsx_unwritten_changes` is empty (`test_pictures.py`, a patch case for each).
Found while building D1233.
**Fix** on `batch-4`: `xlsx_picture_patch` and `ods_picture_patch` patch the pictures as the chart patches patch the
charts, with the same `Drawings` (xlsx) and `SheetShapes` (ods, taken out of the chart patch) and the fresh export's
`picture_anchor` / `picture_frame` for an added one; a moved, resized or turned picture keeps the rest of what the file
gives it (its anchor is pinned again, its `rot` or `draw:transform` set, an ods frame in a cell taken onto the sheet),
a removed one takes its bytes with it unless another picture shows them; pictures are no longer fresh-only in
`_unwritten`. **Test:** "api: a picture added to an imported xlsx/ods is in the export" (`test_pictures.py`: added,
moved and resized, turned, renamed and described, removed, removed with its bytes still shown, in an ods cell, made
decorative beside the file's own extensions, an SVG; both formats); LibreOffice 24 reads each patched file as it reads
the fresh export of the same model.

### CODE-70 · The patch of a kept file does not add pivot tables · P3 · fixed 2026-11-25 (`batch-4`)
Same cause and same shape as CODE-66: `apply_edits_to_xlsx` / `_ods` change what the file already has. A pivot table
defined in computes after an import is reported and not written. **Acceptance.** Import a workbook, define a pivot, export:
the file has it, or `xlsx_unwritten_changes` names it and the test says so.
**Fix** on `batch-4`: the patches write the pivots defined since the import with the fresh export's own writers:
`put_pivots` (taken out of `add_pivots`; the caches are numbered on from those the file has, in its one `pivotCaches`)
and `data_pilot_tables` (into the file's `table:data-pilot-tables`, made where it has none); `written_pivots` takes the
names to write, so what a file holds as values only is said for those alone (`pivot-table` with `room`, `source`,
`empty`). A pivot of the file that was changed or removed is still not written and still reported. **Test:** "api: a
pivot defined in an imported file is in the export" (`test_xlsx_pivots.py`, `test_ods_pivots.py`: into a file without
pivots, beside one the file has, and in xlsx one with no room for its filter); LibreOffice 24 reads the pivots of each
patched file.

### PROC-37 · The history and chat of an export are not read back · P2 · fixed 2026-11-25 (`batch-4`)
**Evidence (read, measured by the tests).** `write_export` puts `history.jsonl` and `chat.jsonl` in the zip for an owner and
`read_export` returns them, but `import_state` takes only `state`; the new document starts with one `core.Import` step. D1272
says the history comes in with its authors as plain text ("former people"). **Not built** because the history of an export
is the commands of another document, with revisions that mean nothing in the new one; what a person would want is the list of
who did what, not commands that can be undone. **Options.** (a) a read-only "History of the original" kept as one note in the
new document's history, text only, with the names as text; (b) the commands replayed with their authors as former people;
(c) log it and leave the import as content only. **Proposal:** (a) in slice C. The mock-up's sentence "The people named in its
history are not given access; their names stay in the history as former people" is **not** on the import dialog until this
is built; the dialog says "Nobody else is given access." and nothing about names.

**Fix** on `batch-4` (D2005, the owner chose (a)): the import of an owner's export carries the history and the chat of
the original as one read-only note of its `core.Import` step (`Import.original`): a line per step (who, when, what the
original's history said of it) and per chat message for everybody (private messages stay out); the names are text. It is
nobody's undo step, as the import is not; redacting the whole import takes it away. History & Chat shows it folded under
the import's step ("History of the original"); the import dialog now says the mock-up's sentence about names when the
export brings a history (`with_history` in the upload answer), and "Nobody else is given access." otherwise. **Test:**
"importing an owner's export adds one note with who did what" (`test_server_export_import.py`), and "the upload says
whether the export brings a history".

## Test quality (2026-11-25; branch `test-quality`, D1660–D1662)

Started from chapter 5 of *Build High Value Software Systems* (Griffin), "Testing as waste prevention", and the owner's
new line in coding standards §2: tests check behaviour, not implementation. The inventory and the audit are in
`implementation-notes/test-quality.md`.

### PROC-63 · The real server that stops when idle timed out on Windows · P3 · size 3 · fixed
**Measured** (the timeout; the cause is **read**, not reproduced) (CI of `main`, job "Python (windows-latest)", run 45629903442): `subprocess.TimeoutExpired` after 30 s in
`server.wait()`. The idle logic itself is tested with a fake clock and passed. The test started the server with
`stdout=PIPE` and read the pipe only after `wait()`: a server that writes more than the pipe holds (4 KiB on Windows;
1.4 KiB here, more on Windows with its warnings and longer paths) blocks on its own output and never stops. Not
reproduced: the Linux pipe holds 64 KiB. **Fix:** `communicate(timeout=60)` reads while it waits; the health poll is a
helper with a deadline. **Test:** the test itself.

### PROC-64, PROC-65 · wontfix
Reported in chat from CI runs of the morning; both were fixed on `main` before this branch began: PROC-64 is PROC-61
(the chain guard counts work since `batch-3`), PROC-65 is the Windows stand-in of PROC-22 (`7a84035`).

### PROC-66 · Tests wait by the clock · P2 · size 2 · fixed
**Measured.** 58 sleep calls in test code; 145 of the last 200 CI runs failed, and the tests that failed scattered over the
history (not a breakage and its fix) were all clock-bound: `test_another_window_is_answered_quickly_while_a_password_is_hashed`
(13 failures in 3 clusters, all three systems), the chain guard (PROC-61), the idle server (PROC-63), the Linux client's
`test_the_server_dies_when_the_shell_is_killed…` (a `/proc` read racing the exit: `ProcessLookupError`). Run under a
loaded machine (6 busy loops on 2 cores), more failed: `test_a_missing_document_costs_as_much_time_as_a_wrong_password`
(a ratio of two stopwatches), the search time-budget tests in claudia-search, claudia-computes and the server (0.6 s bound
for a 0.2 s deadline, measured 0.66–0.78 s).
**Fix** (D1660–D1662): a test waits for the thing, not the clock.
* Work the test must act *during* is **held** until the test lets it go (`claudia_ai.testing.Hold`: the fake model, the
  fake Anthropic, the slow directory, the slow release, the password hash). "The loop was not blocked" is then a fact,
  not a time: code after `await held.begun()` ran while the work was held.
* Background work has an awaitable end: `HostedDocument.rendered()` (new) beside `Assistant.idle()`.
* Times are injected where the code reads a clock: `ModelRunner(clock=)`, `FakeModel(clock=FakeTime)`,
  `MemoryProvider` stamps a new document with its `clock`.
* Cost is counted, not timed, where it is spent in Python (`work_of`): COUNTIF over a million rows; the SEC-04 decoy is
  checked as "the same password hashes at the same cost".
* A bound that guards "it stops at all" is far below forever (`claudia_search.testing.STOPPED_IN_TIME`, 5 s), not near
  the deadline.
* A sleep left in test code is a poll's pace, a yield (`sleep(0)`), or says on its line that it is `# work:` or
  `# must not happen:`. **Test:** `tests/test_no_sleeps_as_waits.py`.
Every rewritten test was checked against the bug it guards (the code broken on purpose, the test red; listed in the
implementation note). Also: two assertions that could not fail (`isinstance(x, (CommandApplied, object))`,
`isinstance(SandboxError("x"), Exception)`), the housekeeping test that checked nothing, and the stalled-Claude test that
waited 30 s for its read timeout (now 1 s; the AI router's tests take 1.5 s instead of 39 s).

### PROC-67 · Stopping a question waited for a silent Anthropic · P3 · size 3 · fixed
**Measured:** a question stopped while Anthropic had sent its headers and then nothing ended only at the read
timeout, 30 s; `ModelRunner.close` (shutdown, a switch of provider) waits for it. **Fix:** while the answer is read, a
watch cuts the connection once `stop()` turns true (a shutdown of the socket, which wakes a read that waits in another
thread); the question ends with what there is. **Test:** `test_a_question_stopped_while_anthropic_is_silent_ends_at_once_not_at_the_read_timeout`
(read timeout an hour; red before). The stalled-Anthropic test of the AI router needs no shortened read timeout any more.

### PROC-68 · "Must not break" had no form · P3 · size 3 · fixed
**Fix** (D1663): `@pytest.mark.must_not_break("E…")`, the Gherkin tag `@must-not-break:E…`, `[must not break: E…]` in a
vitest title; `tests/test_must_not_break.py` wants one for every story that is done. The 46 stories done before the
rule stand in its `NOT_MARKED_YET` (it only shrinks); E7.11 has the first mark, a proposal.

### PROC-69 · The heavy-dispatch tests counted turns of the event loop · P3 · size 3 · fixed
**Fix:** `HeavyDispatcher.idle()`; the tests wait for it, a fake pool says when it was called, another event is a
real edit (not the private `_on_event`). Checked: without the dispatcher's in-flight guard the test goes red.

### CODE-106 · Tests reached into private code · P3 · size 3 · fixed
**Fix:** `WorkbookModel.calculate_loaded()` is public (three importers called it by its private name); a restart in
the tests is a new `Hub` on the same provider, an open document `hub.open`; the KDF policy is driven through
`retarget`; `WorkerPool(make_executor=)` lets a test time the crashes, and the late-crash race is tested through the
pool (red with the old unguarded `_discard`; `KdfPolicy._set`, unused, is gone); the download command lines take
`download=`, the font cache `compress=`, the font service `make_webfont`; the i18n fallback patches the public
`translate`; warm login material has a public `warm_clock` and `warm_material_names()`; the export's info limit, the zip
bomb and the disk failure of a renewal are tested with real files and a failing `zipfile`; the GTK shell's language
through the saved choice. Two fault injections stay, marked "breaks on purpose": they prove a guard
(`Round._precedents`, `paragraph._opcodes`).

### PERF-14 · The performance guards measured wall time · P3 · size 3 · fixed
**Measured:** under load (six busy loops on two cores) the guard of PERF-13 measured 61x–71x for a 10x linear step.
**Fix** (D1661): `claudia_core.testing.work_of` counts the Python work (all guards of core, composes and computes but
three); `best_of` measures processor time in batches of 0.2 s where the cost may be in C (the log's lookups, the sheet
extent, letting formulas go); the kernel's counted guards are backed by the clock, as its log keeps its steps in lists
(a copy in C counts as nothing: caught by the backstop). Every guard passed twice under the same load.

## Fixed by the menu work (branch `menus`)

### UX-97 · The web menus and the desktop menus disagree in six places · P3 · size 3 · fixed
**Measured** by the menu audit (phase 1 of the menu work, branch `menus`; `scripts/menu_capture.py` and
`scripts/menu_audit.py`, rows "Web and desktop differ" of the Diagnosis sheet in `notes/claudia-menus.xlsx`). The
desktop clients take their menus from the manifest (then `clients/linux/src/claudia_shell_gtk/manifest.py`, now `clients/contract/src/claudia_menus/manifest.py`, D1643), the web client
from `web/app/lib/document-menus.ts` and each workspace, and they differ:

- Help ▸ About is "About claudia" on the web and "About Claudia Composes" / "… Computes" / "… Creates" on the desktop
  (all three apps).
- computes: Clear Cell Style is inside Format ▸ Apply Style ▸ on the web, directly in Format on the desktop.
- composes: View has two entries, Flow and Page, on the web, one switch, Page, on the desktop.
- computes: Tools has Value Field Settings… before Pivot Fields on the web, the other way round on the desktop.

Not part of it, by design: Quit (desktop only), Apply Style (D301), and the shapes of the library in Edit (web only;
the workbook makes them fixed entries, Insert ▸ Shape ▸ …). **Fixed** on `menus`, 2026-11-25 (slice 4): the web's menus are assembled from the one definition (D1644), as the
desktop clients' are; the workbook test (`tests/test_menu_workbook.py`) and `web/tests/assemble.test.ts` keep them so.

### UX-98 · Four entries of File ▸ Manage have no place yet · P2 · size 2 · fixed
**Read** while building the menus from the definition (slice 4 of the menu work, branch `menus`). The workbook replaces
Assign New Owner…, Accept Ownership… and Leave Document… by File ▸ Manage ▸ My Role… (one dialog for the three), and
moves Delete From Server… to the front page (D1608). Neither is built yet (`NOT_BUILT_YET` in
`tests/test_menu_workbook.py`), so since slice 2 the desktop menus and since slice 4 the web menus have no way to them:
an owner cannot hand the document over, a new owner cannot accept it, nobody can leave a document, and a document
cannot be deleted from the server. The dialogs themselves are still there (`DocumentFrame.vue`). **Fix:** build My Role…
and the front page's Delete (E5.23). **Acceptance:** a spec scenario each: hand over and accept through My Role…;
delete a document from the list of the front page.

**Fixed** on `menus`, 2026-11-26: File ▸ Manage ▸ My Role… (Ctrl+Shift+Alt+L) says your role and leads to Hand Over…, Accept Ownership… and Leave the Document…; each document of the front page's list on this server has a Delete button, confirmed with the owner's name and password (D1656). Scenarios: `specs/document-file/my-role-and-delete.feature`.

### UX-99 · The context menus of the workbook leave out entries the web has · P3 · size 3 · fixed
**Read** while building the context menus from the definition (slice 4). The web keeps these beside the definition's
entries, so nothing was lost, but the workbook does not know them and a shell would not show them:
- a reference in a text: Show As ▸ (its four ways) and Remove Reference, around the definition's Go to Target;
- an object in a text: Wrap Text… opens the four modes and Gap… on the web (the workbook asks for the submenu; the
  definition has one entry, which the key and the shells use to go on to the next mode);
- computes: the purpose menu of a table's column (`TableMenu.vue`), which has no entry in the workbook at all.
**Fix:** the owner decides whether they go into the workbook (then into the definition) or away.

**Fixed** on `menus`, 2026-11-26, as proposed in D1655 (undecided, for the owner): a reference's Show As ▸ and Remove Reference are rows 53 and 54 of the Context menus sheet and entries of the definition, and the web builds them from it; Wrap Text… stays one entry whose modes the page opens (D1654); the purpose chooser of a column is a popover of the column's chip, not a menu. Scenario: "A reference has a context menu of its own" (`specs/menus/menus-that-fit.feature`).

### UX-100 · Words just typed cannot be selected with Shift+Home · P3 · size 3 · fixed
**Measured** in Chromium (the menus spec, branch `menus`): in a new text, type "Spring" and press Shift+Home at once:
the page selects nothing (`getSelection()` is empty), so the Edit menu offers neither Copy, Cut nor Name & Describe….
After the word is sent (a space), Shift+Home selects it. The words not yet sent sit in an overlay of their own
(`caretInUnsent` in `TextEditor.vue`), which the key does not select across. **Acceptance:** a spec step types a word
and selects it with Shift+Home at once, and the Edit menu offers Copy.

**Fixed** on `menus`, 2026-11-26: the page's selection is taken as places in the paragraph once the words not sent yet are in it, and selected when they are (`selectOnceSent`); the caret is drawn collapsed behind those words, no longer as a selection over them. The menus spec's step selects at once now.

### CODE-112 · The Windows and macOS shells refused the states of context-menu entries · P2 · size 3 · fixed
**Measured** while building slice 6 of the menu work (branch `menus`): since slice 4 the page named every action of the
definition in `action_state`, context menus and keys without an entry included, and `clients/neutralino/src/bridge.ts`
answered each report with `unknown_action` for those, which the page logged as a warning. Only the bar's entries are
the shells' (D1645). **Fixed** on `menus`, 2026-11-26: the page names only the entries of the bar
(`web/tests/assemble.test.ts`, "names only what stands in the menu bar").

### PROC-71 · The Linux client's GTK tests did not run on the branch · P2 · size 3 · fixed
**Measured** on `menus`, 2026-11-26: the environment of the menu work had no GTK 4, so `clients/linux`'s tests ran
without their 64 GTK tests from slice 2 on. Once GTK, libadwaita and WebKitGTK were installed, seven failed: they
still used File ▸ Save (gone in the workbook; File ▸ Save Checkpoint… is `file.save-as`) and Shift+F10 as the
shell's key (Edit Style… left it). **Fixed** on `menus`, 2026-11-26: all 653 pass
under Xvfb; the done report says when they could not be run.
## E8.5 macOS installer, parts 1 and 2 (branch `mac-installer`): merged 2026-11-26 with the owner's agreement

### CODE-99 · Another person's server is taken for one's own · P2 · size 2 · fixed
**Built on `mac-installer` (2026-11-25, E8.5 part 1), in review:** a person's apps use only a server that proves to be hers (D1620), on
a port of her account (D1621); scenarios of `desktop/private-place.feature` marked `# CODE-99`, tests in
`clients/neutralino/tests/private-server.test.ts` and `clients/linux/tests/test_private_server.py`.
**Read:** `DesktopServer.ensure()` takes any Claudia server that answers on 8765 (or the remembered port) and serves the
window's app at the same version as this computer's server, "whoever started it". On a computer with two people logged in
(fast user switching on macOS and Windows, two sessions on Linux), the second person's windows use the first person's
server: her new documents are written into the first person's home folder, as the first person's files, and she sees the
list of the first person's documents. When the first person logs out, the server goes, the second person's apps start her
own, and her earlier documents seem lost. With a service running (D743, Windows) every person's apps use the service's
documents instead of their own. **Acceptance:** a scenario with two people on one computer, each with her own documents,
where neither sees the other's list and each finds her own documents again after the other has logged out.
**Fixed** 2026-11-26: merged into `main` with `mac-installer`.

### CODE-100 · A service of another version locks the apps out · P2 · size 2 · fixed
**Built on `mac-installer` (2026-11-25, E8.5 part 1), in review:** a server that is not hers is never compared with her version
(D1620); scenario of `desktop/private-place.feature` marked `# CODE-100`, same tests.
**Read:** `checkIsOurs` refuses a Claudia server of another version and tells the person that it "stops by itself ten
minutes after its last window has closed". A service never does. Windows: an install "only for me" that is newer than an
all-users install with the service; macOS: `./start-mac-client.sh` next to an installed service. The apps cannot start
until someone stops the service. **Acceptance:** a scenario with a service of another version on the computer, where the
person's apps start her own server and open.
**Fixed** 2026-11-26: merged into `main` with `mac-installer`.

### UX-94 · "On Shared on this computer" heads the list of a place's documents · P3 · size 3 · fixed
**Seen** in the screenshot of the browser scenario of `desktop/private-place.feature` (2026-11-25): the list's heading was
built as `t('On {place} · {count}')`, which suited "This computer" but reads "On Shared on this computer · 0" with the
names of D1623. **Built on `mac-installer`, in review:** the heading is the place's name and the count, `{place} ·
{count}` (German the same), as the headline above it; scenario `# UX-94` of `desktop/private-place.feature`.
**Fixed** 2026-11-26: merged into `main` with `mac-installer`.

### SEC-29 · Every account of a Windows PC with the service could read its setup code · P2 · size 2 · fixed
**Read** (E8.5 part 2, while building D1624): the service's state folder `%ProgramData%\Claudia\state` inherited the
rights of `%ProgramData%`, where `Users` may read; so while the service had no administrator, anyone of the PC could
read `admin\setup-code` and make herself the first administrator of everybody's shared documents. **Fix** (D1624):
the installer takes the inherited rights off the state folder and grants `SYSTEM`, `Administrators` and the service
only (`claudia.iss`); `tests/test_windows_packaging.py` and the install check of `windows.yml` (the folder has no
`BUILTIN\Users`). **Fixed** 2026-11-26: merged into `main` with `mac-installer`.

### PROC-73 · The reference scenario pressed Enter before the heading was in the picker · P2 · size 3 · fixed
**Measured** on CI, 2026-11-26 (run 45853205363, End to end in Chromium, after menus was merged into main):
`test_a_reference_has_a_context_menu_of_its_own` waited 30 s for the reference and found none. The step typed the
heading's words into Insert ▸ Cross Reference… and pressed Enter at once; on a slower machine the heading made a moment
before was not yet in the picker's list, so nothing was chosen and Enter put nothing in. It passed in three full runs
here. **Fixed** on `menus`, 2026-11-26: the step waits until the heading is the chosen option, then presses Enter.

## E3.12 closing (branch `code-108-multi-app-connect`): merged 2026-11-29 with the owner's acceptance

### CODE-108 · A desktop window cannot connect to a server of all three apps · P2 · size 1 · fixed
**Measured** (use-it run of E8.5 part 2, 2026-11-25): the connect check of both shells (`connection.ts` /
`connection.py` `interpret`) wants `app` in `/api/docs`; a server of several apps (D430), like the computer's service
or a demo server of all three apps, answers `"app": null, "apps": ["composes", "computes", "creates"]`, and the window
says "That does not look like a Claudia server". So "Shared on this computer" is listed but cannot be opened in the
apps. Older than `mac-installer` (no window connected to the service before part 2). **Proposed fix:** a server whose
`apps` holds the window's app is reached as that app; one whose `apps` does not hold it is `wrong_app`; in both twins.
**Acceptance:** `connection.test.ts` and `test_connection.py` with a listing of three apps.
**Fixed 2026-11-29** (branch `code-108-multi-app-connect`, accepted by the owner and merged into `main`; D1680): as proposed, in both twins. The same check runs for every
place a person picks from the page's list, so "Private on this computer" (also a server of all three apps, D445) went
through it too: only the window's first start shows it directly. Unknown apps of a newer suite are ignored; a list that
cannot be read, or names no app this client knows, is still "not a Claudia server". Why it escaped: **spec gap**: the
shared-place scenarios said the place is listed, none said it opens (new: `shared-place.feature`, three scenarios).

## E3.13 fonts in the document (branch `fonts-in-document`)

### CODE-142 · `npm audit` in web reports new advisories for cross-spawn and glob · P2 · size 2 · wontfix
*Logged as CODE-140 on `fonts-in-document`; renumbered at the merge of `main` (2026-12-01), where CODE-140 was taken.*
**Measured** 2026-12-01 on `fonts-in-document` (found while running `scripts/check_debt.py`): `npm audit` in `web`
reports cross-spawn 7.0.6 (critical, GHSA-ghv9-86vm-4v8m, command injection on Windows when spawning batch files; via
`eslint` and `@nuxt/devtools` → `execa`) and glob 14.0.4 (moderate, GHSA-qxr8-q827-836c, `ignore` patterns lack the
`braceExpandMax` limit; via `nitropack` → `@vercel/nft`). `web/package-lock.json` is unchanged, so they come from the
advisory database, not from a change of ours; the debt gate's `npm audit` check fails on every branch until it is dealt
with. **Acceptance:** the advisories are resolved by updates or overrides, or each is recorded as not reachable with a
reason, and `npm audit` (as `scripts/check_debt.py` runs it, `scripts/check_npm_audit.py`) is green.
**Closed 2026-12-01** (owner): the same advisories as SEC-32, logged on `backlog` the same day; SEC-32 stays open for them.

### SEC-32 · `npm audit` fails the gate for the web: cross-spawn and glob · P2 · size 3 · fixed
**Measured** 2026-12-01 on branch `e10-1-order-and-groups` after merging `main` (`scripts/check_debt.py --fast`, step
"npm audit"): `web/package-lock.json` holds cross-spawn 7.0.6 (critical, GHSA-ghv9-86vm-4v8m: command injection on
Windows when spawning batch files), reached through eslint and through nuxt's devtools (`execa`), and glob 14.0.4
(moderate, GHSA-qxr8-q827-836c: `ignore` patterns lack the brace-expansion limit), reached through nitropack's
`@vercel/nft`. Both are new advisories, not a change of ours, so `main`'s gate fails as well. **Acceptance:** both are
updated or overridden in `web/package.json` (an override only where nothing upstream has the fix yet), the web tests and
the build still pass, and the npm-audit step is green; an allow-list entry only with a reason the owner agrees to.
**Fixed 2026-12-01** (on `main`, to make its CI green after the merge of `fonts-in-document`, as the owner asked): `npm audit fix` in `web` moved the lockfile to cross-spawn 7.1.2 and glob 14.0.7, no change to `package.json`; `scripts/check_npm_audit.py` is green, the web lints, type-checks, passes its 2255 tests and builds.

## UX-103 and the two bugs found on its way (CODE-144, UX-110) (branch `ux-103-print-preview-menus`): fixed 2026-12-01, accepted by the owner the same day

### UX-103 · The print preview did not narrow the menus: "Insert text box" and every other edit still ran · P2 · size 2 · fixed
**Reported** by the owner 2026-12-01. **Seen:** with File ▸ Print… open (the preview takes the place of the document,
D906), the menu bar still offered the whole document's menus, among them Insert ▸ Text box, and choosing one ran it;
another person's changes also reached the open preview.

**Expected** (agreed with the owner 2026-12-01; spec `specs/menus/print-preview.feature`, decisions D1760–D1762).
While A's preview is open:
- **Menus** (all apps; web, Linux, Windows, macOS): only File ▸ Print…, Close and Quit, View ▸ Dark mode, all of
  Preferences and all of Help stay. Every other entry is left out; a menu with nothing left is one greyed line
  (D1603). The reason is its own (`preview`), not "you can only look". Closing the preview restores the whole menu.
- **Other ways in:** the key of a removed entry does nothing and says why; paste, drag and drop, object gestures,
  history restore and accepting AI proposals change nothing. Chat messages may still be sent.
- **Frozen pages:** the preview shows the document as it was when A opened it; B's edits do not reach it, and a note
  says "The document has changed since you opened this preview. Close and reopen to see it." Print and Download PDF
  write what the preview shows. A's page setup and language still go to the document for everybody (D917).

**Fixed 2026-12-01**, accepted by the owner the same day (branch `ux-103-print-preview-menus`; note
`implementation-notes/print-preview-menus-and-frozen-pages.md`). Why it escaped: **spec gap**: no scenario used the
menus while the preview was open.

### CODE-144 · Cells typed since a sheet was loaded did not print · P2 · size 2 · fixed
*Logged as CODE-138 on `ux-103-print-preview-menus`; renumbered at the merge of `main` (2026-12-01), where CODE-138 was taken.*
**Measured** 2026-12-01 (the computes scenario of `specs/menus/print-preview.feature`): in a new sheet, Ann typed "1"
in A1 and "Hello" in B2; File ▸ Print… said 'Sheet: "Sheet1" has nothing to print.' and showed an empty page. After the
document was opened again, both printed. **Cause:** printing loads and prints a sheet up to its size (`SheetInfo.rows`,
`cols`), which the session took from the sheets list when it loaded; a `cells` event filled the cells but never grew
the size. A new sheet (size 0) printed nothing; cells typed beyond a sheet's old size were left out.
The same when rows or columns were put into what a sheet holds: the cells moved out past its size (found by the code
review). **Fixed 2026-12-01:** a `cells` event grows its sheet's size to the cells it fills, and a `structure` event
that puts rows or columns inside the sheet grows it by as many (`session.ts`, `growSheet`); neither shrinks it when
something is taken away (the next load of the sheets does). **Acceptance:** `print-sheets.test.ts`
(`[must not break: CODE-138]`) and the computes scenario of `print-preview.feature`. Why it escaped: **missing test**: no
test printed cells typed in the same window.

### UX-110 · Escape in an open menu closed the print preview as well · P3 · size 3 · fixed
*Logged as UX-105 on `ux-103-print-preview-menus`; renumbered at the merges of `main` (2026-12-01), where UX-105 and then UX-108 were taken.*
**Measured** 2026-12-01: with the print preview open, Insert's menu opened and Escape pressed, the menu and the preview
both closed. **Cause:** the preview listens for Escape on the window in the capture phase, before the menu bar or a
context menu sees the key. **Fixed 2026-12-01:** the preview leaves Escape alone while a menu is open
(`PrintPreview.vue`); the next Escape closes it. **Acceptance:** the scenario "Escape closes an open menu first, and the
preview only after (UX-105)" of `print-preview.feature`. Why it escaped: **spec gap**: no scenario used a menu inside
the preview before UX-103.

## UX-104 the end of a composes text (branch `ux-104-end-of-text`): merged 2026-12-01 with the owner's acceptance

### UX-104 · At the end of a composes text the caret cannot get past an object: not past a container, and the other kinds are unchecked · P2 · size 2 · fixed
**Reported** by the owner 2026-12-01. **Seen:** when a
container (a LaTeX or Mermaid block, glossary: *Container*) is the last thing in a composes text, the caret cannot be
put after it, so the person cannot go on writing below it, neither in the same paragraph nor in a new one.
**Known before:** the same slip was found for tables (B5, 2026-11-20: "at the end of the text there was nowhere to
write") and settled for tables only by D1330 (arrow keys lead out of a table) and D1331 (an empty paragraph is made
after a table when the caret is asked to go there: down arrow, a click below, Ctrl+End). Nothing says the other kinds
of object were looked at; `invariants/objects-in-composes.feature` still has the table as its only row ("the pilot has
the table only"), which is why this got through (reason: **spec gap**).

**Expected** (the owner's request, 2026-12-01). For **every kind of object** a composes text can hold (text box, shape,
image, chart, container, table, object group, table of contents, and any kind added later): (1) when the object is the
last thing in the text, the caret can be taken past it by the keyboard (arrow keys, End, Ctrl+End) and by a click in
the space below it; (2) there the person can **write on in the same paragraph**, or press **Enter to start a new
paragraph**; (3) a text is **not required to end with an empty paragraph**: none is kept for its own sake, and none is
added by import, export or by inserting an object. This is D1331's rule (a paragraph is made on demand, only when the
caret is asked to go there), widened from tables to all kinds; D1331's "Why not Word's rule" holds for all of them.

**Measured** 2026-12-01 in Chromium (a throw-away probe against the real server and web app; Firefox not run):
- *Container, text box, shape* (they float, *above and below* by default, D1061): in an **empty last paragraph** the
  paragraph's only line, a `<br>`, fits beside the full-width float (it sits at the float's right edge, 0 px wide),
  and the caret is put before the float, so the caret is drawn at the top-left corner of the object, under it. The
  float hangs out of the text (the text ends at its paragraph, about 100 px above the bottom of a container), so a
  click below the object lands outside the text and does nothing, and a click on the paragraph hits the object. Ctrl+End
  and typing work blind: the words appear below the object. In a **paragraph with words**, the object is drawn at the
  top of the line it hangs from and that line's words go below it; Ctrl+End and typing there work.
- *Table of contents*: at the end of the text there is no way past it. Ctrl+End and the arrow keys stop in its title
  ("Contents"), the typed words land there, and a click below it does nothing.
- *Table*: Ctrl+End passes it (D1331), as specified.
- *Picture*: not measured (the probe's file chooser did not open); it is drawn by the same object layer as the text box.

**Decided** by the owner 2026-12-01: open points (a) to (d) below, as proposed.

**Open points** (proposed defaults, accepted by the owner 2026-12-01): (a) *Same paragraph* means the words that follow an
object continue the paragraph it hangs from (D1201: an object hangs from a place in a paragraph); for an object at the
very end of the last paragraph, the caret goes to that paragraph's end, after the object's place, and the next
character typed lands there. Proposed: yes. (b) Enter at that place splits with `keep` (D1331's `add_paragraph_after`),
so the object stays where it is and the new paragraph comes after it. Proposed: yes, for every kind. (c) If a person
goes to the end, types nothing and moves away again, the made paragraph stays like any other empty paragraph (D1331).
Proposed: unchanged. (d) Backspace at the start of the paragraph after an object does not join it above the object
(D1330 for tables). Proposed: the same for every kind.

**Acceptance** (to write first, `@core @firefox`, in `specs/invariants/objects-in-composes.feature`): a Rule "An object
at the end of the text: I can still go on writing after it" with an `Examples` table of every kind; scenarios: down
arrow / Ctrl+End / a click below puts the caret after the object; typing there continues in the same paragraph; Enter
there makes a new paragraph with one history entry ("New paragraph"), and undo removes it with the object where it was;
a text that ends with the object has no empty paragraph after it until the caret is asked to go there, also after a
reload and after an export and import round trip; the keyboard alone reaches it (BITV 2.1.1). Red first for the
container, then for each other kind; the kinds that already pass stay as a guard. **Related:** D1330, D1331,
`composes/tables.feature` (B5), UX-91 (Firefox: the down arrow into a table fails; the end-of-text rule is tagged
`@firefox`, so expect the same caret-rectangle trap in `onEdgeLine`, `TextEditor.vue`), D1023 and D1351 (where an
object hangs).
**Fixed** 2026-12-01 on `ux-104-end-of-text` (D1780–D1785), merged into `main` with the owner's acceptance (`a44ed20b`;
CI green at `0f490d47` after `a52ae1a9`, `e32948bd`, `00d32ae4`, `f18f6dfa`): an object just inserted takes the
keyboard, so Esc leads back to the words; Ctrl+End, the down and right arrows and a click below the end go past
whatever ends the text; an empty paragraph's line and caret go below an object; Enter keeps a floating object where it
is; a table uses up an empty paragraph. Scenarios for every kind in `invariants/objects-in-composes.feature`;
`implementation-notes/ux-104-end-of-text.md`. Found on the way: UX-107, UX-108, UX-109, PROC-77, SEC-33.

## CI on `main` after UX-104 (2026-12-01)

### SEC-33 · `npm audit` fails the gate: ws in the web and the Neutralino client, minimatch in the layout · P2 · size 3 · fixed
**Measured** 2026-12-01 on CI (`main` at `e32948bd`, job "Python (windows-latest)", `scripts/check_npm_audit.py`): new
advisories, not from a change of ours: ws 8.0.0 to 8.22.2 (high, GHSA-37g9-w4hg-h9qr, memory exhaustion through
automatic pong replies) in `web` (through `@nuxt/devtools`) and `clients/neutralino` (a direct dependency), and minimatch
7.0.0 to 11.0.7 (moderate, GHSA-c859-jr93-m5j4, `escape()` output) in `layout` through TypeDoc. **Fixed:** `npm audit
fix` takes ws to 8.23.1 in both lockfiles; minimatch cannot be overridden (TypeDoc 0.28.20, the latest, calls
`matchOne`, which minimatch 11 lacks: tried, the docs build fails), and TypeDoc never calls `escape()`, so the advisory
is in `[[tool.claudia.npm-audit-allow]]` of `pyproject.toml` with that reason, next to GHSA-g3hv-75wg-m249.
**Then** (the next run, `f18f6dfa`): terser (moderate, GHSA-6jpm-p5cq-9q44, source maps' `sourcesContent` leaks) in
`web` through vite; `npm audit fix` takes it to 5.51.4.

## Fixed by E3.17 (2026-12-02)

One office format interface; import and export on the worker pool (branch `e3-17-office-formats`, D1820–D1824),
merged into `main` at `7a944ad6`; the owner agreed to close these on 2026-12-02.

### CODE-107 · A kept xlsx loses formulas without a word · P2 · size 2 · open
**Read** (architecture review of 2026-11-25): in the patch of a kept xlsx, `written()` (`xlsx_patch.py`) returns the
cell's value and `lost` for a formula Excel cannot say, but `_write_sheet` (`xlsx.py`) never looks at `lost`, so the
formula is written as its value and no `formula` loss is reported; a fresh export reports it (`xlsx_export_losses`).
The same holds for `authorship`, `notes-…`, `agenda` and `reference` on every kept file: a patched export never calls
`*_export_losses`. **First test:** a kept xlsx with a formula Excel cannot say reports `formula` in `export_office`.

### CODE-109 · The patch of a kept odt drops the losses it reports · P3 · size 3 · open
**Read** (architecture review of 2026-11-25): `apply_edits_to_odt` takes a `losses` log and adds `style` and
`removed-<kind>` losses to it (`odt.py`), but the server's patch lambda in `composes.py` (`_export_office`, the odt
branch of `export_with_original`) ignores the log it is given (`_`), so these losses never reach the Export dialog.
`apply_edits_to_pptx` takes no log at all. **First test:** a kept odt whose edit removes a part with a comment says
`removed-comment` in `export_office`'s `losses`.

### CODE-150 · An export can miss the words typed last · P3 · size 3 · open
**Read** (2026-12-01): composes sends typed words in batches through its job queue (`TextSession.run`, `sendPending`);
`exportOffice` uses `attempt`, which does not wait in that queue, so `export_office` can reach the server before the
last words do. **Acceptance (first test):** words typed and not yet sent are in the exported file; a word typed while the
file is being made does not wait for the export.

### PERF-15 · Exporting a kept workbook recalculates the live model on the event loop · P2 · size 2 · open
**Read** (architecture review of 2026-11-25): `export_office` runs synchronously in `dispatch`; the patch path hands the
live model to the xlsx and ods patches, which both call `current.calc.recalculate_all()` (`xlsx.py`, `ods.py`): a full
recalculation on the loop for every export of a kept workbook, while everybody else's edits wait. The loss walk
translates every formula a second time. Not timed. Belongs with A1 (the execution model). **First test:** another
person's `ping` is answered within 50 ms while a kept 10,000-formula workbook is exported.

### PERF-16 · Exports to foreign office formats are built on the event loop · P2 · size 2 · open
**Read** (2026-11-30, while designing the fix of PERF-02; not timed). `hub.workers.submit(...)` is used for the import
only (`app.py`, the upload route). Every export is built inside the request method, synchronously, on the loop:
`export_with_original` / `office_export` (`office_export.py`) are called from `composes.py`, `computes.py` and
`creates.py`. Building a docx, odt, pptx or odp is CPU-bound work (translation, zipping), so a large document stops every
other document on the server while it is made. PERF-15 is the part of this that recalculates a kept workbook; this item
is the building itself, for every app and format. The owner's rule of 2026-11-30: converting foreign office formats,
in and out, runs on the worker pool. Belongs with A1 (the execution model); not part of the fix of PERF-02.
**Acceptance (first test).** Another person's `ping` is answered within 50 ms while a 5,000-paragraph document is exported
to docx. **Open question for the design.** The worker needs the document's state as plain data (no live model, no keys),
and the answer must be checked against the revision before it is handed out.

### SEC-34 · npm audit fails on advisories of tar · P2 · size 2 · open
**Measured** (2026-12-02, `scripts/check_debt.py`): the `npm audit` check reports some twenty advisories of `tar` (most
of them high) in the web app's dependencies; nothing of E3.17 changed a `package-lock.json`. **Acceptance:** the
audit is green: `tar` updated through what depends on it, or an override, or an advisory that cannot be fixed recorded
with its reason in `pyproject.toml` (SEC-08).
**Fixed** (2026-12-02): `tar` reaches the web app only through Nuxt's build (`nitropack` → `@vercel/nft` →
`@mapbox/node-pre-gyp`, which asks for tar 7); `web/package.json` overrides it to `^8.0.5`, which has none of the
advisories (Node 22 or newer, as every CI job has). The web app builds, its tests and types pass, `npm audit` finds
nothing.

## Fixed by E10.1, order and groups (branch `e10-1-order-and-groups`, 2026-12-02)

Fixed on the branch, waiting for the owner's acceptance. UX-116, CODE-156 and CODE-157 were found by the code review of
the branch on 2026-12-02; the owner chose to fix all three in this work.

### UX-116 · A screen reader read a slide's objects back to front · P2 · size 2 · fixed
**Measured** 2026-12-02: `SlideCanvas.vue` listed the slide's objects in the order they are painted (the back one
first), so a screen reader read them back to front, against D1740 and BITV 1.3.2 (meaningful sequence). The page now
lists them front first and paints each at its place in the stack (`z-index`, in a layer of its own under the frames
and chips). **Test:** the e2e helpers `front_first` and `_drawn` read the page's order as the front-first order; the
stack-order and groups scenarios check it, and `seen_on_top` that the one in front is painted in front. Composes and
computes list their objects the same way and wait for their stories (owner, 2026-12-01: creates first).

### CODE-135 · Stale "groups come later" · P3 · size 3 · fixed
`claudia_creates/__init__.py`, `model.py` and `claudia_creates_io/pptx.py` said groups come later (E10.4); groups came
with E10.34 (step 8).

### CODE-136 · Composes draws its objects in the order it learned of them · P3 · size 3 · fixed
**Read** 2026-12-01 (branch `e10-1-order-and-groups`, E10.33): `TextObjectLayer.vue` builds the objects it draws from
`Object.values(state.objects)`, the order in which the client learned of them, not from the stack the model keeps. Two
objects that overlap can therefore lie one way for the person who placed them and the other way after a reload or for a
colleague, and Bring to front (E10.33) would show no change. To be fixed in this work (owner, 2026-12-01).
**Acceptance:** of two overlapping objects in a text, the one in front of the stack is drawn in front, the same for every
user and after a reload.
Fixed in step 1: composes draws its objects in the order of its one stack (D1754).

### CODE-156 · Undoing a move in the stack after a colleague's change · P3 · size 3 · fixed
**Read** 2026-12-02 (code review): `RestackObject` undid to the place the object had, so after a colleague added an
object the undo put it one place off, and after one removed an object the undo was refused. The inverse now says the
object it lay right behind (`under`) and goes back behind it (at the place it had, as far as the stack reaches, when that
one is gone). **Test:** `test_stack_order.py` (creates), three cases.

### CODE-157 · `move_objects` did not refit groups · P3 · size 3 · fixed
**Read** 2026-12-02 (code review): the server's `move_objects` sent a plain `MoveObject` for members of a group, so their
group kept its frame and the members could lie outside it (D1746); `move_object` refits. Members moved together are now
one command whose groups are refitted once around all of them (`ObjectModel.members_command`). **Test:**
`test_members_moved_together_keep_their_group_around_them` (server).

### UX-117 · Paste of copied objects needed the clipboard's permission · P3 · size 3 · fixed
**Read** 2026-12-02 while folding the object clipboard's two holds into one (code review): where the page may not read
the system clipboard (a browser that does not grant it), a paste falls back to what this window copied last, but looked
for it among pictures only, so copied objects (D1751) were not pasted. The clipboard now holds a picture or objects in one
place, and the fallback finds either. **Test:** the object clipboard's unit tests; not reproduced in a browser here.

### CODE-148 · A Microsoft font kept in a document can be added to the server · P2 · size 2 · fixed 2026-12-02
**Read** 2026-12-01 while grilling E3.13 slice d (branch `font-sources`): Add font… keeps Calibri in a document, as the
licence allows (D1048, D1056); but the same dialog's *Add to <server>* (D1057), *Add to server…* on a Kept row (D1058)
and Server settings ▸ Fonts ▸ Add fonts… copy it into the server's fonts as a *This server* font collection, and the
server then makes WOFF2 copies of it for browsers. Microsoft's font FAQ forbids copying its fonts to a server and
converting them. Nothing in `claudia_fonts` or `admin_fonts` recognises a Microsoft font. **Decision:** D1806.
**Acceptance:** with an administrator signed in, adding Calibri (and Arial) from a file to the server is refused in
words in all three ways, and nothing is added; keeping it only in the document still works.
**Fix (2026-12-01, branch `font-sources`, accepted 2026-12-02):** `claudia_fonts.windows.comes_with_windows`, checked in
`check_files` (code `comes-with-windows`), the one door every server add passes; `server_problem` on Add font…'s check
and on the rows of Fonts…; `add_font_to_server` refuses a family with any such file, in the person's language; the
dialogs say why. Escaped because of a **spec gap**: D1057 and D1058 never asked which fonts a server may not take.
Details: `implementation-notes/e3-13-code-148-windows-fonts.md`.

## Synced from Taiga, 2026-12-02

### PERF-02 · Journal `fsync` on the event loop for every edit · P2 · verified open
**Evidence (read, `54d1245`; paths re-read 2026-11-30 at `9234615`).** `claudia_document_file/journal.py`
`JournalWriter.append` does `flush()` then `os.fsync()` synchronously (line 194); `filestore.py` `JournalStore._write`
does the same for the plain store (line 69), and so do the chat, branch, discard and snapshot writes. The call path is
`_Live.run` → `connection.handle` (synchronous) → `methods.dispatch` → `document.execute` → store append. So every
keystroke-sized edit fsyncs on the event loop and stalls every document the server holds.
**Fix.** The group commit named in the E2 design (D76 of that document, renumbered D106 here): a writer task off the
loop, several records per fsync, the request acknowledged after its batch is synced. Measure first on a spinning disk
and on a network volume.
**Acceptance.** With a store whose `append` sleeps 50 ms, `ping` latency of other users stays under 20 ms.

## UX-119, the way back from a slide (branch `e6-33-move-to-sheet-build`): fixed 2026-12-03, on `main` 2026-12-05

### UX-119 · A chart on a slide cannot be moved back onto a sheet · P3 · size 2 · fixed
**Reported** by the owner, 2026-12-02, while accepting #605 (E6.33): a chart inserted as a slide of its own has no way
back onto a sheet of cells, while the object menu of a chart on a sheet offers "Move to Slide" (D1475). Only undo puts it
back. D1471 allows the move from a sheet to a slide only. **Acceptance:** the object menu of a chart on a slide offers the
way back; it is one undo step, the chart keeps its name and what it reads, and the slide goes when it is left empty
(D1472).
**Decided** 2026-12-03: where it lands and what it does at the edges (D1867, D1868, D1869).
**Fixed** 2026-12-03: `chart_steps.to_sheet` and `chart_places` in computes, the method `move_to_sheet`, the context menu
"Chart on a Slide". **Tests:** `specs/computes/move-to-sheet.feature` (`tests/e2e/specs/test_move_to_sheet.py`),
`packages/claudia-computes/tests/test_move_to_sheet.py`, `test_server_computes_chart_steps.py`. **Why it escaped:** spec
gap: E6.31 specified the move onto a slide and no way back.

## UX-118 and UX-120, with the channels of charts (branch `e6-33-channels-build`): fixed 2026-12-04, on `main` 2026-12-05

### UX-118 · Retyping a column's header does not change the axis label of a chart · P3 · size 2 · fixed
**Reported** by the owner, 2026-12-02, while accepting #605 (E6.33): a chart reads a named range; she retypes the header
of one of its columns, and the axis label of the chart keeps the old word. **Read:** the insert-chart panel writes the
headers into the axis titles as plain words when it opens (`autofillTitles` in `ChartPanel.vue`; the dialog before it did
the same), so a label that came from the cells is stored like one she typed. The legend is read from the cells and does
follow. **Acceptance:** a label that came from a header follows the header when it is retyped, for a named range and for
cells with "First row is a header"; a label she typed herself stays. Belongs with the channels of #606 (D1862).
**Fixed** 2026-12-04: an axis title is automatic, typed or none (chart format 3, D1875); the automatic one is read off the
header when the chart is drawn. **Tests:** `packages/claudia-computes/tests/test_chart_binding.py`
(`test_an_automatic_axis_title_is_the_header_as_it_is_now`), `specs/computes/chart-channels.feature`. **Why it escaped:** spec
gap: the panel was to save typing, and nobody asked what becomes of a filled-in title when its header changes.

### UX-120 · Removing a sheet that a chart reads is refused with an internal id · P3 · size 3 · fixed
**Measured** 2026-12-04 at the model (found by the draft of slice A of #606): removing a sheet that a chart reads answers "the
sheet “Sheet1” still has the data of the chart “g2” on it". "g2" is the id of the chart's definition, which a person never
sees; she knows the chart by its name. A person cannot reach `RemoveSheet` from the menus today (UX-68), so it shows with
that fix, or through `apply`. **Acceptance:** the refusal names the chart as Name & Describe… does, in English and German, and
says so for each chart when several read the sheet; a definition no chart shows is named in words without an id.
**Fixed** 2026-12-04: the refusal names every chart that reads the sheet by its name, and one that no chart shows in words.
**Tests:** `packages/claudia-computes/tests/test_charts.py`. **Why it escaped:** missing test: the message was never read.
## Marked fixed 2026-12-04 with the owner's agreement: bug eater batch 7, and earlier work already on `main`

Batch 7 (SEC-19, SEC-30, UX-91, UX-108, UX-109, UX-111) reached `main` on 2026-12-04 with CI green. The others were fixed
by batch 5, batch 6 and the rotation work (E10.31, E10.32) and stayed open in the tracker; re-checked 2026-12-04 against
the commits and their tests (`test_*_io_turning_files.py`, `test_server_audience.py`, the layout tests: all pass).
UX-93 stays open: the banner is gone, `--ink-soft` is still undefined in two dialogs.

### SEC-19 · Imports have no memory cap · P2 · fixed
Imports run on `hub.workers`; `check_package` refuses bombs by declared size, but a 512 MiB package may still build a
model several times that size, in the server's own address space. **Fix.** Run import in a worker process with a
resource limit (`RLIMIT_AS`), or lower the defaults for a public demo. **Acceptance.** A hostile 500 MiB part of
many small nodes is refused with a sentence and the server stays up.
**Also:** SEC-11 (no back-off on failed logins) is P2, not P3, for as long as the demo is public.
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 7, `batch-7`, D2017; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-7.md`.

### SEC-30 · A raw asset skips the picture checks of add_image · P2 · size 2 · fixed
**Read** (batch 5, reviewing the list of who may send which change, D2007): `add_image` decodes a picture, checks it and
sanitises an SVG before it becomes an asset; a person who sends `core.DefineAsset` or `core.UpdateAsset` through `apply`
gives the asset's data directly, and `ImageAsset.from_data` checks its size and format but does not sanitise an SVG.
Claudia's own pages show pictures only through `<img>`, where an SVG's scripts never run, so the editor is not attacked;
but an export (odt, docx, pptx, odp, xlsx, ods) or a downloaded picture carries the SVG as it was given to programs that
may run it. **Acceptance:** an SVG with a script sent as a raw `DefineAsset` is refused or stored sanitised, the same as
through `add_image`; the decision is whether the asset kinds become changes only the server makes (D2007) or whether
`from_data` sanitises wherever an asset comes in (also a document file or an import).
**Narrowed by batch 6** (D2016): the person's way in went with `apply`. What is left: an asset read from a document
file or an import (`ImageAsset.from_data`) is still not sanitised.
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 7, `batch-7`; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-7.md`.

### UX-91 · In Firefox the down arrow does not go into a new table · P2 · size 2 · fixed
**Measured** by the first Firefox job that ran (CI on `batch-3`, twice): `test_objects_in_composes.py::
test_i_can_work_in_a_new_kind_straight_away[table]` fails at "Ctrl+Home, End, ↓": no box has the caret
("expected 'r1/c1', the page shows None"); 44 other scenarios pass in Firefox. Read, not run (Firefox cannot be
installed in this workspace, and CI's screenshots cannot be downloaded from it): the editor decides that the caret is on
the last line of the paragraph from the rectangle of the collapsed selection (`onEdgeLine` in `TextEditor.vue`), which
Firefox reports differently at the end of a line. A first guess (the table not there yet when it was inserted) was
tried on CI and was wrong. **Until it is fixed** (the owner, 2026-11-25) the scenario "I can work in a new <kind>
straight away" of `invariants/objects-in-composes.feature` carries no `@firefox` tag; put it back with the fix.
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 7, `batch-7`; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-7.md`.

### UX-108 · Typing at an object's place carries the object along · P2 · size 2 · fixed
**Measured** 2026-12-01 in Chromium (the "use it before delivery" journey of UX-104): a LaTeX container inserted into
an empty last paragraph hangs from its place 0; Ctrl+End and typing "Below the formula." put the words at that place,
and the object's place moves along behind them, so the container moves right by the width of the words as they come
(the object is drawn at the place it hangs from, D1023). D1780 says the words typed there go on *after* the object's
place. The same holds wherever words are typed at the place an object hangs from. **Acceptance:** a scenario in
`invariants/objects-in-composes.feature`, for every kind that floats: typing at the end of the paragraph an object hangs
from leaves the object where it was on the page, and the words follow its place; to decide first with the owner: what
typing at an object's place in the *middle* of words does (today: the same, the object goes along).
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 7, `batch-7`, D2018; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-7.md`.

### UX-109 · The caret jumps into a paragraph made after a click elsewhere · P3 · size 3 · fixed
**Seen** 2026-12-01 in a test of UX-104: Ctrl+End past a table of contents that ends the text asks the server for a
new paragraph (D1331's way, D1780); a click at the start of "Before" before the answer came was followed by the caret
jumping to the new paragraph when the answer came (`land` in `TextEditor.vue` puts the caret there after
`add_paragraph_after`). The same path serves a table. **Also seen** in Firefox on CI (2026-12-01, `main` at
`a44ed20b`): a click below a table of contents that ends the text and "Next" typed at once gave "ext": a key typed
before the answer is lost. **Acceptance:** scenarios: a click elsewhere while the paragraph is being made keeps the
caret where the click put it, and the paragraph is still made once; keys typed before the answer land in it.
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 7, `batch-7`; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-7.md`.

### UX-111 · Ctrl+Backspace and Ctrl+Delete cut German words apart · P3 · size 3 · fixed
**Read:** `wordStart` and `wordEnd` (`web/app/lib/paragraphs.ts:246–259`) test `/\w/u`, which matches only ASCII
letters, digits and `_` even with the `u` flag; ä, ö, ü, ß and every other letter outside ASCII end a word. They serve
Ctrl+Backspace, Ctrl+Delete and the pending-word cut (`text-session.ts`). **Acceptance:** with the caret after
"Grüße", Ctrl+Backspace deletes the whole word; the same for Ctrl+Delete before it, in Firefox and in the GTK client.
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 7, `batch-7`; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-7.md`.

### SEC-22 · A viewer still receives who wrote which stretch · P2 · wontfix
**Evidence (read, `e2-document-sec`).** The authorship (`runs`) of every block is part of the content state: the `blocks`
method, the `text` events, the snapshot and so the viewer's own sealed file (content key) all carry it. D1261 says the
viewer's "show who wrote what" should have no data behind it. **Options.** (a) Mask `runs` for a viewer live and in her
file (a viewer's snapshot would be written without them: a second snapshot); (b) accept the authorship as content and say
so in D1261. **Proposal:** (b) until the owner says otherwise, because masking in the snapshot means the content is stored
twice. Not built either way.
**Decided** 2026-11-25 by the owner, option (b): who wrote which stretch is content (note of that day in D1261).
**Guard** on `batch-5`: `test_a_viewer_receives_who_wrote_which_words_as_part_of_the_content`.
**Closed** 2026-11-25: wontfix 2026-11-25: the owner decided that who wrote what is content (note in D1261; batch 5 added a guard); see `implementation-notes/bug-eater-batch-5.md`.

### SEC-24 · An owner's export carries private chat messages · P2 · size 2 · fixed
**Read:** `_export_claudia` in `claudia_server/protocol.py` writes `chat_payloads(ctx.document.chat)`, every message,
when an owner exports with the history; the `chat` method gives each person only the messages for everybody and those
to or from her (`readable`, same file). So an owner's file holds private messages between two other people that she
cannot read in the document, and anybody she gives the file to can. (D2005 already keeps private messages out of the
note an imported export brings; this is the export itself.) Found by a helper (PROC-37), confirmed by reading.
**Acceptance:** an export of a document in which Ben wrote privately to Cleo holds no such message when Ann exports it;
one Ann wrote or received privately, the owner decides (keep, or leave out too).
**Fix** on `batch-5` (D2008): `audience.Reader` decides what a person may read of the chat; the export with history,
the chat log, the redaction numbers and the live push ask it. **Test:** Ann's export holds "for everybody", her own
private message and Ben's to her, not the messages between Ben and Cleo (red: both were in it).
**Fixed** 2026-11-25: fixed 2026-11-25 (bug eater batch 5, `batch-5`, D2008); see `implementation-notes/bug-eater-batch-5.md`.

### SEC-26 · A viewer's office export carries who and when from the history · P2 · size 3 · fixed
**Measured** (triage of 2026-11-25): a viewer's `log` is refused, but her odt from `export_office` carries
`meta:initial-creator`, `meta:creation-date`, `dc:creator` and `dc:date`, and her docx `dc:creator`, `lastModifiedBy`,
`created` and `modified`: `export_info(ctx.document.log, …)` (`claudia_composes_io/_history.py`, used by
`composes.py`'s `_export_office`; computes and creates the same, by reading). With tracked changes, each open suggestion
is dated from the history too. **Batch 5** (owner, 2026-11-25): for a person whose role does not hold the history, the
export says neither who made or changed the document nor when; a suggestion keeps its author (who wrote what is
content, SEC-22) and is dated with the time of the export. **First test:** a viewer's odt and docx carry no creator,
changer or date from the history.
**Fix** on `batch-5` (D2008): the office exports of the three apps take the history from `Reader.log`, empty for a
role without its key; a viewer's open suggestions are dated with the export. **Test:** a viewer's odt, docx, xlsx, ods,
pptx and odp carry no creator, changer or date from the history (red in all three apps).
**Fixed** 2026-11-25: fixed 2026-11-25 (bug eater batch 5, `batch-5`, D2008); see `implementation-notes/bug-eater-batch-5.md`.

### SEC-27 · A picture's local path is readable by everyone who can open the document · P2 · size 2 · fixed
**Measured** (triage of 2026-11-25): `add_image` takes a `source_path`; it is stored in the picture's `ImageImport`
(`claudia_core/assets.py`), in the content state and in the command in the history. `objects` and the pushed events
mask it for everybody but the importer (`ImageImport.masked`), but `model.serialize()` does not: a viewer's `snapshot`
and her `export_claudia` `content.json` hold e.g. `/home/ann/Private/medical/red.gif`, and so does the content part of
the document file, which every key holder can open. No app sends a path today (a browser cannot know it; the desktop
shells pick the file but pass only its name, D501), so only a caller of the protocol has stored one. **Batch 5**
(owner, 2026-11-25): on a single desktop install it is useful to know where a picture came from, so the path is kept
when the person asks for it on import ("save the path"), and then readable by everyone who can open the document;
otherwise it is not stored at all.
**Fix** on `batch-5` (D2009): Insert ▸ Image has "Don't save the path", unticked, with the hint "Everyone who can open
this document sees it.", shown only when a desktop shell says where the picked file is (GTK and Neutralino now send
`path` with `picked`; a browser never knows it). Ticked, an empty path goes and none is stored (`ImageImport.from_data`).
The per-person mask (`ImageImport.masked`, `to_data_for`) is gone: a kept path is the same for everyone. **Tests:**
server (everyone sees the same path; an empty one is nowhere), core, web (`images`, `shell-bridge`, `local-files`),
both shells' `picked`; each seen red first.
**Fixed** 2026-11-25: fixed 2026-11-25 (bug eater batch 5, `batch-5`, D2009: the path is kept unless the person says not to, and everyone is told); see `implementation-notes/bug-eater-batch-5.md`.

### SEC-25 · An editor can replace the document with a raw `Import` · P2 · size 2 · fixed
**Read:** `apply` (`_apply` in `protocol.py`) decodes any command the registry knows and executes it as the editor; it
refuses only the assistant (SEC-10). `core.Import` is such a command, so an editor can replace the whole content, and
since D2005 also give it a forged `original` ("History of the original" with words nobody said). The app's own import
path is an owner's upload. Found by a helper (PROC-37), confirmed by reading. **Acceptance:** `apply` with an `Import`
from an editor is refused (`forbidden`), and the history is unchanged; the owner says whether any other command is
for the server's own use only.
**Fix** on `batch-5` (D2007): every kind of change says who may send it (`Command.sender`); `apply` decodes with
`registry.for_persons()`, which refuses `Import`, `Setup`, `Checkpoint`, `Redaction`, `Redacted`, `Restore`, `Switch`
and computes' `ApplyCalculated` with `forbidden`, at any depth. `tests/command_senders.json` lists all 91 kinds. **Test:** an editor's `apply` of each
of the seven, alone and inside a `Batch`, is refused and the history unchanged (red: all seven accepted).
**Batch 6** (D2016, owner 2026-11-26): `apply` is gone; no method takes a raw change any more, so the way in is closed
for every kind, not only the eight. **Test:** `test_no_method_takes_a_change_in_its_stored_form`.
**Widened** (2026-11-25, measured)
Not only `Import`: `_apply` (`protocol.py`) decodes every command the registry knows and refuses only the assistant. As
an editor the triage sent `core.Import` (the document wiped, no undo, a forged "History of the original" taken),
`core.Checkpoint` (listed by `checkpoints` as "Approved by legal"), `core.Redaction` (a record that 1 change and 1
message were redacted, when nothing was) and `core.Restore`; all were accepted. `Switch` and `Setup` are of the same
kind. A check of the top-level command alone is not enough: `Batch.from_data` decodes nested commands. No client sends
raw commands (only the server's tests use `apply`). **Batch 5** (owner, 2026-11-25): every command kind says whether a
person may send it, kept in a golden file; `apply` checks every nested command.
**Fixed** 2026-12-02: fixed 2026-12-02 (bug eater batch 6, `batch-6`, D2016: the protocol's `apply` is gone); see `implementation-notes/bug-eater-batch-6.md`.

### UX-51 · The words go round the unturned frame of a turned object · P2 · size 2 · fixed
D1226: in composes the wrap (D1061) of a turned object uses the box that holds the turned frame. Not built (D1228 says so:
nothing was turned on screen before). Since patch 10 Format ▸ Rotate works in composes, so a turned picture or box lets
words run into its corners, and Page view and print do the same. **Fix.** The layout takes the bounding box of
the turned frame (`layout/`), the editor draws the same. **Acceptance.** Turn a wrapped picture by 45° and by 90°: no line
of words enters the turned box in the editor, in Page view and in print, and the DOCX/ODT export writes the wrap of the box.
An exact outline for the wrap is a later story (D1226).
**Measured** 2026-11-30 on `main` at `b49fe65` (rotation survey): a text box and a square shape turned by 30° lie over the
lines above and below them, a picture turned by 90° over the start of the next paragraph, the same in the Flow view,
the Page view and the PDF: both take the unturned frame (`exclusionsOn` in `layout/src/apps/composes.ts`,
`web/app/lib/wrap-flow.ts`).
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-115 · Composes print drops the shapes and pictures made in the editor · P2 · size 1 · fixed
**Measured** 2026-11-30 on `main` at `b49fe65` (rotation survey, Chromium, server with its fonts): in a new text, a
rectangle (Insert ▸ Shape) and a picture (Insert ▸ Image…), each in its own paragraph, show in the Flow and Page views;
File ▸ Print… notes "An object cannot be printed: its outline is missing" and "…: its picture is missing", the shape is
not printed and the picture is printed as an empty dashed box (`drawObject`, `layout/src/apps/objects.ts`). The same
with nothing turned. **Read:** `TextSession.printExtras` (`web/app/lib/text-session.ts`) turns every failed or
unexpected answer of `shapes` and `images` into an empty list (`.catch(() => [])`); which of the two comes back
without the object's outline or picture was not traced. **Acceptance:** a text with a rectangle and a picture made in
the editor prints both, with no note, in the preview and in the PDF.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-116 · Composes print places floating objects elsewhere than the editor · P2 · size 2 · fixed
**Measured** 2026-11-30, same run as CODE-115: a text box, a shape, a picture and a container inserted in paragraphs
2 to 5 (wrap "above and below", the default for a new object) stand each above its own paragraph in the Flow and the
Page view; in the preview and the PDF the words of paragraphs 2 to 5 run on without a gap, and one gap after the first
paragraph holds what is drawn of them. The cause was not read (`standing` and the wrap passes of
`layout/src/apps/composes.ts`). **Acceptance:** the four objects stand at the same place on the page in Page view, in
the preview and in the PDF, within a tolerance of 2 pt.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-117 · A container never prints in a text or on a sheet · P2 · size 2 · fixed
**Measured** 2026-11-30, same run: a LaTeX container drawn on screen in composes and in computes is missing from the
preview and the PDF, turned or not, and no note says so (in creates it prints). **Read:** `drawObject` leaves out a
container without `image` on purpose (D390); creates passes the container's picture
(`slideObjectsOf`, `pictureOf(containers[…])` in `web/app/lib/print/sheet-document.ts`), but the sheet's
`picturesOf` passes only `pointer(o, 'image')`, which a container does not have; composes was not traced.
**Acceptance:** a drawn container prints as its picture in all three apps; one that has no picture yet gets a note.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-118 · Sheet print cuts a turned object at its unturned frame · P3 · size 3 · fixed
**Measured** 2026-11-30, same run: a picture on a sheet turned by 30° prints with the corner that hangs below its
unturned frame cut off flat, in the preview and in the PDF. **Read:** `layout/src/apps/computes.ts` tests whether an
object reaches the printed part with its unturned `rect`, and the main part the objects are cut at does not take a
turned object's bounding box into account. **Acceptance:** a picture turned by 30° and one turned by 90° print whole,
and the page cuts and the print area count their bounding box (as composes' wrap does, D1226).
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-129 · The Page view was always a Letter page · P2 · size 2 · fixed
**Found and fixed** 2026-11-30 by workstream A of the rotation work (branch `rotation-drawn`, E10.31), not merged yet. The composes Page view laid the text out on a fixed Letter page, so with another page setup its lines broke
differently from the preview and the PDF, and CODE-116's 2 pt acceptance could not be met. **Fix:** the Page view
uses the document's paper and margins (decision on `rotation-drawn`). **Acceptance:** an A4 text breaks its lines at the same words in the
Page view, the preview and the PDF.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-130 · Print hung an object 3 pt higher than the editor · P3 · size 3 · fixed
**Found and fixed** 2026-11-30 by workstream A of the rotation work (branch `rotation-drawn`, E10.31), not merged yet. Print hung a floating object at the top of its line; the editor measures it from the top of its character's
letters, 3 pt lower at body size. **Fix:** print uses the letters' top too (decision on `rotation-drawn`). **Acceptance:** an object stands
within 2 pt of the same place in the Page view and in print.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-131 · An editor float's top margin pushed the lines before it down · P2 · size 2 · fixed
**Found and fixed** 2026-11-30 by workstream A of the rotation work (branch `rotation-drawn`, E10.31), not merged yet. In the editor, the top margin of a wrap float (`wrap-flow.ts`) pushed down the lines of its paragraph that come
before it (the second limit D1068 names). **Fix:** the float is hung where its band starts, with no margin above it
(decision on `rotation-drawn`). **Acceptance:** the lines before an object's band keep their place when the object is added.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-132 · A paragraph pushed off a page was printed under the object · P2 · size 2 · fixed
**Found and fixed** 2026-11-30 by workstream A of the rotation work (branch `rotation-drawn`, E10.31), not merged yet. When an object's band pushed a paragraph's rows past the end of a page, print drew them under the object, and the
wrap passes never settled ("did not settle in six passes"); the same on `main`. **Fix:** a row an object pushes off a
page starts the next page (decision on `rotation-drawn`). **Acceptance:** such a text prints its paragraph on the next page and settles.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.31, `rotation-drawn`, D1700–D1708); see `implementation-notes/rotation-drawn.md`.

### CODE-119 · pptx: an object read upright loses the file's turn when it is patched · P2 · size 2 · fixed
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): an object whose turn
cannot lie on the slide is read upright (`_turned_place`, `claudia_creates_io/pptx.py`; the import reports `turn`).
When the person later changes it (its words, say), the patch of the kept file writes `shape.rotation = body.rotation`
(`_patch_shape`), that is 0, and the file's turn is gone without an export loss. **Acceptance (E10.32 rule: a kept
file's turn and place change only when the person changed them in claudia):** such an object, given new words and
exported to its kept pptx, keeps the file's `rot`.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.32, `rotation-files`, D1720–D1725); see `implementation-notes/turned-objects-in-office-files.md`.

### CODE-120 · odt: turning a file's frame placed from the paragraph or the page makes it jump · P2 · size 2 · fixed
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): the patch of a turned frame or box
(`_odt_pictures.py`, `_odt_boxes.py`) places it with `odf_place(..., dx, dy)`, and `odf_offset_of` (`_wrap.py`) reads
a place measured from anything but the character and the line as 0, 0, so a file's frame placed from the paragraph or
the page moves when it is turned. A box turned back upright does not get the file's `svg:x`/`svg:y` back (a picture
does). **Acceptance:** a frame and a box placed from the paragraph and from the page, turned by 30° and back to 0° in
claudia, stand where the file had them, measured in LibreOffice.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.32, `rotation-files`, D1720–D1725); see `implementation-notes/turned-objects-in-office-files.md`.

### CODE-121 · docx: kept drawings without `a:xfrm` are not turned; turned drawings wrap round the unturned frame · P3 · size 3 · fixed
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): `restyle` (`_docx_boxes.py`,
`_docx_pictures.py`) sets `rot` only where the drawing has an `a:xfrm`, so a turn of such a kept drawing is not
written and nothing says so. Fresh and patched turned drawings are written with `<wp:effectExtent l="0" t="0" r="0"
b="0"/>`, so Word wraps the words round the unturned frame, not the bounding box (D1226). **Acceptance:** a kept
drawing without `a:xfrm` turned in claudia is turned in the file; a turned drawing's `effectExtent` covers its
bounding box.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.32, `rotation-files`, D1720–D1725); see `implementation-notes/turned-objects-in-office-files.md`.

### CODE-122 · ods: a turn alone puts a kept picture back at its cell's corner · P3 · size 3 · fixed
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): `_change` in `ods_picture_patch.py`
counts a turn as a change of place and writes the place from the model's anchor (`place_of`), which drops the file's
own offset in the cell; the xlsx patch keeps it (`xlsx_picture_patch.py`). **Acceptance:** a picture of a kept ods,
placed off its cell's corner, turned by 30° in claudia, keeps its offset in the file.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.32, `rotation-files`, D1720–D1725); see `implementation-notes/turned-objects-in-office-files.md`.

### CODE-123 · pptx: empty placeholders can count as a `turn` loss · P3 · size 3 · fixed
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): in `pptx_import_losses`
(`pptx.py`), a title or body placeholder with no words is not read in, but falls through to `_cannot_turn`, so a turned
empty placeholder that would not fit is reported as `turn`. **Acceptance:** a deck whose only turned object is an
empty placeholder reports no `turn` loss.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.32, `rotation-files`, D1720–D1725); see `implementation-notes/turned-objects-in-office-files.md`.

### CODE-124 · odp leaves out a turned object that sticks out of the slide · P3 · size 3 · fixed
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): `_box` in `odp.py` returns
`"off-slide"` for a turned object whose outline is not on the slide, and the object is not read in; pptx moves it the
least that brings it in (`nudge_into`, D1022) and reads it upright with `turn` only when it can never fit. **Owner,
2026-11-30:** odp does as pptx does. **Acceptance:** the same deck as odp and as pptx comes in with the same objects at
the same places and turns.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.32, `rotation-files`, D1720–D1725); see `implementation-notes/turned-objects-in-office-files.md`.

### CODE-125 · pptx: a flipped text box or shape comes in unflipped, with no loss · P3 · size 3 · fixed
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): `_classify` (`pptx.py`) takes a
text box or shape without looking at `flipH`/`flipV` (a picture is refused when flipped, `turn_of` in
`claudia_opc_io/drawingml.py`). **Owner, 2026-11-30:** claudia has no flip; a flipped object comes in upright with a
`flip` loss, and a kept file keeps its flip unless the object is changed. **Acceptance:** a flipped triangle reads
with a `flip` loss; exported to its kept file unchanged, it is still flipped.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.32, `rotation-files`, D1720–D1725); see `implementation-notes/turned-objects-in-office-files.md`.

### CODE-126 · xlsx, ods: a turned chart comes in upright, with no loss · P3 · size 3 · fixed
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): a chart's turn in the file is
not read (`file_object` in `claudia_computes_io/_charts.py` makes the chart's body without one) and no import loss
says so; charts do not turn (D1021). **Owner, 2026-11-30:** it comes in upright with a `turn` loss, and a kept file
keeps the turn unless the chart is changed. **Acceptance:** an xlsx and an ods with a chart turned by 30° report `turn`
on import and keep the turn in the kept file.
**Fixed** 2026-12-02: fixed 2026-12-02 (E10.32, `rotation-files`, D1720–D1725); see `implementation-notes/turned-objects-in-office-files.md`.

## Round of 2026-11-23 (E10.4 patch 1: layouts in the creates model, branch `e10-4-templates-and-layouts`)

Found while building and reviewing patch 1; the owner asked for all three to be fixed with patch 2 (the first two were
first filed as CODE-79 and CODE-80 in the report, whose numbers `main` had taken by then, then as CODE-83 and CODE-84,
which `main` had also taken when the branch was merged with it on 2026-12-04).

### PERF-12 · Settling the bound copies looked at every bound object after every command · P3 · size 3 · fixed 2026-11-23
**Measured.** 6,000 objects bound to a placeholder: 62.7 ms a command (1.7 ms of 4.7 ms with fewer bound ones, D1531).
**Fix.** The objects of a presentation are an `_ObjectTable` that records what was written and what follows which
placeholder; `settle` looks at the objects that were written, the followers of a placeholder that was written and the
objects of a slide whose layout changed: 4.3 ms. **Test:** `test_bound_copy_work.py` (what was looked at, and that every
slide that follows a changed placeholder is still repaired, also after undo).

### CODE-161 · Undoing a layout change left a bound object where the placeholder had put it · P3 · size 3 · fixed 2026-11-23
**Found** in the review of patch 1: `SetSlideLayout` with a `rebind` that binds an object that was free (or bound to an
inert placeholder) moves it to the placeholder's place; the inverse unbound it but left it there. **Fix.** The inverse
carries `frames`: the place, size, turn and look the objects had; undoing a change from an inert binding is no longer
refused. **Test:** `test_layouts.py`, "undoing the binding of a free object…".

### CODE-162 · The words on a layout could not be redacted by naming the layout · P3 · size 3 · fixed 2026-11-23
**Found** in the review of patch 1: `SlideModel.blank` took slide and object ids only; the full redaction (`parts` none)
did cover the words on layouts. **Fix.** A layout's id is a part that blanks the objects on the layout. **Test:**
`test_creates_redacting_an_import.py`.

## Round of 2026-11-23, second list (E10.4 patch 2: templates, branch `e10-4-templates-and-layouts`)

Found in the review of patch 2 (two reviewers, standards and spec), before it was delivered; each was fixed with a test
that failed first.

### CODE-85 · A junk file in the templates folder stopped the server from starting · P3 · size 2 · fixed 2026-11-23
**Found.** `TemplateLibrary.reload` caught `ValueError` and `OSError`; `ExportRefused` is neither, so a file that is no
export raised at start. A second file with the name of an added template, or one called `basic.claudia-export.zip`,
was kept. **Fix.** `DocumentFileError` is caught too; such files are left out and logged. **Test:**
`test_server_template_library.py`, "a file that is no export at all…", "…cannot take the name of another template…".

### CODE-86 · A crafted template made the admin routes answer 500 · P3 · size 3 · fixed 2026-11-23
**Found.** `check_template` caught four kinds of error; restoring a state with a `diagrams` entry raises
`NotImplementedError`. **Fix.** A state nothing can restore is "this is not a presentation", whatever raised.
**Test:** `test_templates.py`, "a state that cannot be restored in any way…".

### CODE-87 · A template name could hold line breaks and bidirectional controls · P3 · size 3 · fixed 2026-11-23
**Fix.** The name and the purpose are plain text in one line (`TemplateInfo`), a translated refusal. **Test:**
`test_templates.py`, "the name and the purpose of a template are one line of plain text".

### CODE-88 · Check and add disagreed about a taken name; the deck was made before the desk was asked · P3 · size 3 · fixed 2026-11-23
**Fix.** `TemplateLibrary.check` is what both share (400 with the sentence); the start route asks `room_for` first.
**Test:** `test_server_templates_api.py`.

### CODE-89 · A new presentation never started from the template that was chosen · P2 · size 1 · fixed 2026-11-24
**Found** by the E2E scenario "A new presentation starts as a copy of the template", in patch 3 before it was
delivered. `startFromTemplate` read the token of the held upload from `token`; the server answers `upload`, so the
document was created without it, as a plain presentation. The unit test had been written with the same wrong key, so it
agreed with the code and not with the server. **Fix.** The client reads `upload`; the unit test uses the server's real
answer. **Test:** `web/tests/templates.test.ts` and `tests/e2e/specs/test_templates.py`, "A new presentation starts as a
copy of the template".

### CODE-90 · A template's card counted the layouts it hides · P3 · size 3 · fixed 2026-11-24
**Found** looking at the screenshot of the New presentation cards: a template of three layouts that hides Basic said
"4 layouts"; the admin check listed Basic too. **Fix.** `offered_layouts` names only the layouts a person can choose,
for the list and the check. **Test:** `test_server_template_library.py`, "a template names the layouts a person can
choose…".

### CODE-91 · Starting from a template said "… is here. The file was not kept" · P3 · size 3 · fixed 2026-11-24
**Found** in the screenshot of Change theme: the notice for an imported file came up after a presentation was made from
a template, though nobody gave a file. **Fix.** `OpenDialog` announces an import only when the person gave a file.
**Test:** `test_templates.py`, "When I start a new presentation from it" fails when the page says anything about a file.

## Round of 2026-11-24 (reported by the owner on the branch `e10-4-templates-and-layouts`)

### UX-78 · Keys typed in Name & describe… moved and deleted the text box behind the dialog · P1 · size 1 · fixed 2026-11-24
**Measured** in a real browser, in creates. A text box on a slide, not selected; right click, Name & describe…; with the
cursor in the Name field the arrow keys moved the text box (about 6 px a key), and Backspace deleted it while the dialog
stayed open; Apply then said that there was nothing called by the object's internal name. **Cause.** The slide's key
handler lets keys through only from an element with `role="dialog"`; the dialog is a native `<dialog>` without that
attribute, drawn inside the slide's element, so every key bubbled up. The same was true of Image properties on a slide.
**Fix.** `keysAreTheirs` (D1541). The grid of computes was checked and is not affected: its dialogs are outside its
keyboard area. **Tests:** `key-owner.test.ts`; `describe-creates.cjs` (the scenario "The keys typed in the dialog belong
to the dialog…" in `names.feature`); `describe.cjs` for computes.

## Marked fixed 2026-12-04 with the owner's agreement: bug eater batch 8

Batch 8 (PERF-17, PERF-18, PERF-21) reached `main` on 2026-12-04 (`3a6f5f22`) with CI green. The owner widened PERF-21 to
odt and PERF-17 to the reading of every entry of the document file.

### PERF-17 · An export reads the kept original on the event loop · P3 · size 3 · fixed
**Read** (2026-12-02): `office_export.export_job` calls `ctx.original()` (the sealed store decrypts the file) on the
event loop; only the file itself is made in the pool (D1822). The budget tests of E3.17 pass with it for a small
original. **Acceptance:** a large kept original is read off the loop (a thread, once the sealed store is known to be
safe there), and another document's ping stays within 50 ms while it is.
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 8, `batch-8`, D2022; widened: `read_original` unpacked every entry; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-8.md`.

### PERF-18 · An import parses its file twice · P3 · size 3 · fixed
**Read** (2026-12-02): E3.17's grilling (Q16) asked that an import read each file once; `OfficeFormat.read` is one call
now, but each format's `_read` still calls its reader (`docx_to_text`, `xlsx_to_workbook` …) and then its
`*_import_losses`, which opens and parses the file again. **Acceptance:** each format reads the model and what it does
not show in one pass; the import tests show the same documents and the same losses.
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 8, `batch-8`, D2021; all six formats; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-8.md`.

### PERF-21 · A docx import takes far longer than its length · P2 · size 2 · fixed
**Measured** (2026-12-04, while measuring SEC-19's memory): a docx of short paragraphs took 62 s to import at 1 MiB and
more than 110 s at 3 MiB, so the time grows much faster than the file. The import runs in the worker pool, so one such
file holds a worker for minutes, and a few hold the whole pool (CODE-151: the others are then refused). Where the time
goes was not measured. **Acceptance (first test):** importing a docx of twice as many paragraphs takes at most about
twice as long; a 1 MiB file of short paragraphs is read in a few seconds.
**Fixed** 2026-12-04: fixed 2026-12-04 (bug eater batch 8, `batch-8`; widened to odt, same cause; on `main` 2026-12-04); see `implementation-notes/bug-eater-batch-8.md`.

## PROC-83, the end-to-end job in two parts (branch `proc-83-split-e2e`): fixed 2026-12-05, on `main` 2026-12-05

### PROC-83 · The Chromium end-to-end job runs at its time limit · P3 · size 3 · fixed
**Measured** on CI of branch `proc-79-80-e2e-reporting` (2026-12-04): the job "End to end (Chromium)" took 39 minutes
(run 47290313586), was cancelled at its limit of 45 minutes (run 47297772998: pytest 2,300 s instead of 1,944 s for the
same 492 passed, 359 skipped and 25 xfailed), passed on a rerun, and took 44.4 minutes on the next commit
(run 47310613069). The tests did not change between these runs; the runner's speed did. The limit went from 30 to 45 on
2026-12-01 (PROC-77) and every new scenario adds to the time. **Acceptance:** the job ends well within its limit on a
slow runner, for instance by splitting `tests/e2e` from the `web/e2e` scripts into two jobs, or a higher limit with the
reason in `ci.yml`; a run that is cancelled by the limit is no longer a sign that the tests got slower.
**Fixed** 2026-12-05: CI runs `./run-e2e.sh regression` in two jobs side by side, tests/e2e (`--only pytest`) and the
scripts of web/e2e (`--skip pytest`), from the one list (D1452); `run-e2e.sh` has `--skip` for it. **Tests:**
`tests/test_ci_workflow.py` (`test_the_two_parts_of_the_chromium_job_run_the_whole_list`). **Why it escaped:** the job
grew a scenario at a time; nothing watched its time against its limit.

## Found and fixed while binding the object invariants (2026-12-05; branch `invariants-test-lib`)

### UX-128 · A picture the words go round jumps when it is dragged sideways · P2 · size 2 · fixed
**Seen** in the composes invariant (picture rows: a colleague sees what I do, the round trip through odt and docx): a
new picture hangs from the end of "Before" and wraps *above and below*; dragged 40 px to the right it also went 40 px up
and the words of "Before" sat beside it. The record of 2026-12-05 (branch `image-behavior-in-composes`) showed the same
with a picture anchored mid-text: *around*, dragged right or left, it jumped to the left edge; *above and below* hung
from the end of a line with a large negative `dx`.
**Cause:** a drop hangs the object from the character nearest its top-left corner (D1023) and keeps how far it is from
that character's place. That place was read with the object's own room (D1068) still in the lines, which pushes the
words down or aside; once the object hung there, its place was measured without its own room (`measureFloats`,
`wrap-flow.ts`), so the offset no longer matched and the object jumped by the room it took.
**Fix:** `placeAt` and `spotOf` (`TextEditor.vue`) read a dropped object's place as `measureFloats` will: without its own
room and the room of the objects that hang after it (`withoutRoom`); the anchor mark while dragging reads it the same way.
**Acceptance:** the owner (2026-12-05): a picture dragged sideways stays in its lane and moves to the side, above the
words of "Before". The invariant "I can work in a new <kind> straight away" checks it (a drag to the side keeps the
height, `Placed.work_with_mouse`), and the picture rows of the composes invariant pass.

### UX-134 · Insert in computes had no Text Box and no Shape · P3 · size 1 · fixed
**Seen** binding the computes invariant (2026-12-06): "I insert a text box on "Board"" found no Insert ▸ Text Box and no
Insert ▸ Shape in computes; a slide tab's tool bar has Text, Circle, Rectangle and Triangle, but the menu (and its keys)
did not, while composes and creates have them and the owner's menu workbook lists them for computes (group 1, after
Image…; they were on `NOT_BUILT_YET` in `tests/test_menu_workbook.py`).
**Fix:** computes' Insert has Text Box and Shape ▸ Circle, Rectangle, Triangle (`manifest.py`, regenerated), with the
keys of the other apps. They place on the slide shown as its tool bar does (`Workspace.vue`); on a sheet they say why
not: "Text boxes and shapes go on a slide: show a slide tab first."
**Acceptance:** on a slide tab of a workbook, Insert ▸ Text Box and Insert ▸ Shape ▸ Rectangle put one on the slide; the
text box and shape rows of the computes invariant insert them through the menu.

### UX-135 · Name & Describe… on a computes slide opened for the cells · P2 · size 1 · fixed
**Seen** binding the computes invariant (2026-12-06): with a shape selected on the slide tab "Board", Name & Describe…
showed an empty name and "Cells need a name before they can be described"; the `#` list named the shape "Shape 1".
**Cause:** `openDescribe` (`Workspace.vue`) asked only the grid for its selected object and otherwise took the cells
selected on the sheet, though on a slide tab no grid is shown; `thingInFocus`, used by references, already asked the slide.
**Fix:** on a slide tab Name & Describe… opens for the slide's selected object, or for the slide when nothing is selected.
**Acceptance:** on a computes slide, Name & Describe… shows the selected object's name ("Shape 1") and saves a new one;
the computes invariant's rows that read an object's name pass.

### PROC-84 · The Firefox end-to-end job ran past its time limit · P2 · size 1 · fixed
**Seen** on CI of branch `invariants-test-lib` after `main` was merged into it (2026-12-06, run 47636345027): the job "End
to end (Firefox)" ran past its 60 minutes and was cancelled. `main` alone took 49 minutes there (run 47635353406) and the
branch alone 41 to 49; together, with the computes and creates invariants, they no longer fit in one job. A cancelled job
reports nothing of the specs it did not reach.
**Fix:** the Firefox job is a matrix of two shards of whole files (`./run-e2e.sh specs --browser firefox --shard 1/2` and
`2/2`), dealt as the Chromium specs are (`tests/e2e/conftest.py`, PROC-83): 464 and 483 of the 947 tests Firefox runs,
together every one of them once. `--shard` already reached the specs (the runner puts it in the environment of every
pytest it starts); its help now says so. `tests/test_ci_workflow.py` checks that every shard has a job.
**Acceptance:** both Firefox jobs end well within their 60 minutes and together run the specs one job ran before.

### UX-137 · Escape left the layout editor only when the keyboard was on the slide · P3 · size 1 · fixed
**Seen** on CI of branch `invariants-test-lib` (2026-12-06, runs 47636345027 and 47645225402): "Done and Escape return to
the slide I came from" (`specs/creates/layout-editor.feature`, the Escape row) failed in both: after Escape the editor's
band stayed. It passed alone and on `main`, where the files run before it in another order.
**Cause:** the layout editor heard Escape only on the stage around the slide (`@keydown.capture` on `.stage`,
`SlideWorkspace.vue`); with the keyboard anywhere else on the page (nothing focused, as after a click beside the slide),
Escape reached nobody. Which it was depended on what the person, or the test before, had done last.
**Fix:** while a layout is edited, Escape is heard on the whole page (a listener on the window, in the capture phase as
before, so that a selection is still there to be let go of first). It still does nothing while something is selected,
while a field is written in, or in a dialog or a menu, which have Escape of their own.
**Acceptance:** with nothing focused, Escape leaves the layout editor for the slide it came from; the step "I press
Escape" now presses it so, and the Escape row passes (it failed every time before the fix).

### UX-126 · A screen reader does not hear an object's own name · P3 · size 2–3 · fixed
**Seen** in the composes invariant "A <kind> has a name nobody else has, and a description for people who cannot see it"
(text box row): after a text box is given a description in Name & describe…, its accessible name is "Text box: What we
grow, by crop, Above and below the object" and it has no accessible description. `objectName`
(`web/app/lib/descriptions.ts`) builds the label from the kind and the description (or the words, for a text box or a
shape), and the composes object layer (`TextObjectLayer.vue`) adds the wrap; the object's own name (D550, the one in
Name & describe… and the `#` list) is not in it. Creates' slide (`SlideCanvas.vue`) uses the same function; the sheet's
objects (`SheetGrid.vue`) name them their own way. A table was fixed the same way (UX-89). **Acceptance:** the
invariant's rows of every pilot kind in the three apps: a screen reader reads the object by its name, and its
description as its description (the kind and the wrap may follow the name, as the table does). The rows are
`@pending:UX-126` until then.
**Fix:** an object is read by the name it goes by (D550), and its description is its accessible description, in the
three apps (`spoken`, `descriptions.ts`; `TextObjectLayer.vue`, `SlideCanvas.vue`, `SheetGrid.vue`): the name is its
`aria-label`, the description a hidden element its `aria-describedby` points at. One with no name yet, or a decoration,
is read as before (`objectName`). **Tests:** `web/tests/descriptions.test.ts`; the rows of "A <kind> has a name nobody
else has, and a description …" in the three invariants files, `@pending` no more.

### UX-127 · Enter on a composes text box or shape reached with Tab only selects it · P3 · size 1 · fixed
**Seen** in the composes invariant "I can work in a new <kind> straight away" (text box row): from the words, Tab puts
the keyboard on the text box, but Enter only selects it; a second Enter opens it for writing. `onKey` in
`TextObjectLayer.vue` means Enter (or F2) to open it at once (`beginEdit`). A keyboard user who presses Enter once and
types writes nowhere. A shape does the same (seen in the shape row). **Acceptance:** Tab to the text box or the shape,
one Enter, and what is typed goes into its words; the invariant's text box and shape rows of that scenario are
`@pending:UX-127` until then.
**Cause:** Enter on a box that was not selected yet opened its editor and asked for the box (its lock) at once; the lock
came back and the layer was drawn again, the new editor lost the keyboard and closed. **Fix:** `beginEdit`
(`TextObjectLayer.vue`) waits for the box to be selected (its lock) before it opens the editor, as a slide does.
**Tests:** the composes text box and shape rows of "I can work in a new <kind> straight away", `@pending` no more.

### UX-129 · Drawing a container is an undo step of its own · P2 · size 2–3 · fixed
**Seen** in the composes invariant (container rows, a server given Latin Modern): a container's formula changed and
drawn makes two history entries, "Edited the container …" and "Render"; the drawing is a batch of its own
(`ContainerRenderer`, `claudia_server/containers.py:126`). So:
- "Undo takes a <kind> away, redo brings it back": one Undo after the container was made with its formula takes back
  only its drawing; the container stays.
- "A removed <kind> is gone everywhere, and undo brings it back as it was": a drawing that ends after the container was
  removed is recorded after the removal ("Removed an object", "Render", "undo · Render"), and Undo takes back that
  drawing (of an object that is gone) instead of bringing the container back.
- "A <kind> survives saving as <format> …" (odt, docx) fails in the scenario too, though the same steps pass when they
  wait between them; most likely the same drawing in flight at the export, not confirmed.
**Acceptance:** a drawing belongs to the edit that asked for it (one entry, one Undo), and a drawing that ends after its
container is gone records nothing; the container rows of the three scenarios above pass (`@pending:UX-129` until then).
**Fix:** what the server does for a person's step is a `FollowUp` of the thing it follows (`claudia_core.commands`):
a container's picture is one of its container. When the person's last undo step concerns that thing, the two are one
undo step (`History.record`); else the follow-up is a step of its own, as before. A picture that comes back after its
container was taken away records nothing (`RenderDesk.render_into`). Inserting a container and writing its formula are
two steps, as inserting a text box and typing in it are: the tests' container is made in both
(`Container.STEPS`). **Tests:** `test_history.py` (a follow-up joins, one of something else does not, its data round
trips); `test_server_containers.py` (one undo takes text and picture; a picture after the removal records nothing);
the container rows of "Undo takes a <kind> away", "A removed <kind> …" and "… survives saving …" in composes and
computes, `@pending` no more.

### UX-130 · The history names a container by an internal id · P3 · size 1 · fixed
**Seen** in the composes invariant: changing a container's formula shows "Edited the container ra6ceeb3b" in the
history, the id of the container's record, where the history names other objects by their name or kind (UX-60 is the
same for a drag). **Acceptance:** the entry names the container as the `#` list does (its name), or "the container".
**Fix:** `UpdateAsset.summary` says "Edited the container" (or chart), without the id of its record. **Tests:**
`test_asset_store.py`.

### UX-131 · A container's description stays that of its first formula · P3 · size 1 · fixed
**Seen** in the composes invariant: a container drawn as "x^2" and changed to "x^2 + 1" is still described as "latex:
x^2", on screen (its accessible name) and in an odt or docx it is exported to (D464). The renderer writes a default
description only when the object has none (`DescribeObject … default_alt`, `claudia_server/containers.py`), so the one
written at the first drawing stays. **Acceptance:** a description the renderer wrote follows the formula; one a person
wrote is kept.
**Fix:** the renderer writes the description again with each picture when the one there is its own: the picture's
title, or "<kind>: <text>" (`_said_by_renderer`, `containers.py`); what a person wrote is kept. **Tests:**
`test_server_containers.py` (the renderer's description follows the text; a person's stays).

### UX-132 · The creates editor shows no thumbnails of its slides · P3 · size 3 · fixed
**Seen** while binding the creates invariant: "the thumbnail of "Opening" shows it once" and "there is no <kind> … in
its thumbnail" have nothing to read. The slides are tabs at the foot of the workspace (`SlideWorkspace.vue`), with
their names only; small pictures of the slides are drawn only in the show's overview ("All slides", `PresentShow.vue`,
with `SlideView.vue`). E16.6 (Corkboard in creates) will show a card per slide with its thumbnail, but as a view of its
own, not beside the slide being edited. The owner (2026-12-05): logged as a gap, the rows pending on it.
**Acceptance:** the editor shows a thumbnail of each slide (as the show's overview draws one); the two creates
scenarios that read them ("A new <kind> is shown exactly once", "A removed <kind> is gone everywhere …") pass
(`@pending:UX-132` until then).
**Fix:** the creates editor shows a thumbnail of each slide in a strip above the slide tabs, drawn as the show's
overview draws one (`SlideView.vue`) from the deck as it is now (`liveDeck`, `frozen.ts`), the slide shown outlined; a
press on one shows that slide. The strip is hidden from screen readers: the tabs are their way to a slide, and a
keyboard's. **Tests:** `web/tests/frozen.test.ts`; the creates rows of "A new <kind> is shown exactly once" and "A
removed <kind> is gone everywhere …", `@pending` no more.

### UX-133 · A space typed after the words of a slide's text box or shape is lost · P2 · size 2 · closed
**Seen** in the creates invariant "I can work in a new <kind> straight away" (text box and shape rows), in Chromium and
in Firefox: a text box with the words "Kale 12", opened again for writing (Tab to it, Enter), End, and " Crop Kilos"
typed key by key, then Enter: the box reads "Kale 12Crop Kilos". The space typed after the last word is not in what is
taken. The slide's words are written in `ParagraphEditor.vue` (a `contenteditable="plaintext-only"` field, read back by
`editedWords`, `lib/edited-words.ts`); where the space goes is not read yet. A person adding words to a box runs them
into the words that were there. A slide tab of computes is written in the same editor.
**Acceptance:** the words typed are taken as typed, spaces included; the creates and computes text box and shape rows
of that scenario pass (`@pending:UX-133` until then).
**Cause:** the test, not the app: it typed a space before the new words only when the box already showed words, and
read them from the box's `.words`, which on a slide is empty while the box is open (its editor is drawn over it); so it
typed "Crop Kilos" without the space, and the box held what was typed. A probe of the keys showed no space was ever
pressed. **Fix:** `Written.contents` reads the words of the open editor; `keyboard_work` types once the editor has the
keyboard, as a person waits for the caret. The text box and shape rows in creates and computes pass, `@pending` no
more.

### UX-136 · A container saved from computes as ods or xlsx is not shown when the file is opened again · P2 · size 2 · fixed
**Seen** in the computes invariant "A <kind> survives saving as <format> and opening that file as a new workbook"
(container rows, 2026-12-06, a server with Latin Modern and without `rsvg-convert`): a container at B5 of "Sheet1" with
"x^2 + 1" drawn, named "Mine", downloaded as ods and as xlsx and opened as a new workbook: the new workbook shows no object
on "Sheet1" and says "1 things it holds are not shown, and stay in the kept file". A picture at the same place comes back
in both formats.
**Read, not confirmed:** a container is written as the picture last drawn from it (D1233, D390), as SVG where the server
has no rasteriser (ods: the SVG itself; xlsx: a blank PNG with the SVG beside it). The reader takes the SVG
(`shown_part`) but drops a picture smaller than `MIN_OBJECT_SIZE` (20 units) or whose size is off its picture's
proportions by more than `ASPECT_TOLERANCE` (1 unit; `held_picture`, `xlsx_pictures.py`, and its ods counterpart); the
drawn container is small (about 30 × 20 px on the screen), so either may drop it. Also: "1 things" is not counted right.
**Acceptance:** the container rows of that scenario pass (`@pending:UX-136` until then): the opened copy shows the
picture once at B5, as it was left, called "Mine".
**Cause:** confirmed: the frame, not the reader. A container drawn again keeps its width and takes the height of its
picture; under the smallest height (20) the height was raised and the width kept, so "x^2 + 1" (31 × 13) stood in a
frame of 23 × 20, out of its picture's proportions, and the file's picture was dropped on reading (`keeps_proportions`).
The same in composes (odt, docx). **Fix:** raised to the smallest height, the frame widens with it
(`RenderDesk.render_into`); "1 things it holds are not shown" says "One thing …" for one. **Tests:**
`test_server_containers.py`; the container rows of "… survives saving …" in computes (ods, xlsx) and composes (odt,
docx), `@pending` no more.

## Reported in Taiga, 2026-12-07

### PROC-89 · main's CI was red for 23 of its last 40 runs: an unused type: ignore, four protocol methods vulture did not know, stale .mo files, a story citing decisions of an unmerged branch, creates-io under its floor, and two e2e tests pressing keys E5.31 moved · P1 · fixed 2026-12-07
#### main's CI was red: six causes, each from a merge · P1 · fixed on qa-round-2026-12
**Measured** at `bc228162` (CI run 47638688697; the last green CI on main was 2026-12-06 03:38): Python (Linux, Windows)
failed mypy (`layout_plans.py:466` unused `type: ignore`), vulture (`_put_picture`, `_name_layout`,
`_update_layout_instead`, `_update_layout_preview` in `layout_methods.py`), both .mo checks (po/de.po merged, .mo not
compiled), `test_every_backlog_story_cites_decisions_that_exist` (E3.15 cites D1960–D1965, whose range was only in
`e3-15-crash-isolation`'s ranges.md) and coverage (claudia-creates-io 94.0 % against its floor of 94). E2E Chromium and
Firefox failed: `test_names.py` still clicked the top bar's History & chat button that 45ecdb2e replaced with the dock's
tab; `test_computes_grid.py` pressed Ctrl+Alt+R, which E5.31 (D2141) moved to Alt+R.

**Fix:** vulture's `ignore_decorators` takes `@*.method` (every protocol method is called by its name on the wire),
which also drops 135 hand-kept whitelist lines; the ignore removed; both .mo recompiled; D1960–D1979 reserved on main as
on its branch; the two e2e steps press what the app has now; pptx print setup gets tests of its edge cases.

**Why it keeps happening:** merges are not gated on CI (PROC-24's recommendation), the .mo files are build output kept
in git, and a moved shortcut is checked only by the 45-minute e2e jobs. See the follow-up issues.

### PERF-28 · A heavy formula's result is thrown away whenever the document's revision moves, not when its inputs change: in a workbook people keep typing in, it never lands · P2 · fixed 2026-12-07
#### Heavy results discarded on any edit · P2 · open (read)
**Read:** `heavy_dispatch.py:132` compares `document.revision`; the module docstring and D37 say a result is discarded
"if the inputs changed". In a shared workbook with steady typing elsewhere, a slow call is sent to the pool again on
every edit and never shows a value.

**Fix:** when submitting, take a fingerprint of the call's input ranges from the per-column value versions
(`model.py:305`) and compare that instead of the revision.

**Acceptance:** a heavy call on A1:A10; another author types into Z1 while it runs: the result lands; typing into A3
instead: it is discarded and sent again.

### PROC-92 · The end-to-end jobs still ran past their limits in two shards each (Chromium 45+ and 31 minutes, Firefox 60+ and 28), and a cancelled job left no word of where the time went · P2 · fixed 2026-12-07
#### PROC-85 · The end-to-end jobs ran past their limits in two shards, and said nothing of where the time went · P2 · size 2 · fixed
**Measured** on CI of `main` and of four branches (2026-12-06, runs 47684405632 to 47695715320): the Chromium specs'
shard 1 was cancelled at 45 minutes while shard 2 took 31; Firefox's shard 1 was cancelled at 60 while shard 2 took 28.
A cancelled job showed nothing per test: pytest wrote only to a log file, uploaded only on `failure()`, which a
cancelled job is not. **Cause:** the shards (PROC-83, PROC-84) dealt files by their number of tests, counted before `-m`
and the Firefox filter took out what the run does not run, and with the skips, which cost nothing (a third of them). The
newest files (the object invariants) take several times longer per test than the rest: from the screenshots of the
Firefox run of 2026-12-06, `test_objects_in_composes.py` alone took 6 minutes there. **Fix:** `tests/e2e/blocks.py`
names eleven blocks of about ten minutes, grouped by risk (high: the object invariants, names, tables; medium: charts,
fonts, print and files, layouts, text tools; low: people, places, consent, the servers), and each runs as its own job in
Chromium and in Firefox (`./run-e2e.sh ... --block NAME`); a test file in no block is refused. Every pytest run of
`./run-e2e.sh` shows a line per test as it ends (time of day, minutes since the start, seconds, outcome), folded per
file on GitHub, the time of every file on the job's summary page, and writes `timings-*.jsonl` as it goes. The test step
stops at 20 minutes, before its job (30), and the logs are uploaded always. `--shard` now counts after the filters.
**Tests:** `tests/test_run_e2e.py` (every file in exactly one block, a block keeps its files and refuses a file in none,
the clock), `tests/test_ci_workflow.py` (both jobs run every block, a stopped job still uploads its logs).
**Acceptance:** every end-to-end job ends within its limit; a job that does not still leaves its log and timings, which
say which test it was in. The block minutes are estimates until the first run's timings replace them.

## Synced from Taiga, 2026-12-07

### PERF-10 · What-if outcomes are recalculated on the event loop · P2 · new, open
**Evidence (measured).** Three inputs with 30 alternatives each and 1,000 formulas reading them: every edit of an input
*or of any of the 1,000 dependent cells* takes 9.0–9.5 s (`outcomes.py`: 27,000 combinations, sampled to 2,000 ×
1,000 cells, `MAX_WORK = 2_000_000`). An edit elsewhere costs 1 ms. The calculation is synchronous inside the command, so
the server answers nobody for those seconds.
**Fix.** Apply the edit and answer at once with the first alternatives' values; compute the summaries in the worker
pool (CODE-13) and send them as their own event (`outcomes` with the revision they belong to; a newer revision cancels an
older run). Then lower `MAX_WORK` for the synchronous path to what fits in ~50 ms, or drop it. **Test:** a server test
with the model above that an edit is answered in < 200 ms and the outcomes event follows.

### UX-93 · The font banner cannot be read · P2 · size 2 · open
**Re-checked** (triage of 2026-11-25, computed from the CSS): 1.13:1. The same slip elsewhere: `--ink-soft` is used
without a fallback and defined nowhere (`NumberingDialog.vue`, `ContentsDialog.vue`), and `--panel` and `--border` are
not defined either. The fix should come with a guard: every `var(--x)` the web uses is defined in the tokens or set at
run time.
**Measured** in Chromium (batch 4, opening a pptx in creates): `[data-testid=font-banner]` has the background
`rgb(42, 35, 66)` (the fallback of `--panel-2`, which is not defined) and the text `rgb(31, 26, 51)` (`--ink`): a
contrast of about 1.1:1. BITV 1.4.3 asks 4.5:1, so this is a divergence from the standard. `FontReportBanner.vue` was
not changed by batch 4 (its wrapper for UX-90 has no style). **Acceptance:** the banner's text and its links and
buttons reach 4.5:1 in light and dark mode, checked by a test of the computed colours.

### CODE-134 · A pptx patch rewrites the look of words the person did not restyle · P2 · size 2 · open
**Measured** 2026-11-30 by workstream B (pictures of its "use it before delivery"): when the words of an object of a
kept pptx change, `_patch_shape` (`claudia_creates_io/pptx.py`) writes the words' look anew, so the file's font size
changes though the person only typed. Older than the rotation work. **Acceptance:** new words in a kept pptx keep the
look the file gave the words around them, unless the person changed it.

### CODE-138 · docx: importing drops the file's own paragraph styles, and their fonts never reach Fonts… · P2 · size 2 · open
**Read** 2026-11-30 on `fonts-in-document` at `da3c360` (found while building E3.13 slice i: the E2E world had to add the
Footer style through the document's connection). `docx_to_text` (`claudia_composes_io/docx.py`) maps a paragraph's
Word style through `_CLAUDIA_STYLE`, which knows only Word's names of claudia's built-in styles (`WORD_NAMES`,
`_docx_styles.py`: Normal, Title, Heading 1–6, Quote, TOC Heading, toc 1–9); every other style, a custom one or a Word
built-in like "Footer", becomes `DEFAULT_STYLE` (Body text), and `docx_import_losses` only counts it as a `style` loss.
The fonts of the file's styles are read for the built-in styles only (`take_fonts(model, style_fonts(document,
WORD_NAMES))`), so a font set by such a style (Footer in Segoe UI) is in no style of the document and Fonts… never lists
it. The file keeps the style (a patched export writes it back). **Acceptance:** a generated .docx with a paragraph style
"Footer" based on "Normal" in Segoe UI, and a paragraph in it, imports with a paragraph style named "Footer", based on
Body text, with the font Segoe UI, the paragraph in that style and no `style` loss for it; `fonts_in_document` lists
Segoe UI used by Footer.

### CODE-145 · docx: editing a paragraph of a kept file drops its language and no-check marks · P2 · size 2 · open
**Read:** when a kept docx is patched (D217, D456), an edited paragraph goes through `_clear_runs`
(`claudia_composes_io/docx.py:311, 332`), which removes every text run with its `w:rPr`; the words are written back
without them. A run's `w:lang` (an English quotation in a German text) and `w:noProof` (names, code or citations the
author silenced) are lost, and the export's report of losses does not say so. The odt path changes only the characters
that differ and keeps its spans. **Acceptance:** a kept docx whose paragraph has an English run and a `w:noProof` run,
one other word of it edited and the file exported, still has both runs' `w:lang` and `w:noProof`; or, where a run
cannot be kept, the report of losses names it.

### PROC-80 · Most @core scenarios never ran in Firefox · P2 · size 2 · in progress
**Measured:** the Firefox job takes the scenarios tagged `@firefox` only: 187 of 430 `@core` ones (and 46 `@extended`).
Whole files never ran there: document-file, server, objects/names, objects/the-same-in-all-three-apps,
desktop/shared-place. The specs README asks for every `@core` scenario in Firefox; `notes/e2e-rework-plan.md` (O6) had
put them in a nightly run that was never built. **Escaped:** spec gap: nothing checked the README's rule.
**Fix** on `proc-79-80-e2e-reporting` (D2020, the owner's choice of 2026-12-04): in Firefox every `@core` scenario runs,
and `@firefox` adds an `@extended` one; the Firefox job gets poppler and 60 minutes. **Test:**
`tests/test_specs_in_firefox.py`. Which `@core` scenarios fail in Firefox is shown by the branch's CI (Firefox cannot be
downloaded in this workspace).

### SEC-40 · With the list of documents switched off, someone who may not make documents can find out whether a name is taken: a hello with an upload says "is here already" before credentials · P3 · new, open
#### Document existence leaks with listing off · P3 · open (read)
**Read:** `app.py:534` `_hello` calls `_read_upload` before `_admit` (:539); `_read_upload` (:447) raises `bad_request`
"<id> is here already" for an existing id. That refusal is a `HubError`, so `login_throttle.failed` is not called, and
`uploads.peek` does not spend the token: one small upload allows unthrottled guessing. `POST /api/uploads` (:1011–1014)
returns `exists` and `same_document` for a `.claudia` file whatever `list_documents` says, while `/api/docs/lookup` is
gated on it. This undoes SEC-04's intent for a server that switches listing off.

**Scope:** whoever may make documents can always tell a taken name from a free one (a free name becomes their
document), with or without a file, and `POST /api/uploads` needs that right too, so its `exists` and `same_document`
tell them nothing new. The leak is only for someone who may not make documents (no access secret) on a server that
does not list its documents.

**Fix:** where the documents are not listed (`Hello.names_hidden`), a hello with a file for a taken name verifies the
credentials first: a person of that document is told the name is taken, anyone else is refused as a wrong password is
and counted. A server that lists its documents answers "is here already" as before. `test_server_existence_hidden.py`.

**Acceptance:** with `list_documents=False`, a stranger's hello with an upload for an existing name gets the refusal of a
wrong password and counts against the throttle.

### PERF-27 · The server still does file work on its event loop: an upload is probed (a .claudia file unpacked to disk, other zips opened three times), a template is exported, and an export's base64 and JSON are made twice · P2 · new, open
#### File work on the event loop · P2 · open (read)
**Read:**
- `app.py:1005` calls `UploadDesk.put` synchronously; for a `.claudia` file `_claudia_manifest` (`uploads.py:208-212`)
  writes up to 64 MB to a temporary folder; other formats open the zip three times (`formats.py:72/116/188`).
  `template_routes.py:62-68` builds, serialises and exports a deck on the loop.
- `office_export.py:96-109` (`answer_of`) makes the base64 of a file of up to ~50 MB on the loop; `hub.py:513`
  `_finish_late` runs `json.dumps` on the frame only to see that it can be sent, then `deliver` (`hub.py:331`) encodes
  it again.
- While any of this runs, every document on the server waits.

**Fix:** `await asyncio.to_thread(desk.put, …)` (with `_held` changed back on the loop); open the zip once and pass the
`ZipFile` to the probes; base64 inside `export_file`'s worker; let `deliver` take text already encoded.

**Acceptance:** like `test_server_export_offload.py`: another document is answered within 50 ms while a 50 MB upload is
probed and while a large export is answered.

### PERF-29 · Every scrapbook action reads and decrypts the whole document file three times and rewrites it once, fonts and kept originals included · P2 · new, open
#### Scrapbook I/O reads the whole file · P2 · open (read)
**Read:** `sealed.py:337-351` and `claudia-document-file/.../file.py:878-901`: `read_private` calls
`_read_entries(path)` without `wanted`, so every entry is unpacked and decrypted (fonts, the kept original, other
people's notes); `scrapbook_image` does all of it to return one picture. One change costs three full reads and one full
rewrite under the global `_WRITE_LOCK`, each in the default thread pool with no bound, so memory spikes when several
windows act at once. PERF-17 fixed the same pattern for kept originals. Also `_scrapbook_locks` (`sealed.py:274`) is
never pruned.

**Fix:** `wanted=` with the `private/<id>/` prefix; open the zip once in `write_private`; cache the decrypted
`Scrapbook` per `(doc_id, private.id)`, dropped on write; a semaphore as `prepare` has; a `WeakValueDictionary` for the
locks.

**Acceptance:** a test that counts entries read: showing one scrapbook picture of a document with a 10 MB kept original
reads only that person's entries.

### CODE-177 · Deleting a document a colleague has open only sends an event: the server keeps the colleague connected, and a commit already on its way can write the deleted document back to disk · P2 · new, open
#### Delete while a colleague has it open · P2 · open (read)
**Read:** `protocol.py:1331-1344` publishes `document_deleted`; only the web client closes itself on it
(`web/app/lib/base-session.ts:751`). The hub does not drop the other connections or the live document.
`sealed.py:589-599` releases the document, then deletes the journal and the file; a commit in flight, or from a client
that ignores the event, can reopen the journal and write it back (same shape as CODE-140).
`test_server_membership.py:238` covers one person only.

**Fix:** the hub closes the document and its connections first (close code with a reason), then the files go; commits
for a closed document are refused.

**Acceptance:** Ann deletes, Ben commits right after: Ben gets a refusal, and nothing of the document is on disk.

### SEC-42 · A sealed document's rendered containers lie unencrypted in the server's render cache · P2 · new, open
**Read** (2026-12-06, while preparing the S6 questions of #857): `RenderService.render`
(`packages/claudia-render/src/claudia_render/service.py`) keeps every rendered picture as
`<state>/render/results/<sha256>.svg`, plain SVG, whatever the document. The key covers the container's source, so equal
sources share one file. The SVG of a LaTeX formula, a Mermaid diagram or a Typst picture shows the document's content.
For a sealed document that content is thus readable on disk without its key, although everything else of it is encrypted
(D1881: the key never leaves its document process).

**Proposed:** a sealed document caches no rendered result on disk, or caches it inside its own sealed file. A plain
document may keep the shared cache.

**Acceptance (the test first):** a sealed document with a LaTeX container leaves no file under `<state>/render/results/`
that contains its source or its picture, and it still renders.

Proposed priority P2: before the first release. The owner agreed on #857 (Q8) that it is recorded and fixed apart from
S6.

### UX-69 · A viewer is not told that she can only look · P2 · size 2 · open
**Measured** with the new step code of `specs/objects/the-same-in-all-three-apps.feature` (all three apps, a server
of all apps, Chromium): for a viewer, Edit ▸ Image… and Insert ▸ Container ▸ … are greyed, the Rename links of
Format ▸ All Styles… are not shown, the controls of Format ▸ Colours… are off, and dragging, scaling, turning or deleting
an object does nothing; in none of these is she told "You can only look at this document." Only Delete on an object
of a sheet says it. What D1432 promises (nothing is sent, the document and the colleague's page stay as they were)
holds everywhere. **Fix.** Tell her once when she tries: a greyed entry, a gesture on an object, the dialogs.
**Test:** the viewer scenario of that file, `@pending:UX-69` (strict: the day it passes, the tag has to go).

### UX-101 · While I edit a text box, its words are drawn smaller and paler · P2 · size 2 · open
**Measured** 2026-11-30 on `main` at `b49fe65` (rotation survey, Chromium): a text box shows "Turned text box words"
in its paragraph style (12 pt in composes, the slide's scaled size in creates); a double press opens the editor in
place, and the same words are drawn at about half the size in creates and smaller in composes, in a grey; Enter
shows them at their size again. The same upright and turned, so not about turning. **Read:** the editor is
`ParagraphEditor.vue`, used by `SlideCanvas.vue` and `TextObjectLayer.vue` (D1232); whether it takes the box's
paragraph style and the slide's scale was not traced. **Acceptance:** in creates and composes, the words of a text box
and of a shape have the same size, face and colour while they are edited as when they are shown.

### CODE-166 · pptx: an object added to or removed from an imported pptx makes the export write the file anew instead of patching the kept file, so whatever claudia does not show is lost (the odp patch adds them) · P2 · new, open
#### CODE-161 · pptx: adding or removing an object writes the kept file anew · P2 · size 2 · open
**Read**, not reproduced in a browser: `_check_added_and_removed` (`claudia_creates_io/pptx.py`) raises
`UnsupportedEdit` ("adding or removing an object cannot be patched onto the original file yet") for any object but a
group, and the export falls back to a fresh file (`not-patched`, D1821). D460 names it as not done ("A picture added or
removed in a kept pptx still makes the server write a new file"), but it was never logged. The odp patch adds and
removes objects. A slide added, removed or reordered in a kept pptx is refused the same way (`pptx.py`, the check before
it). The owner asks that an imported file is kept and used again on export in every app, so that fewer things are lost.
**Acceptance:** a text box, a shape, a picture and a container added to an imported pptx are in the exported file once
each, and what the file had beyond claudia's model (a custom XML part, the layouts and masters) is still there; the
export reports no `not-patched`. The invariant "A <kind> added to an opened <format> file is in that file when it is
saved again" (`specs/invariants/objects-in-creates.feature`, PowerPoint rows) is that test.

### UX-138 · Context menus and the menus of the scrapbook, search, open dialog and fonts page say role="menu" but take no arrow keys, and focus falls to the page when they or a popover close · P2 · new, open
#### Menus that are not the menu bar are not menus for the keyboard · P2 · open (read)
**Read:** `ContextMenu.vue:33-60` is `role="menu"` with no key handling (no Up/Down/Home/End) and does not take focus
itself; callers do it by hand (`SheetGrid.vue:676`, `SlideCanvas.vue:985`). The same in `ScrapbookPanel.vue:411-423`,
`SearchPanel.vue:492`, `OpenDialog.vue:1031/1095`, `AdminFonts.vue`. `Popover.vue:43-57` never returns focus to its
opener. A screen reader announces a menu whose arrows do nothing; after Esc, Tab starts from the top of the page (WCAG
2.1.1, 2.4.3).

**Fix:** one `MenuList` component: roving tabindex, arrows, Home/End, first item focused on open, focus back to the
opener on close; use it in all of the above and drop the `querySelector('[role=menu] button')` calls. `Popover`
remembers `document.activeElement` on open and restores it.

**Acceptance:** a vitest of `MenuList` (arrows, Home/End, Esc returns focus) and a web e2e step: open a context menu on
the grid with Shift+F10, ArrowDown twice, Enter runs the third item; Esc returns focus to the cell.

### UX-139 · Letting go of Alt after turning an object with Alt held (no snapping) moves the focus to the menu bar: the next arrow key walks the menus instead of nudging the object · P2 · new, open
#### Alt after an Alt-drag opens the menu bar · P2 · open (read)
**Read:** `MenuBar.vue:262-266` takes a lone Alt press and release as "go to the menu bar"; pointer events between Alt
down and Alt up do not cancel it. Turning or moving with Alt held is how snapping is switched off (`lib/turning.ts:79`,
`lib/object-interaction.ts:47`), so every such drag ends in the menu bar.

**Fix:** set `altAlone = false` on window `pointerdown`, on `pointermove` with a button held, and on `wheel`.

**Acceptance:** a vitest of the menu bar's key handling: Alt down, pointerdown, Alt up leaves the focus where it was;
Alt down, Alt up still goes to the menu bar.

### UX-140 · The running presentation says aria-modal but does not hold the focus: Tab leaves the show for controls nobody can see · P2 · new, open
#### Presentation: no focus trap · P2 · open (read)
**Read:** `PresentShow.vue:135` sets `aria-modal`, but the page behind is not `inert` and Tab is not wrapped. A keyboard
or screen-reader user presenting tabs into the hidden editor (WCAG 2.4.3, 2.4.7).

**Fix:** render the show as a `<dialog>` opened with `showModal()` (as `Modal.vue` does), or make the app root `inert`
while presenting.

**Acceptance:** a web e2e step: start the show, press Tab ten times: the focus stays inside the show.

### UX-141 · Server settings: Typesetting, Security and AI stay blank when loading fails and show nothing while loading; an administrator is removed with one unlabelled click, and Access uses the browser's confirm() · P2 · new, open
#### Server settings pages: blank on error, removal without asking · P2 · open (read)
**Read:**
- `AdminTypesetting.vue:57`, `AdminSecurity.vue:88`, `AdminAi.vue:129` wrap everything in `v-if="!loading && settings"`;
  the error lives in `AdminPageFooter` inside that block, so a failed load shows an empty page. `AdminFonts.vue:286` and
  `AdminTemplates.vue:167` do it right (`v-else-if="error"`).
- `AdminAccessDocuments.vue:107, 267`: "Remove" takes an administrator away at once, and every button says only
  "Remove". `:190` uses `window.confirm()`, unlike the rest of the app. Errors at `:263, 270, 279, 300` have no
  `role="alert"`.
- `AdminTypesetting.vue:63`: found / not found is a coloured dot only (1.4.1).

**Fix:** one pattern for every admin page: busy line while loading, `<p v-else-if="error" role="alert">`; a confirming
`Modal` (as `AdminTemplates.vue:159`) with `aria-label="Remove {name}"`; hidden text for the dot.

**Acceptance:** vitest per page with a failing fetch: the error text is shown with `role=alert`; removing an
administrator asks first and names them.

### UX-142 · Errors the user should hear about are dropped: Edit ▸ Paste does nothing when the browser will not read the clipboard (plain HTTP on a LAN), "Copied" shows when copying failed, cells stay empty when the grid's fetches fail, the print preview shows a raw English exception · P2 · new, open
#### Silent failures in the web app · P2 · open (read)
**Read:**
- `TextWorkspace.vue:220-231` and `Workspace.vue:546-555` each copy `lib/clipboard.ts:67` and return silently when
  `navigator.clipboard.readText` is missing or refused (every plain-HTTP server on a LAN).
- `OutcomePopover.vue:73-75` shows "Copied" without awaiting or catching the write.
- `SheetGrid.vue:763-765`: `ensure`, `ensureSizes`, `ensureCellStyles` end in `.catch(() => undefined)`.
- `PrintPreview.vue:78` shows `(e as Error).message`.

**Fix:** one `readClipboardText()` in `lib/clipboard.ts` returning a reason, and a notice "Your browser lets only Ctrl+V
paste here."; "Copied" only after the write resolves; the grid sends its fetch errors to `session.notice` once per
sheet; the preview shows a translated sentence and logs the detail.

**Acceptance:** vitests for `readClipboardText` (missing API, refusal) and for the notice; a grid test with a failing
`ensure` shows one notice.

### CODE-175 · A Word file's paragraph formatting of its own (centred, indented, spacing, right to left) is dropped on import without a loss being reported · P2 · new, open
#### docx: paragraph properties lost silently · P2 · open (read)
**Read:** `claudia-composes-io/src/claudia_composes_io/docx.py:637-684` counts only run-level `w:rPr` as formatting. A
paragraph's own `w:jc`, `w:ind`, `w:spacing` and `w:bidi` are dropped and no loss is said. odt automatic paragraph
styles likely behave the same (not checked).

**Fix:** count `w:pPr` children other than `pStyle`, `numPr` and `rPr` as a loss ("paragraph formatting"), and the same
for odt; or, better where the model has a place, carry alignment and indent over.

**Acceptance:** a `test_docx_losses.py` case with one centred, one indented paragraph: a loss is reported (or they come
back centred and indented).

### CODE-176 · A sheet's print setup (orientation, scale, repeated rows, gridlines) is never written to xlsx or ods, and the export does not say so · P2 · new, open
#### computes: print setup not exported, not reported · P2 · open (read)
**Read:** `SheetPrintSetup` (D1004) has no reader or writer in claudia-computes-io, and `_unwritten.py:25` has no
`sheet_print` facet, so an export says nothing about it. creates does report its print setup
(`claudia-creates-io/.../_unwritten.py:45`).

**Fix:** write xlsx `pageSetup`/`printOptions`/print titles and ods page layout; until then, a `sheet_print` facet that
reports the loss.

**Acceptance:** an export round trip in which a landscape, 80 %, row-1-repeated setup comes back (or is reported).

## Reported in Taiga, 2026-12-07

### UX-145 · The send button of the chat does nothing on a click: only Enter sends · P2 · fixed 2026-12-07
**Reported** by the owner, 2026-12-07: in the History & Chat panel, the message box sends on Enter, but a click on the
send button next to it does nothing.

**Measured** in Chromium on `main` (composes, a server on localhost): while the chat box has the caret, the hint "Click
something in the document to write a reference to it." is shown below the form. Pressing the mouse on the send button
takes the caret out of the box, the hint goes (`v-if="chatFocused"` in `SidePanel.vue`), and the form moves down by 39
px, more than the button's 34 px. The button comes up somewhere else than it went down, so there is no click, and the
message stays in the box.

**Fix:** the send button keeps the caret in the box on `mousedown` (as the reference list's options do), so nothing
moves; the next message can be written at once.

**Acceptance:** a click on send sends the message and empties the box (seen in Chromium);
`web/tests/chat-send-button.test.ts`.

## Synced from Taiga, 2026-12-11

### CODE-19 · Debugging code left in the journal · P3 · new, open
`claudia_container/journal.py` keeps `_open_in_this_process` (scans every object of the garbage collector) from the
Windows CI hunt, and `_replace` sleeps up to ~10 s on Windows on the event loop (with PERF-02). The CI cause was
Controlled Folder Access. **Fix:** drop the diagnostic; move the retry off the loop with PERF-02.

**Re-checked 2026-11-24 (bug eater triage):** the scan and the retry now live in `claudia_file_writer/atomic.py` (lines 56–95), not in `journal.py`; part of the execution-model work (A1 in `notes/bug-eater-queue.md`).

### CODE-139 · Add to server… reloads the whole font catalogue on the request path · P3 · size 3 · open
**Read** 2026-11-30 on `fonts-in-document` at `da3c360` (technical debt of E3.13 slice k). `add_font_to_server`
(`document_fonts/methods.py`) calls `ServerFonts.add` (`admin_fonts.py`), whose `_change` writes the collection and
then runs `FontService.reload`, which reads every collection of the server again, inside the document's request on the
server's event loop (Server settings ▸ Fonts does the same change in a thread). With the shipped fonts that is about
50 ms during which no open document's request is answered; with hundreds of fonts it is longer. The worker pool is
where such work goes (D134: the worker pool in core; D436: heavy jobs are offloaded to the pool first). **Acceptance:**
the add and the reload run off the request path (in the pool, or at least off the event loop), and the new catalogue is
swapped in whole when it is read, so that a request of another document is answered while a font is being added (a
test holds the reload and shows another document's request answered meanwhile); the step that pins the server's files
is applied only after the swap.

### CODE-159 · An lxml reader error comes back from the pool as a `TypeError` · P3 · size 3 · open
**Measured** (2026-12-04, while fixing SEC-19): a reader that raises lxml's `XMLSyntaxError` in a worker cannot send it
back, because its `error_log` (`lxml.etree._ListErrorLog`) cannot be pickled; the pool raises
`TypeError: cannot pickle 'lxml.etree._ListErrorLog' object` instead. The person reads "… cannot be read" either way;
the log names the wrong error. **Acceptance (first test):** a docx with broken XML imported through the pool logs the
reader's error (its type and message), and the person reads that the file cannot be read.
