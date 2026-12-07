# Claudia — bug tracker: open items

The tracker is two files: this one, the *Open* table and the sections of the open items, and `bugtracker-fixed.md`,
the *Fixed* table and the record of every round (the owner split them on 2026-11-25; until then both were
`bugtracker.md`). When an item is fixed, its row and its section move to `bugtracker-fixed.md`, under the round that
fixed it. Stories are in `Projects/claudia-office/_tasks/` (E-numbers), decisions in `decision-log/` (D-numbers).

## How to add a bug

Tell the QA role in chat: *title, what you saw, where*. It is entered in this file with the next ID (the highest number
of its category in both files, and on every branch, plus one), a category, a proposed priority and a status. Every fix
follows `CONTRIBUTING.md` rule 1: **the bug first gets a test that fails for the right reason.** Where an item says
"Acceptance", that is the test to write first.

Priorities: **P1** before the product is shown outside the team or runs on any machine other than a trusted laptop.
**P2** before the first release, or before the story it belongs to is called done. **P3** backlog.

Status: `open` · `needs decision` · `in progress` · `fixed` · `wontfix`.
Dates: a new row gets its **Opened** date; a row that is fixed moves from *Open* to *Fixed* and gets its **Fixed**
date (the day the fix reached `main`, or the branch it is on, said in the status).
Evidence labels: **measured** (run against the real code), **read** (from reading code, not run), **documented** (a
statement in the docs or on the website).

## Index

The index is the status of record; a section below keeps the status of the round it was written in unless it says it was
re-checked. **Opened** and **Fixed** are filled from 2026-11-20 on: for older items only where the status already gave
the date.

### Open (138)

By priority (P1, P2, P3, then items that wait for a decision without one), then by ID.

| ID | Pri | Category | Title | Status | Opened | Fixed |
|---|---|---|---|---|---|---|
| SEC-28 | P2 | Security / desktop clients | On Windows anyone can make everyone's apps list her own server as "Shared on this computer" (the service file in `%ProgramData%` is writable by every account) | **new, open** (read) | 2026-11-25 |  |
| PERF-10 | P2 | Performance | What-if outcomes are recalculated on the event loop: 9 s per edit in a 1,000-cell model | **fixed** 2026-12-06 on `main` (E3.15 S6, D1967: the outcomes are computed in the document's worker, an edit is answered in 15–65 ms); accepted by the owner 2026-12-07 |  | 2026-12-06 |
| UX-22 | P2 | UX | The history speaks three dialects: one per app | **new, open** |  |  |
| UX-42 | P2 | UX / all | A document cannot be renamed: its name is sealed into the file, which the uid was meant to avoid | **decided, open** (D536, E5.21) |  |  |
| UX-68 | P2 | UX / computes | A sheet or a chart tab (after E6.31: a slide) cannot be deleted: nothing in the menus or the tab strip reaches `RemoveSheet` or `remove_chart` | **new, open** (read; size 2) | 2026-11-22 |  |
| UX-69 | P2 | UX / all apps | A viewer is not told she can only look: greyed entries, hidden controls and object gestures are silent (only Delete on a sheet's object says so) | open (scenario `@pending:UX-69`) | 2026-11-22 |  |
| UX-71 | P2 | UX / computes | Text on a workbook's slide is drawn in the workbook's Body text (13 px), tiny on a 1600-unit slide | **needs decision** (measured; size 2) | 2026-11-22 |  |
| UX-93 | P2 | UX / a11y | The font banner ("This document uses fonts this server does not have …") is dark text on a dark ground, about 1.1:1 (BITV 1.4.3 asks 4.5:1) | **fixed** 2026-12-07 on `bug-eater-round-two` (the banner became FontNotice in E3.13; its words now use `--text`: 8.1:1 in the dark scheme, 13.7:1 in the light; `web/tests/tokens.test.ts`); accepted by the owner 2026-12-07 | 2026-11-25 | 2026-12-07 |
| CODE-31 | P2 | Code / i18n | The history speaks English to everybody: command labels and summaries are not translated | **new, open** |  |  |
| CODE-111 | P2 | Code / i18n | The native menus of the Windows and macOS clients are always in English: the generated listing has the English labels and nothing translates them | **new, open** (read) | 2026-11-26 |  |
| PROC-15 | P2 | Process | The tracker and the backlog lag the code: fixed items still "open", 64 stories at a placeholder 50 % | partly fixed 2026-11-25 (batch 1: the index guard); the backlog's placeholder 50 % stays open |  |  |
| PROC-30 | P2 | Process / desktop clients | The Neutralino (Windows, macOS) tests and the GTK client were not run for `object-interaction`: the generated menus were rebuilt and the manifest unit tests pass, nothing more | **new, open** |  |  |
| UX-64 | P2 | UX / all apps | Dark mode: a part of the sidebar (History & Chat / Help) is not readable or has too little contrast; the exact symptom was not written down when it was seen (see entry) | **needs decision** (symptom to be re-stated; size 2) | 2026-11-22 |  |
| UX-101 | P2 | UX / creates, composes | While I edit the words of a text box, they are drawn smaller and paler than the box shows them | **new, open** (measured) | 2026-11-30 |  |
| CODE-134 | P2 | creates I/O | pptx: when an object's words change, the patch of the kept file also rewrites the words' look (font size), though the person did not change it | **fixed** 2026-12-04 on `main` (D2023); accepted by the owner 2026-12-07 | 2026-11-30 | 2026-12-04 |
| PROC-75 | P2 | Process / tests | The E2E script `e2e-styling` fails under load: the second paragraph reads `heading-2` where `body` is expected | **new, open** (measured) | 2026-11-30 |  |
| CODE-138 | P2 | composes I/O | docx: importing drops the file's own paragraph styles (e.g. "Footer" in Segoe UI): their paragraphs become Body text and their fonts never reach Fonts… | **fixed** 2026-12-04 on `main` (D2024); accepted by the owner 2026-12-07 | 2026-11-30 | 2026-12-04 |
| CODE-145 | P2 | composes I/O | docx: editing one word of a paragraph in a kept file rewrites all its runs and drops their language (`w:lang`) and "don't check" (`w:noProof`) marks without reporting a loss; the odt path keeps them | **fixed** 2026-12-04 on `main` (D2023); accepted by the owner 2026-12-07 | 2026-12-01 | 2026-12-04 |
| CODE-152 | P2 | fonts | The Liberation fonts are not in the shipped list of font sources, though D1807 and Server settings ▸ Fonts name them | **new, open** (read; size 2) | 2026-12-03 |  |
| PROC-80 | P2 | Process / CI | 243 of 430 `@core` scenarios never ran in Firefox, though the specs README says every `@core` one should: only the scenarios tagged `@firefox` were taken | **fixed** 2026-12-04 on `main` (`proc-79-80-e2e-reporting`, D2020: every `@core` scenario runs in Firefox); accepted by the owner 2026-12-07 | 2026-12-04 | 2026-12-04 |
| PROC-81 | P2 | Process / tests | `test_server_memory_cap.py`: a worker capped at 64 MiB died (`BrokenProcessPool`) instead of raising `TooMuchMemory` in one of two full server runs on a 2-core machine; alone it passes | **new, open** (seen once; size 2; flaky) | 2026-12-04 |  |
| CODE-166 | P2 | Code / creates i / o | pptx: an object added to or removed from an imported pptx makes the export write the file anew instead of patching the kept file, so whatever claudia does not show is lost (the odp patch adds them) | new, open | 2026-12-04 |  |
| PROC-90 | P2 | Process / ci / tests | The gate's browser step was skipped on every machine: spylls installs a package named "tests" into site-packages, which hid tests/e2e | in progress (ready for test) | 2026-12-06 |  |
| CODE-173 | P2 | Code / collaboration / composes / computes / creates | Undoing an inserted table, an added slide or an added sheet took a colleague's work with it (E1.4: an undo never destroys a colleague's work) | in progress (ready for test) | 2026-12-06 |  |
| SEC-40 | P2 | Security / privacy / security / server | Anyone can find out whether a document of a given name exists, even with the list of documents switched off: hello with an upload says "is here already" before credentials, and POST /api/uploads answers exists and same_document | new, open | 2026-12-06 |  |
| PERF-27 | P2 | Performance / performance / server | The server still does file work on its event loop: an upload is probed (a .claudia file unpacked to disk, other zips opened three times), a template is exported, and an export's base64 and JSON are made twice | new, open | 2026-12-06 |  |
| PERF-29 | P2 | Performance / performance / server | Every scrapbook action reads and decrypts the whole document file three times and rewrites it once, fonts and kept originals included | new, open | 2026-12-06 |  |
| UX-138 | P2 | UX / a11y / all apps / bitv / keyboard | Context menus and the menus of the scrapbook, search, open dialog and fonts page say role="menu" but take no arrow keys, and focus falls to the page when they or a popover close | new, open | 2026-12-06 |  |
| UX-139 | P2 | UX / all apps / keyboard / objects | Letting go of Alt after turning an object with Alt held (no snapping) moves the focus to the menu bar: the next arrow key walks the menus instead of nudging the object | new, open | 2026-12-06 |  |
| UX-140 | P2 | UX / a11y / bitv / creates | The running presentation says aria-modal but does not hold the focus: Tab leaves the show for controls nobody can see | new, open | 2026-12-06 |  |
| UX-141 | P2 | UX / a11y / admin | Server settings: Typesetting, Security and AI stay blank when loading fails and show nothing while loading; an administrator is removed with one unlabelled click, and Access uses the browser's confirm() | new, open | 2026-12-06 |  |
| UX-142 | P2 | UX / all apps | Errors the user should hear about are dropped: Edit ▸ Paste does nothing when the browser will not read the clipboard (plain HTTP on a LAN), "Copied" shows when copying failed, cells stay empty when the grid's fetches fail, the print preview shows a raw English exception | new, open | 2026-12-06 |  |
| CODE-175 | P2 | Code / composes i / import | A Word file's paragraph formatting of its own (centred, indented, spacing, right to left) is dropped on import without a loss being reported | new, open | 2026-12-06 |  |
| UX-144 | P2 | UX / computes / computes i / import | Rows past 10,000 and columns past ZZ of an imported workbook are calculated but can never be seen, reached or edited, and nobody is told | new, open | 2026-12-06 |  |
| CODE-176 | P2 | Code / computes i / export / print | A sheet's print setup (orientation, scale, repeated rows, gridlines) is never written to xlsx or ods, and the export does not say so | new, open | 2026-12-06 |  |
| CODE-177 | P2 | Code / collaboration / server | Deleting a document a colleague has open only sends an event: the server keeps the colleague connected, and a commit already on its way can write the deleted document back to disk | new, open | 2026-12-06 |  |
| PROC-91 | P2 | Process / composes / creates / e2e / tests | 279 bound browser scenarios are "not automated yet": composes 92 of 159 (tables 87 of 112, E9.32 is done), creates 50 of 159 (templates 21 of 27), the AI specs ~60; E9.30 Cross-Reference has no browser test at all | new, open | 2026-12-06 |  |
| SEC-42 | P2 | Security / containers / security | A sealed document's rendered containers lie unencrypted in the server's render cache | new, open | 2026-12-06 |  |
| SEC-09 | P3 | Security | User names can be confusable (homoglyphs) | open (unverified) |  |  |
| SEC-16 | P3 | Security | The LaTeX program setting accepts any executable on the server | partly fixed 2026-11-25 (batch 1, D2002): showing the accepted program's answer on the settings page stays open |  |  |
| PERF-06 | P3 | Performance | Threshold packing blocks the event loop (rewriting the whole zip is accepted up to ~50 MB, D1269) | verified open; narrowed 2026-11-22: the rewrite itself is accepted (D1269) |  |  |
| PERF-07 | P3 | Performance | Structure edits recalculate the whole workbook (~12 s at 100k formulas) | verified open |  |  |
| PERF-08 | P3 | Performance | The first chart downloads all of Plotly (4.6 MB) for a bar chart | **new, open** |  |  |
| UX-08 | P3 | UX | Open and Create sit side by side; a typo cannot be told from a wrong password | open |  |  |
| UX-23 | P3 | UX | Panel layout and undo placement differ between the three apps | partly fixed 2026-11-12 (the suggestion list is gone from above the tabs) |  |  |
| UX-34 | P3 | UX / AI | In computes and creates the AI refuses every change by default (suggest is the default, proposals do not exist) | deferred (owner, 2026-11-13: the AI is not fully built yet) |  |  |
| UX-43 | P3 | UX / creates | A text box whose words become a container is two undo steps and loses its name (a tag to it breaks) | **new, open** |  |  |
| UX-45 | P3 | UX / composes | Resizing an object from its top or left handle is two history entries, not one (`resize_object` takes no offset in a text) | **new, open** |  |  |
| UX-46 | P3 | UX / computes, composes | Edit ▸ Select Next Object (D1063, D1222) is not built: computes reaches an object only by Ctrl+Alt+PageDown/PageUp, which has no menu entry | **new, open** |  |  |
| UX-47 | P3 | UX / computes, composes | Delete on a selected object or table works, but has no menu entry and no key in the key table in composes and computes (the hint "Del" is typed into the context menu) | **new, open** |  |  |
| UX-48 | P3 | UX / all | The object clipboard (D1229) copies pictures only: no box or shape, and nothing from another program can be pasted as a picture | **new, open** |  |  |
| UX-49 | P3 | UX / composes | A table has no width handle: its width is set only in Table options… (D1224 says it can be scaled in width) | **new, open** |  |  |
| UX-50 | P3 | UX / composes | Composes tables have no row and column headers, so *Height / width…* and *Insert / delete ▸* on a header (workbook rows 18, 19) cannot be offered | **new, open** |  |  |
| UX-52 | P3 | UX / computes | A dropped object snaps to the nearest cell border on release, so its free position is lost (D1230, by design) | **needs decision** |  |  |
| UX-53 | P3 | UX / computes | An object keeps its pixel size when rows or columns are inserted or resized, so it no longer covers the cells it covered (E6.17, D1230) | **new, open** |  |  |
| UX-60 | P3 | UX / composes | Dragging an object to another paragraph is "Moved an object" in the history; the mock names the object and the paragraph | **new, open** (divergence from the mock of D1352; size 3) | 2026-11-20 |  |
| UX-65 | P3 | UX / composes | Search & replace panel, find-only state: the results list overflows its container and the "text" badge of a result is clipped at the panel edge | **new, open** (`web/app/components/SearchPanel.vue`; **measured** in the running app; size 3) | 2026-11-22 |  |
| CODE-03 | P3 | Code | README is out of date | open (not re-checked) |  |  |
| CODE-04 | P3 | Code | Untyped functions escape the type check | verified open |  |  |
| CODE-06 | P3 | Code | `--max-connections` is per document, not per server | open |  |  |
| CODE-19 | P3 | Code | A debugging scan of the garbage collector and a 10 s sleep loop left in the journal | **new, open** |  |  |
| CODE-21 | P3 | Code | `claudia_server/computes.py` holds every computes method (1,228 lines) | open; search split out 2026-11-13; 1,121 lines at `7994b00` (see CODE-27, CODE-29) |  |  |
| CODE-28 | P3 | Code / Arch | An app's server wiring is spread over five tables in `apps.py` | **new, open** |  |  |
| CODE-29 | P3 | Code / Arch | `claudia_server` is flat: app glue next to infrastructure | **new, open** |  |  |
| CODE-30 | P3 | Code / server | Parameters are validated twice, and a handler's bug answers `command_error` | **new, open** |  |  |
| CODE-32 | P3 | Code / clients | The menu's one source lives inside the Linux shell, and the web menus are a second copy | **new, open** |  |  |
| CODE-38 | P3 | Code / naming | computes kept the generic names (`Session`, `Workspace.vue`, `standin.py`) | **new, open** |  |  |
| CODE-39 | P3 | Code / web | `OpenDialog.vue` does five jobs in 1,615 lines | **new, open** |  |  |
| CODE-41 | P3 | Code / Arch | Import cycles in computes are worked around with 29 function-level imports | **new, open** |  |  |
| CODE-47 | P3 | Code / Import | Words of a docx with a font of their own are a `formatting` loss | open, **postponed** by the owner (2026-11-25; D2004 decided, not built) |  |  |
| CODE-53 | P3 | Code / web | The failure text of a rendered container is clipped in a small frame and cannot be read in full | open |  |  |
| CODE-62 | P3 | Code / Linux client | A window that revives the shared server while the old one still holds the port starts it on a random port, not the remembered one | **new, open** |  |  |
| CODE-63 | P3 | Code / composes | The Format ▸ Styles menu lists composes' built-in `contents-title` and `contents-1` to `contents-9` as "custom" styles | **new, open** (read) |  |  |
| CODE-68 | P3 | computes | Computes cannot make a text box or a shape, though a model can hold one (a file from another app) and an export reports it as `object` | **new, open** |  |  |
| CODE-74 | P3 | Code | `export_content` still answers `{format: "claudia-export 1", ...}`, a JSON that is neither the zip of D1270 nor documented anywhere; it is recorded as an export and the panel says "exported as claudia-export 1"; no window calls it | **new, open** (size 3; remove it or make it the zip) |  |  |
| UX-92 | P3 | UX / i18n | History & Chat says "undo" and "redo" in English before a step, and the "History of the original" copies it | **new, open** (read) | 2026-11-25 |  |
| UX-95 | P3 | UX / Windows | With User Account Control on, an administrator of the PC is told to ask an administrator for the service's setup code | **new, open** (read) | 2026-11-25 |  |
| UX-96 | P3 | UX / desktop clients | A page reloaded after its server restarted gets the old setup code, and the code field appears | **new, open** (read) | 2026-11-25 |  |
| CODE-101 | P3 | Code / Import | A pptx placeholder's inherited size and alignment (a title's 44 pt, centred) are neither read nor reported | **new, open** (read) | 2026-11-25 |  |
| CODE-102 | P3 | Code / Import | A pptx box with several bulleted paragraphs comes in with one bullet (one paragraph per box), and no loss says so | **new, open** (measured) | 2026-11-25 |  |
| CODE-103 | P3 | computes I/O | The ods chart patch: a chart in a cell that is moved and described in one export makes overlapping edits, so the kept file is written anew | **new, open** (read) | 2026-11-25 |  |
| CODE-104 | P3 | computes I/O | The pictures of an xlsx that LibreOffice wrote are not read in, nor the turned ones of such an ods | **new, open** (measured) | 2026-11-25 |  |
| CODE-105 | P3 | composes I/O | docx: a paragraph mark's own run properties count as a `formatting` loss, though nothing is lost | in progress (ready for test) | 2026-11-25 |  |
| CODE-110 | P3 | Code / desktop clients | Both desktop shells cut a path longer than 4096 characters without a word; such a picture path would be saved wrong | **new, open** (read) | 2026-11-26 |  |
| PROC-70 | P3 | Process / tests | `uv run pytest clients/linux/tests` cannot load `test_contract.py`: `jsonschema` is not in the uv environment | **new, open** (measured) | 2026-11-26 |  |
| SEC-31 | P3 | Security / privacy | A viewer's office export of a document whose imported file was kept still carries that file's own authors and dates (metadata, tracked changes) | **needs decision** (read) | 2026-11-26 |  |
| PROC-72 | P3 | Process / tests | The composes-computes-creates scenario "The way back stays until I use it or start working" failed once in creates when the machine was busy: the text box on slide 9 was not there to click within 30 s | **new, open** (measured once) | 2026-11-26 |  |
| PROC-74 | P3 | Process / tests | `tests/test_must_not_break.py` fails on `main`: eight stories that are `done` have no test marked `must not break` (E0.6, E0.7, E11.7, E2.2, E3.11, E5.15, E5.2, E6.1); since 2026-12-01 eleven more (E10.7, E10.8, E2.8, E5.11, E6.20, E6.5, E8.1, E9.10, E9.28, E9.3, E9.32) | **new, open** (measured) | 2026-11-29 |  |
| CODE-113 | P3 | Code / tooling | `ruff check clients/linux` reports four errors (three `PLR0917`, one `PLW0108`) and `ruff format --check scripts` would reformat three scripts, on `main` already | **new, open** (measured) | 2026-11-29 |  |
| CODE-127 | P3 | Code / Import | The import loss codes have no words (`turn`, `rotated-object`, `off-slide-object`, `unfit-object`, `unplaced-object`, `overhanging-object`), and the Open dialog shows only a count | **new, open** (read) | 2026-11-30 |  |
| CODE-128 | P3 | Code / docs | The docstring of composes' `objects` method describes the anchor as `container: <paragraph id>`; the key is `holder` | **new, open** (read) | 2026-11-30 |  |
| CODE-133 | P3 | composes I/O | A turned text box in a fresh docx shows its words upright in LibreOffice 24.2 | **new, open** (measured) | 2026-11-30 |  |
| CODE-137 | P3 | Code / architecture | `ObjectModel` holds two more modules than it should: the names of things and the words of an object | **new, open** (read) | 2026-12-01 |  |
| CODE-139 | P3 | Code / Performance | Add to server… (`add_font_to_server`) reloads the server's whole font catalogue on the request path, holding every open document's requests meanwhile | **new, open** (read) | 2026-11-30 |  |
| UX-102 | P3 | UX / print | The preview says "An object cannot be printed: …" for the page-reference and wrap notes, which are not about an object | **new, open** (read) | 2026-11-30 |  |
| CODE-114 | P3 | Code / i18n | The web client has no plural forms: about 35 places pick a singular or a plural text with `=== 1`, which only fits languages with two forms | **new, open** (read) | 2026-11-30 |  |
| UX-105 | P3 | UX / accessibility, all apps | Every notice goes away after 6 seconds, also the warning "Your last edit was not saved", which should stay until it is dismissed (BITV 2.2.1) | **new, open** (read) | 2026-12-01 |  |
| PROC-76 | P3 | Process / tests | The e2e notice recorder misses a notice that replaces one still on screen: the `.toast` element is reused and recorded once | **new, open** (measured) | 2026-12-01 |  |
| PROC-78 | P3 | Process / web | 21 Vue components write colours as literal hex values instead of tokens, so they cannot follow dark mode or a theme file; some are deliberate (app icons, the palette's own defaults) | **new, open** (read; size 3) | 2026-12-02 |  |
| PROC-79 | P3 | Process / CI | A green CI run does not show what its end-to-end tests skipped and why: the log says "see its log", and that log is uploaded only when a job fails | **in progress** (measured; size 3; fixed on `proc-79-80-e2e-reporting`, D2019) | 2026-12-04 |  |
| CODE-140 | P3 | Code / server | The plain store opens its closed journal again on the next write, so a document used after its release still writes behind the provider's back | **new, open** (read) | 2026-12-01 |  |
| CODE-141 | P3 | Code / server | `Hub.stop` lets the documents go before it stops the worker pool, so a heavy result that comes in during the stop is committed to a closed store and lost | **new, open** (read) | 2026-12-01 |  |
| UX-106 | P3 | UX / creates, all apps | The history entry of Bring to front / Send to back names no object ("Brought an object to the front: 3 → 1 of 3"); D1741 asks for "Bring to front: Back, 3 → 1 of 3" | **new, open** (measured; divergence from D1741; size 3) | 2026-12-01 |  |
| UX-107 | P3 | UX / composes I/O | An empty container (nothing written in it yet) is not written to an OpenDocument or Word file: the file read back has no object | in progress (ready for test) | 2026-12-01 |  |
| CODE-146 | P3 | composes I/O | docx: a file written fresh says English for East Asian and Arabic for complex-script text whatever the document's language (`en-US`, `ar-SA` from the template), and says spelling and grammar were already checked (`w:proofState` clean) | in progress (ready for test) | 2026-12-01 |  |
| CODE-147 | P3 | composes I/O | docx and odt: changing a style in a kept file replaces the whole style, so the style's own language is lost on export | in progress (ready for test) | 2026-12-01 |  |
| UX-112 | P3 | UX / creates, computes | Esc that closes a dialog opened on the slide (Name & describe…) also reaches the slide: the selection is let go of, or, inside a group, the group is left | **new, open** (measured; size 3) | 2026-12-01 |  |
| CODE-149 | P3 | I/O, all apps | A kept docx, xlsx or pptx is patched without the document's own dates and authors (`info`), which odt, ods and odp are given, so the Word, Excel and PowerPoint copies are not re-dated by D411 | **needs decision** (read; size 3; D411 keeps a kept docx's `docProps/core.xml` as the file had it; SEC-31) | 2026-12-01 |  |
| UX-113 | P3 | UX / all apps | An export to another office format shows no progress: a large file is made for a long while with only a busy button | **new, open** (owner, 2026-12-01; size 2) | 2026-12-01 |  |
| UX-114 | P3 | UX / all apps | The Export dialog says the file is saved "even if you close this window": true of the dialog, but closing the browser tab or window loses the file | **new, open** (read; size 3) | 2026-12-02 |  |
| UX-115 | P3 | UX / all apps | A choice that cannot be chosen in Add font… greys only its round button: its label and description stay in full colour ("Add to <server>" when the tab cannot sign in, or for a font that comes with Windows) | **new, open** (seen in the E2E screenshot of CODE-148; size 3) | 2026-12-02 |  |
| UX-121 | P3 | UX / all apps | A refused undo or redo is said in English to every reader: the kernel's `UndoConflict` sentence is not translated | **new, open** (read; size 3) | 2026-12-04 |  |
| UX-122 | P3 | UX / computes | On a slide, a press on a chart's margin goes through the chart to the slide | **new, open** (read; size 3) | 2026-12-04 |  |
| UX-123 | P3 | UX / computes | Move to Sheet can leave part of a chart outside the sheet as shown, in its two last-resort places | **needs decision** (read; proposed: pull it in; size 3) | 2026-12-04 |  |
| CODE-151 | P3 | Code / import | An import refused because the worker pool is full says "… cannot be read" instead of that the server is busy | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-158 | P3 | Code / web | `SlideCanvas.vue` holds the Objects here list besides the slide itself (about 1,300 lines): the list's state and handlers want a component or composable of their own | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-153 | P3 | fonts | A document unloaded while a long Get runs never gets its pin step | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-154 | P3 | fonts | Hidden staging folders left by a server stopped mid-add are ignored but never deleted | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-155 | P3 | tests | `layout/tests/fonts.ts` says no font file is committed (D93), which D500 made untrue | **new, open** (read; size 3) | 2026-12-02 |  |
| PERF-19 | P3 | Performance | Server settings ▸ Fonts loads a preview font of every family when it opens, so the first change waits about 6 s | **new, open** (read; size 3) | 2026-12-02 |  |
| PERF-20 | P3 | Performance | Gets running at once hold whole families in memory, bounded only by the space limit | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-159 | P3 | Code / import | A reader error that cannot be pickled (lxml's `XMLSyntaxError`) comes back from the worker pool as a `TypeError`, so the log names the wrong error | **new, open** (measured; size 3) | 2026-12-04 |  |
| CODE-160 | P3 | tests | "Export offers a paragraph's description as a comment" fails between local midnight and midnight UTC: the comment is dated by the UTC day, the test expects the local one | **needs decision** (measured; size 3; which day is "today" for the comment) | 2026-12-04 |  |
| PERF-22 | P3 | Performance / composes | Typing in a 40,000-paragraph text in the web app is slow: "Checked " reached the history as two steps 30 s apart, though the model takes about 50 ms a keystroke | **new, open** (seen; size 2; cause not measured) | 2026-12-04 |  |
| PERF-23 | P3 | Performance / import | `distinct_name` builds the set of taken names on every call, so naming the paragraphs of an import with many named bookmarks is quadratic in them | **new, open** (read; size 3) | 2026-12-04 |  |
| PERF-24 | P3 | Performance / import | `fonts_in` opens a docx or odt once more on every import, besides the one reading of D2021 | **new, open** (measured; size 3) | 2026-12-04 |  |
| PERF-25 | P3 | Performance | `original_may_go` (copying a document) reads the kept original on the event loop, as an export did before D2022 | **new, open** (read; size 3) | 2026-12-04 |  |
| PROC-82 | P3 | Process / tests | The coverage floors of claudia-render (92, measured 96) and claudia-test-documents (89, measured 94) lag behind what the tests reach | **new, open** (measured; size 3) | 2026-12-04 |  |
| CODE-163 | P3 | creates I/O | pptx: typing in a kept file's box that holds a field (a slide number, a date) writes the field as plain words, without a loss | in progress (ready for test) | 2026-12-04 |  |
| CODE-164 | P3 | composes I/O | odt: a heading (`text:h`) with a paragraph style of the file's own that sets no outline level stays a heading of its level and drops its style without a `style` loss | in progress (ready for test) | 2026-12-04 |  |
| CODE-165 | P3 | composes I/O | odt: a file style whose internal name does not survive decoding and encoding again (`P_Custom`) gets a second style when a paragraph in it is patched | in progress (ready for test) | 2026-12-04 |  |
| SEC-39 | P3 | Security / import / security | Four readers parsed a file's XML with lxml's default parser, against SEC-15's rule (pptx presProps on every import, xlsx worksheet parts on export) | in progress (ready for test) | 2026-12-06 |  |
| SEC-41 | P3 | Security / desktop clients / linux client / security | The Linux client takes a native message from any frame of a server's page: it checks the main view's address, not the sender's frame | new, open | 2026-12-06 |  |
| PERF-26 | P3 | Performance / computes / performance / server | A heavy formula that always overruns its 30 s is sent again on every later change to the document, and holds the document's turn and a server token each time | new, open | 2026-12-06 |  |
| PERF-30 | P3 | Performance / performance / server | A language package is read on first use under a lock, for seconds, and a passing OSError is kept for ever: the first writing-tools method called from the loop will stall the server | new, open | 2026-12-06 |  |
| UX-143 | P3 | UX / a11y | Tag suggestions in Name & Describe can only be picked with the mouse: no arrow keys, Tab hides the list, no combobox role | new, open | 2026-12-06 |  |
| CODE-174 | P3 | Code / tests | The web app's coverage thresholds are global, so modules with no test hide behind well-tested ones: slide-host, use-draggable (every Modal), text-style-host, use-search, font-faces, switch-session | new, open | 2026-12-06 |  |
| CODE-178 | P3 | Code / computes | Removing a sheet may leave its pivot's definition behind: the PIVOT() cell and the names go, the entry in model.pivots stays and keeps its name taken | new, open | 2026-12-06 |  |

## Security

### CODE-152 · The Liberation fonts are not in the shipped list of font sources, though D1807 and Server settings ▸ Fonts name them · P2 · size 2 · open
**Found** 2026-12-03 building E3.13 slice d (branch `font-sources`): `sources.lock.json` was generated with `--without liberation`, because the sandbox's network refused the release file `liberation-fonts-ttf-2.1.5.tar.gz`. So a document asking for Liberation Serif shows the same-widths stand-in Tinos and no Get, while D1807 and the switch's line on Server settings ▸ Fonts ("Google Fonts and the Liberation fonts") promise it; `ReleaseArchive` is used only by tests. **Acceptance:** `uv run python scripts/make_font_sources.py --commit 38f49ace70adb7c6cfa5953562eba3fd59a01cb7` run where the release file can be downloaded; the list holds Liberation Sans, Serif and Mono; Get on Liberation Serif works against the real host.

### CODE-153 · A document unloaded while a long Get runs never gets its pin step · P3 · size 3 · open
**Found** 2026-12-02 (E3.13 d2): `get_fonts` answers late; if the document's last window closes before the font has arrived, the document may be unloaded and the pin step is never applied. The font is on the server, so the row shows *As written* next time, but the history has no line saying who got it. **Acceptance:** the step is applied (the document kept loaded until the Get ends), or the case is decided as accepted.

### CODE-154 · Hidden staging folders left by a server stopped mid-add are ignored but never deleted · P3 · size 3 · open
**Found** 2026-12-02 (E3.13 d2): files of a Get or an add go into a hidden staging folder and move into place when checked; a server stopped in between leaves the folder, which the catalogue now ignores but nothing removes. **Acceptance:** the server deletes leftover staging folders when it starts.

### CODE-155 · `layout/tests/fonts.ts` says no font file is committed (D93), which D500 made untrue · P3 · size 3 · open
**Found** 2026-12-02 (E3.13 d1): a stale comment; the built-in families' files are committed since D500. **Acceptance:** the comment says how the layout tests find their fonts today.

### PERF-19 · Server settings ▸ Fonts loads a preview font of every family when it opens, so the first change waits about 6 s · P3 · size 3 · open
**Found** 2026-12-02 (E3.13 d3): the page requests a WOFF2 preview for every family at once; the browser queues the first PATCH behind them. **Acceptance:** previews load lazily (visible cards first) or after the page is usable; a change answers within 1 s on a server with the starter set and 20 added families.

### PERF-20 · Gets running at once hold whole families in memory, bounded only by the space limit · P3 · size 3 · open
**Found** 2026-12-02 in the review of E3.13 slice d: each Get holds its family's files (up to 64 MB) or a release archive in memory until they are checked, and only the server's total for got fonts (2 GB by default) bounds how many run at once. **Acceptance:** at most a few Gets download at the same time (the others wait in the register), or files stream to the staging folder.

### SEC-09 · User names can be confusable · P3 · unverified
**Evidence (read).** `claudia_container.crypto._normalise_name` uses NFKC and `casefold`, which does not fold Cyrillic
`а` to Latin `a`. Only an owner adds users, so the risk is an owner impersonating a colleague in the history.
**Fix.** Reject mixed-script names, or mark two confusable names in one document. Verify with a two-user test first.

### SEC-16 · The LaTeX program setting accepts any executable · P3 · partly fixed
**Evidence (read).** `PUT /api/admin/settings/typeset` stores any path; `resolve_program` accepts any runnable file.
An administrator is trusted, but with SEC-12 that is anyone, and even without it a stolen admin session becomes
"run this binary on every formula". **Fix.** Accept the setting only after the program answers `--version` with an
XeTeX / pdftocairo banner (in the sandbox), and show what it answered on the settings page.

## Performance

### PERF-06 · Threshold packing blocks the event loop · P3 · verified open (narrowed 2026-11-22)
**Narrowed 2026-11-22 (E2.1 closed).** Rewriting the whole zip is accepted up to about 50 MB (D1269); above that,
appending is the trigger for a story. **What stays open:** `_after_change` → `_pack` in `claudia_server/sealed.py` packs
on the event loop every 500 changes, so every other document on the server waits while a large file is rewritten. The
way out is a worker thread behind the document's lock, as D1282 describes for renewal.
**Evidence (documented, E2 slice 3 notes).** Packing writes the whole zip again every 500 changes and at release.
Release runs in a thread; threshold packing does not. Fine up to some tens of megabytes; larger documents need
appending or a split.

### PERF-07 · Structure edits recalculate the whole workbook · P3 · verified open
**Evidence (documented, formula notes).** Inserting a row in a workbook of 100k formulas takes about 12 s: every
formula is rewritten and recalculated. Ordinary edits are incremental and fast (~0.25 ms in a 50k-row workbook).
**Fix.** Rewrite only formulas that refer to the edited sheet; move cells without recompiling.

---

### PERF-08 · The first chart downloads all of Plotly · P3 · new, open
**Evidence (measured).** `ChartView.vue` lazy-loads `plotly.js-dist-min` (good), but that is the full bundle: a 4.6 MB
chunk (`web/.output/public/_nuxt/`), most of it map and 3-D code, for one bar chart. It also carries tile-server URLs
(only used by map traces, never fetched today). **Fix.** A custom Plotly bundle with `bar` (and the next planned
types) via `plotly.js/lib/core` + `plotly.js/lib/bar`, about 1 MB. **Acceptance.** The chart chunk ≤ 1.2 MB, guarded by
a size check in the web job.

## UX and UI

### UX-08 · Open and Create sit side by side · P3 · open
A mistyped document name on *Open* gives "the name or password is not right (or there is no such document)", and one
click on *Create document* then makes the person owner of a new empty document.
**Fix.** While the server lists documents, say when the typed name is not in the list; mark the default button by
context; make placeholders visibly lighter than entered text.

### UX-22 · The history speaks three dialects · P2 · new, open
**Evidence (measured, the three apps side by side).** computes: `ann A1 = Item`, `add sheet Sheet1` (terse, formula
style); composes: `typed "…"`, `new paragraph`, `style title`, `changed the style heading-1…` (lower case, ids instead
of names); creates: `Added a text box`, `Wrote Hello slide`, but `Add shape` (capitalised, past tense and imperative
mixed). The panel tab says "History & Chat", the header button "History & chat". **Fix.** One rule in the design
system (`notes/design-system.md`): past tense, lower case, the thing's *name* not its id, the value last; e.g.
`added a text box`, `added a circle`, `set A1 to Item`, `changed the style Heading 1`. The label strings live in one
place per app (`describe` of each command), so this is a wording pass plus a test that every command kind has a
description in that form. **Acceptance.** A test per app that walks every command kind's description.

### UX-23 · Panel layout and undo placement differ between the apps · P3 · new, open
**Evidence (screenshots).** In composes the suggestions sit above the History & Chat / Help tabs, so the tabs move
to the middle of the panel; in computes and creates they are at the top. Undo/redo: in the formula bar on the left
(computes), at the right end of the insert bar (creates, with Delete), absent from the bar in composes. The decided
History filter row (All / Conversation / Changes) is not built yet. **Fix.** Tabs always at the top; composes'
suggestions become a section inside "History & Chat" (or a third tab only in composes, by decision); undo/redo in the
same place in all three bars, mock-up first (`notes/mockups/`).

### UX-101 · While I edit a text box, its words are drawn smaller and paler · P2 · size 2 · open
**Measured** 2026-11-30 on `main` at `b49fe65` (rotation survey, Chromium): a text box shows "Turned text box words"
in its paragraph style (12 pt in composes, the slide's scaled size in creates); a double press opens the editor in
place, and the same words are drawn at about half the size in creates and smaller in composes, in a grey; Enter
shows them at their size again. The same upright and turned, so not about turning. **Read:** the editor is
`ParagraphEditor.vue`, used by `SlideCanvas.vue` and `TextObjectLayer.vue` (D1232); whether it takes the box's
paragraph style and the slide's scale was not traced. **Acceptance:** in creates and composes, the words of a text box
and of a shape have the same size, face and colour while they are edited as when they are shown.

## Process and code

### CODE-03 · README is out of date · P3 · open
Not re-checked in this round.

### CODE-04 · Untyped functions escape the type check · P3 · verified open
**Evidence (read).** `pyproject.toml` sets `check_untyped_defs = true` but not `disallow_untyped_defs`, so a function
with no annotations is not checked against its signature — for example `SinglePageApp.get_response(self, path, scope)`
and `Gateway._hello` in `app.py`.
**Fix.** Turn on `disallow_untyped_defs` for `claudia_core` first (nearly typed already), then package by package with
per-module overrides.

### CODE-06 · `--max-connections` is per document, not per server · P3 · open
Rename to `--max-connections-per-document`, document it, and keep the server-wide caps from SEC-02 separate.

### PROC-15 · The tracker and the backlog lag the code · P2 · partly fixed
**Evidence.** In this file PERF-01, PERF-05, UX-01, UX-03 and UX-05 were "verified open" although fixed in the tree
(corrected above). In the backlog, E7.7 is `todo`, 0 % with a "Built 2026-11-11" paragraph; 64 of 90 stories that are
`in-progress` sit at exactly 50 %, which the README calls "an estimate from the code, not from hope" — 50 is a
placeholder. **Fix.** A branch that fixes a tracked item changes its row in the same commit (CONTRIBUTING rule);
`test_backlog.py` could refuse `progress: 50` on a story without a status-evidence paragraph.

### CODE-111 · The Windows and macOS menus are always in English · P2 · size 2 · open
**Read** while building slice 6 of the menu work (branch `menus`): `clients/neutralino/src/menu.ts` builds the native
menu from `src/generated/menu.<app>.json`, which holds the definition's English labels, and nothing in the shell page
translates them; the page only relabels the entries whose words change (Undo …). The Linux shell translates its menus
with gettext (`menu_xml`'s `translate`), and the web its own. So a German person sees German menus on Linux and on the
web and English ones on Windows and macOS. **Fix:** the shell page takes the page's catalogue for the locale it was
welcomed with, or the generator writes one listing per language (slice 8 of the menu work, I18N). **Acceptance:** a
shell page test with the German catalogue: File ▸ Open ▸ Document… is "Datei ▸ Öffnen ▸ Dokument…".

### PROC-72 · A names scenario failed once in creates on a busy machine · P3 · size 3 · open
**Measured** once on `menus`, 2026-11-26: `tests/e2e/specs/test_names.py::test_the_way_back_stays_until_i_use_it_or_start_working`
failed while the Linux client's GTK tests and the web unit tests ran beside the browser specs: Ben's
`select_object` waited 30 s for `[data-testid=slide] .obj` on slide 9 and found none. It passed three times alone and
in the next full run. Probably the slide's objects arrive late under load and the step clicks before it has waited
for them. **Acceptance:** the step waits for the text box Ann made on slide 9 to be shown to Ben before it selects.

### PROC-74 · Eight done stories have no test that must not break · P3 · size 3 · open
**Measured** 2026-11-29 on `main` (found while closing E3.12): `uv run pytest tests/test_must_not_break.py` fails with
"mark the test of each story's key risk (coding standards §2)" for E0.6, E0.7, E11.7, E2.2, E3.11, E5.15, E5.2 and
E6.1. The test is red for every branch, so a branch cannot tell its own gaps from these. **Acceptance:** for each of
the eight stories the test of its key risk carries the `must not break` mark (or the story is listed in
`NOT_MARKED_YET` with a reason the owner agreed), and the test is green on `main`.
**Stopgap 2026-11-29** (to get `main`'s CI green after E3.12): the eight are listed in `NOT_MARKED_YET`, in a block of their
own. The rule is not met for them until the owner names the test of each key risk and the mark goes on; then the
block goes.
**Update 2026-12-01** (measured on branch `e10-1-order-and-groups` after merging `main`): eleven more stories are `done`
since the Taiga sync and have no mark either: E10.7, E10.8, E2.8, E5.11, E6.20, E6.5, E8.1, E9.10, E9.28, E9.3 and
E9.32. They are not in `NOT_MARKED_YET`, so the test is red again for every branch. Same acceptance.

### CODE-113 · ruff reports errors in the Linux client and three unformatted scripts · P3 · size 3 · open
**Measured** 2026-11-29 on `main`: `ruff check clients/linux` finds four errors, `PLR0917` (more than five positional
arguments) at `claudia_shell_gtk/files.py:39`, `claudia_shell_gtk/window.py:157` and `tests/test_files.py:28`, and
`PLW0108` (needless lambda) at `tests/test_private_server.py:419`. `ruff format --check scripts` would reformat
`scripts/api_surface.py`, `scripts/odf_libreoffice_check.py` and `scripts/run_test_documents.py`. None of it is from
the CODE-108 work. **Acceptance:** both commands finish without a finding; where a positional signature is meant, the
rule is switched off for that line with a reason.

### CODE-114 · The web client has no plural forms · P3 · size 2 · open
**Read** 2026-11-30 on `main` (found in the review of E1.18's proposal slice, D1439). `createTranslator`
(`web/app/lib/i18n.ts`) has no plural function, so the web client chooses between two texts by `n === 1` in about 35
places: the bottom bar of composes (`TextWorkspace.vue`: words, paragraphs, proposals), `noun-phrases.ts`, `print/`,
`admin-fonts.ts`, `AdminFonts.vue`, `AddFontsDialog.vue`, `PivotPanel.vue`, `SqlEditor.vue`, `SearchPanel.vue`,
`login-wait.ts` and others (`git grep -nE "=== 1 \? t\(" web/app`). The coding standards ask for plural forms. English and
German have two forms, so nothing is wrong today; a language with more (Polish, Czech, Russian, Arabic) cannot be
translated right, and the bottom bar's lone "word"/"words" are not even counted texts. **Fix:** a plural lookup in
`createTranslator` fed by the `.po` file's `msgid_plural` and `Plural-Forms` (`extract_i18n.py`, `po_to_json.py`), then
the places moved to it. **Acceptance:** a unit test with a three-form language picks the right form for 1, 2 and 5;
`git grep` finds no `=== 1 ? t(` in `web/app`.

### CODE-127 · The import loss codes have no words, and the Open dialog shows only a count · P3 · size 2 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats): the words of a loss code are made by
`lossLines` (`web/app/lib/export-losses.ts`), which only the Export dialog uses; `OpenDialog.vue` adds up the import
losses into one number. The import codes `turn` (pptx), `rotated-object`, `off-slide-object`, `unfit-object`,
`unplaced-object` (odp) and `overhanging-object` have no words anywhere; `look:rotation` has words that nothing shows on
import. **Owner, 2026-11-30:** loss reporting gets its own fixes, outside E10.31 and E10.32. **Acceptance:** every
import loss code has words in English, German and the pseudolocale, and a person sees them when a file is opened.

### CODE-128 · A stale docstring for composes' `objects` method · P3 · size 3 · open
**Read** 2026-11-30 on `main` at `b49fe65` (rotation trace): `_objects` in `claudia_server/composes.py` says an
object's anchor is `container: <paragraph id>`; the anchor's key is `holder` (`claudia_composes/anchors.py`).
**Acceptance:** the docstring names `holder`.

### CODE-133 · A turned text box in a fresh docx shows its words upright in LibreOffice · P3 · size 3 · open
**Measured** 2026-11-30 by workstream B (branch `rotation-files`, E10.32): a text box turned in claudia and written to
a new docx opens in LibreOffice 24.2 with the box turned and its words upright. The file before that branch did the
same, so the branch did not cause it; not investigated (Word not tried). **Acceptance:** the words of a turned text
box in a fresh docx turn with it in LibreOffice and in Word.

### CODE-134 · A pptx patch rewrites the look of words the person did not restyle · P2 · size 2 · open
**Measured** 2026-11-30 by workstream B (pictures of its "use it before delivery"): when the words of an object of a
kept pptx change, `_patch_shape` (`claudia_creates_io/pptx.py`) writes the words' look anew, so the file's font size
changes though the person only typed. Older than the rotation work. **Acceptance:** new words in a kept pptx keep the
look the file gave the words around them, unless the person changed it.

### CODE-137 · `ObjectModel` holds the names of things and the words of an object · P3 · size 3 · open
**Read** 2026-12-01 while deepening `ObjectModel` for E10.33 to E10.35 (`notes/e10-1-architecture.md`, *Deepening
ObjectModel*). Two parts of the mixin in `claudia_core/objects.py` are modules of their own that live inside it:
- **The names of things** (≈134 lines: `named_things`, `unnamed_things`, `thing_name`, `set_thing_name`, `rename_command`,
  `check_thing_name`, `name_holder`, `names_in_use`, …). Creates adds its slides and composes its paragraphs by
  overriding these with `yield from super()`, so the name space of a document is spread over three classes. One name
  space owned by the document, to which each app adds its kinds of thing, would keep the rules of E1.13 in one place.
- **The words of an object** (≈250 lines: list items, typing, the words of a table's boxes): everything about the text in
  an object, behind the `TypingHost` and list-item seams.
Not part of E10.33 to E10.35 (the stack, the commands and the checks are deepened there). **Acceptance:** each is a module
with its own interface and tests through it; `ObjectModel` and the apps' models use it and keep no copy of its rules; the
behaviour of names and of words in objects is unchanged (the existing tests pass unchanged or move to the new interface).

### UX-102 · The page-reference and wrap notes say "An object cannot be printed" · P3 · size 3 · open
**Read** 2026-11-30 by workstream A (`PrintPreview.vue`): every note of the print preview is put into the sentence "An
object cannot be printed: …", also the notes about a page reference and about a wrap that did not settle, which are
not about an object. **Acceptance:** those notes get a sentence of their own, translated.

### PROC-75 · `e2e-styling` fails under load · P2 · size 2 · open
**Measured** 2026-11-30 on CI: the runs for two pushes to `main` 25 s apart (`f46bee4`, `9e4241e`, both changing only
`claudiaoffice-log/`) both failed in `web/e2e/styling.cjs` with the second paragraph's style `heading-2` where `body`
is expected; the rerun passed, and the script types its own document. A flaky test is a size-2 bug (coding
standards). **Acceptance:** the script waits for what it checks instead of for time, and passes when two runs share the
machine.

### UX-105 · Every notice goes away after 6 seconds, also "Your last edit was not saved" · P3 · size 3 · open
**Read** 2026-12-01 while building PERF-02 (`web/app/lib/base-session.ts`, the notice of close code 4507): every notice of
the web app, and so of both desktop shells, is taken away after 6 seconds, the new warning that an edit was not saved
too. It is announced through the live region, but a person who looks away loses it. BITV 2.2.1 (timing adjustable): a
warning about lost work stays until it is dismissed. **Acceptance:** a warning stays until the person closes it (button
and Escape); an information notice may still go; a vitest test and the `not-saved.feature` scenario check it.

### PROC-76 · The e2e notice recorder misses a notice that replaces one still on screen · P3 · size 3 · open
**Measured** 2026-12-01 while building PERF-02: `tests/e2e` records a notice when the `.toast` element appears; a second
notice that replaces the first one in the same element is never recorded. So the step "I am told …" of
`not-saved.feature` accepts the server's refusal *or* the 4507 notice, and only a vitest test checks the notice itself.
**Acceptance:** the recorder records every text the element shows; the step then asks for the notice.

### CODE-140 · The plain store writes again after it was let go · P3 · size 3 · open
**Read** 2026-12-01 while building PERF-02 (`claudia_server/filestore.py`, `JournalStore`): `close()` closes the journal,
but the next write opens it again, so a `Document` still held somewhere after `FileProvider.release` writes to the file
behind the provider's back (before PERF-02 too). The sealed store refuses instead. **Acceptance:** a write after `close`
is refused as in the sealed store; a test through `FileProvider`. A shared base for both stores (the review's A11,
`notes` of PERF-02) belongs here if it stays simple.

### CODE-141 · `Hub.stop` lets the documents go before it stops the worker pool · P3 · size 3 · open
**Read** 2026-12-01 in the review of PERF-02 (`claudia_server/hub.py`, `Hub.stop`): the documents are released (packed,
their journals closed) before `workers.stop()`, so a heavy formula result that finishes during the stop is committed to
a closed store; the write fails, nothing was acknowledged, and the result is recalculated after the restart (before
PERF-02 too). **Acceptance:** the hub stops taking heavy results, then stops the pool, then lets the documents go; a
test with a heavy job that ends during the stop.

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

### UX-106 · The history entry of Bring to front / Send to back names no object · P3 · size 3 · open
**Measured** 2026-12-01 while building E10.33 step 2 (branch `e10-1-order-and-groups`, `claudia_core/object_commands.py`,
`RestackObject.summary`): the entry reads "Brought an object to the front: 3 → 1 of 3". D1741 asks for an entry that
names the object, "Bring to front: Back, 3 → 1 of 3". A summary is made from the command alone; to name the object, the
command has to carry the name it had then, and a redaction has to take that name out again. The owner kept the wording
for now (2026-12-01); `stack-order.feature` says it. Related: UX-60 (a drag in composes names no object either), CODE-31
(summaries are not translated). **Acceptance:** the entry names the object as it was called when the command ran, a
redaction removes the name, and the scenario "Bring to front puts an object in front, for good" asks for it.

## Found while building E3.17 (2026-12-02)

Logged at the owner's word of 2026-12-02, after E3.17 was delivered.

### UX-115 · A choice that cannot be chosen in Add font… looks as if it could · P3 · size 3 · open
**Seen** 2026-12-02 in the E2E screenshot of CODE-148 (branch `font-sources`): in Add font…, "Add to <server>" is disabled
when this page cannot sign in to the server and when the font comes with Windows or Office (D1806); only the radio
button greys, while its label ("Add to Studio server") and its description ("Every document on Studio server can use
it. Needs the server administrator's sign-in.") keep their full colour. The reason under it is given in words, so
nothing is hidden, but the choice looks available. **Acceptance:** a disabled choice's label and description are drawn
in the muted text colour (contrast still at least 4.5:1, BITV 9.1.4.3), in Add font… and every dialog using the same
`.choice` pattern.

### UX-114 · "even if you close this window" is true of the dialog only · P3 · size 3 · open
**Read** (2026-12-02): the Export dialog says, while a file is made (D1824), "The file is being made. It will be saved
when it is ready, even if you close this window." Closing the dialog keeps the file coming; closing the browser tab or
window ends the connection, and the server drops the answer (D1823). **Acceptance:** the sentence says what is true
(the dialog), in English and German.

### CODE-151 · A full pool makes an import say the file cannot be read · P3 · size 3 · open
**Read** (2026-12-02): `app._read_upload` turns every exception of the worker pool into "{name} cannot be read",
`PoolBusy` too. **Acceptance (first test):** an import while the pool is full is refused as busy ("The server is busy,
try again in a moment."), and the upload is still there to try again.

### CODE-158 · `SlideCanvas.vue` holds the Objects here list too · P3 · size 3 · open
**Read** (2026-12-02, code review of `e10-1-order-and-groups`): `SlideCanvas.vue` grew from 772 to about 1,300 lines with
E10.33 to E10.35; besides drawing the slide it keeps the Objects here list (D1742, D1744, D1750): where it is open, the
order previewed while a row is dragged, the group forming on a drop, what the list says, and the handlers of its rows.
Two reasons to change in one file. **Acceptance:** the list's state and handlers live in a component or composable of
their own with unit tests of their own; `SlideCanvas.vue` only places it and draws what it previews; the stack-order,
groups and object-names scenarios pass unchanged.

## Found while grilling E3.17 (2026-12-01)

Logged by the owner's word of 2026-12-01, in the grilling of E3.17 (one office format interface; import and export on
the worker pool). CODE-150 is fixed by E3.17; CODE-149 waits for the owner's decision (D411 keeps a kept docx's
core properties as the file had it); UX-113 is left out of E3.17 on purpose.

### CODE-149 · A kept docx, xlsx or pptx is patched without the document's dates and authors · P3 · size 3 · open
**Read** (2026-12-01): `apply_edits_to_odt`, `apply_edits_to_ods` and `apply_edits_to_odp` take `info` (who made and
last changed the document, and when, from `Reader.log`, D411, D2008); `apply_edits_to_docx`, `apply_edits_to_xlsx` and
`apply_edits_to_pptx` take none, so a patched Word, Excel or PowerPoint file keeps whatever its original said. Not
measured whether that shows anything a reader's role may not read (it is the original's, not the history's).
**Acceptance:** the six formats are given the same export job; a kept docx, xlsx and pptx are dated and authored as a
fresh one is, and a viewer's carry no creator, changer or date from the history (as SEC-26 asks of the fresh files).

### UX-113 · An export to another office format shows no progress · P3 · size 2 · open
**Asked for** by the owner (2026-12-01): once exports run on the worker pool (E3.17) a large file is made for as long as
it takes (no time limit), and the Export dialog shows only a busy button and the sentence that the file is saved when it
is ready. The dialog needs a progress bar. Not part of E3.17. Open for the design: what the converters can report
(paragraphs, cells, slides written), how often it is sent, and how it is said to a screen reader (BITV 4.1.3).
**Acceptance:** while an export to docx, odt, xlsx, ods, pptx or odp is being made, the Export dialog shows how far it is,
and a screen reader is told without being flooded.

## Round of 2026-11-13 at `cfa2d91`

### PERF-10 · What-if outcomes are recalculated on the event loop · P2 · new, open
**Evidence (measured).** Three inputs with 30 alternatives each and 1,000 formulas reading them: every edit of an input
*or of any of the 1,000 dependent cells* takes 9.0–9.5 s (`outcomes.py`: 27,000 combinations, sampled to 2,000 ×
1,000 cells, `MAX_WORK = 2_000_000`). An edit elsewhere costs 1 ms. The calculation is synchronous inside the command, so
the server answers nobody for those seconds.
**Fix.** Apply the edit and answer at once with the first alternatives' values; compute the summaries in the worker
pool (CODE-13) and send them as their own event (`outcomes` with the revision they belong to; a newer revision cancels an
older run). Then lower `MAX_WORK` for the synchronous path to what fits in ~50 ms, or drop it. **Test:** a server test
with the model above that an edit is answered in < 200 ms and the outcomes event follows.

### UX-34 · In computes and creates the AI refuses every change by default · P3 · deferred
**Evidence (read and measured).** D262 makes *suggest* the default in all three apps and says proposals (D263) must come
before the AI writes anything in computes or creates. Proposals exist only in composes (`SUGGEST_METHODS`:
`computes: ()`, `creates: ()`), so with the default switch every request that would change something is answered "I
cannot prepare a proposal in this app yet … Switch to act mode". To a first-time user the AI looks broken — UX-20's
symptom again, now by design.
**Options.** (a) Build proposals for computes and creates first (E7.8, D263; days). (b) Until then show what composes
shows: the switch disabled with one line, here "This app's AI acts; it cannot suggest yet", and send *act*. (c) Per-app
default. Recommendation: (b) now, (a) as planned. **Test:** `demo.cjs` asks `@ai` without touching the switch and sees
a change.
**Owner (2026-11-13):** not a P1: the AI is not fully built yet, and this is addressed with it. Deferred.

### CODE-19 · Debugging code left in the journal · P3 · new, open
`claudia_container/journal.py` keeps `_open_in_this_process` (scans every object of the garbage collector) from the
Windows CI hunt, and `_replace` sleeps up to ~10 s on Windows on the event loop (with PERF-02). The CI cause was
Controlled Folder Access. **Fix:** drop the diagnostic; move the retry off the loop with PERF-02.

**Re-checked 2026-11-24 (bug eater triage):** the scan and the retry now live in `claudia_file_writer/atomic.py` (lines 56–95), not in `journal.py`; part of the execution-model work (A1 in `notes/bug-eater-queue.md`).

### CODE-21 · One module for every computes method · P3 · new, open
`claudia_server/computes.py` is 1,228 lines: cells, names, SQL, styles, images, charts, random numbers, outcomes, search.
composes already split its lists out (`composes_lists.py`). **Fix:** one module per feature, registered on the same table.

## Round of 2026-11-15 at `078d19d`

### UX-42 · A document cannot be renamed · P2 · decided, open
Reported by the owner: Details… says "The name is sealed into the file and cannot change". **Read:** D533 binds every
sealed part, every person's key slot included, to `name:uid`. **Decided (D536):** bind to the uid alone; the owner
renames; clients keep the uid. Build: E5.21.

### UX-43 · A fenced text box becomes a container in two steps · P3 · open
**Read:** `slide-session.ts` `fenceToContainer` adds the container and then removes the box: two entries in the
history (one undo brings the box back next to the container) and the container gets a new default name, so a tag to the
box shows it as gone. **Fix:** one server request that replaces the box in one `Batch`, giving the container the box's
name.

## Code review of 2026-11-15 at `7994b00`

### CODE-28 · An app's server wiring is spread over five tables · P3 · new, open
`claudia_server/apps.py` keys five dicts by app name: `_METHODS` (23), `_ENGINES` (44), `MODEL_METHODS` (55),
`SUGGEST_METHODS` (73), `_LENSES` (76), plus `if model_cls.app == "creates"` in `methods_for` (84) and a computes-only
`workbook_context`. Changing what an app may let the AI do, or adding an app, means five edits in one file far from the
app's own code, and nothing says an app is complete.
**Recommendation:** one `AppSpec` per app (method table or factory, stand-in engine, model methods, suggest methods,
lens), declared beside the app's methods; `apps.py` keeps a registry of specs. Fits the single-server move (D430).

### CODE-29 · The server package is flat: app glue next to infrastructure · P3 · new, open
`claudia_server` has 57 modules in one folder. App-specific ones (`computes.py`, `composes.py`, `creates.py`,
`composes_lists.py`, `computes_search.py`, `composes_search.py`, `creates_search.py`, `workbook_lens.py`,
`slide_lens.py`, `standin.py`, `standin_text.py`) sit beside the gateway, hub, auth, certificates, file store and
workers. Extends CODE-21.
**Recommendation:** `claudia_server/apps/<app>/` with `methods`, `search`, `lens`, `standin` (and feature modules
for CODE-21); shared wire code (`object_methods`, `search_methods`, `rendered`, `styles`, `thing_names`) in one
`shared/` folder or at the top.

### CODE-30 · Parameters are validated twice, and a handler's bug answers `command_error` · P3 · new, open
(a) A method's parameters are a string (`"id:str row:int col:int base:revision?"`, parsed by
`protocol._parse_params`, 263) apart from the handler's keyword arguments; nothing checks that the two agree, so a
mismatch shows only when the method is called. (b) Handlers check again what the type already did, or what a type
could do: `computes._limit` (393) re-checks `number?`; `random_preview` checks `isinstance(distribution, str)` though
the spec says `str`; `_index` (206) and `_whole` (306) are one range check twice, with different messages.
(c) `MethodTable.dispatch` (416) turns every `ValueError` and `LookupError` into `command_error` with the exception's
text, because commands refuse that way: a `KeyError` from a bug in a handler looks like a refusal and is not logged.
**Recommendation:** a test that each method's parameter names equal its handler's keyword arguments
(`inspect.signature`); ranges as parameter kinds or one helper; commands refuse with `KernelError` subclasses so that
`dispatch` can log anything else as an internal error.

### CODE-31 · The history speaks English to everybody · P2 · new, open
Every command's `label` and `summary` is an English f-string (about 65 `summary` properties in core, computes,
composes and creates, e.g. "The document lets go of the shape …", `claudia_core/objects.py` 1036). `_entry_view`
(`protocol.py` 742) sends them as they are, and `SidePanel.vue` (449) shows `summary` and `origin` ("undo", "redo")
untranslated. None of them is in `po/claudia.pot`. A German user sees German menus and an English history. It is
also presentation text in the kernel.
**Recommendation:** a command describes itself as a msgid plus parameters; the server translates in the connection's
locale with `msg` (as it does for errors) or the client does. Test first: a German connection's `log` answer has no
English summary for a cell edit, a moved object and an undo.

### CODE-32 · The menu's one source lives inside the Linux shell, and the web menus are a second copy · P3 · new, open
`clients/linux/src/claudia_shell_gtk/manifest.py` is the source for the GTK menus, both Neutralino shells' menus
(`clients/{macos,windows}/tools/generate_menu.py`, two near-identical generators writing byte-identical JSON) and the
web's keys (`scripts/generate_keys.py`). It also holds the GTK XML writer (`menu_xml`). The web's menu *structure* is
written again by hand (`web/app/lib/document-menus.ts` and the three workspaces), and D361's test compares the two.
`LANGUAGES` is kept by hand in `manifest.py` and `web/app/lib/i18n.ts` (D160).
**Recommendation:** the manifest as data in a neutral place (`clients/contract/menus/` or a small package), the GTK
XML writer staying in the Linux shell; the web's menu structure generated from it like `keys.generated.ts`, each
client binding handlers by action id; one generator writing the Neutralino JSON once (with CODE-14).

### CODE-38 · computes kept the generic names, and the code uses three vocabularies · P3 · new, open
`web/app/lib/session.ts`'s `Session` and `components/Workspace.vue` are the workbook's, beside `TextSession`,
`SlideSession`, `TextWorkspace` and `SlideWorkspace`. On the server, `standin.py`'s `ScriptedEngine` is computes'
stand-in and `standin_text.py`'s `TextEngine` is composes' (it reads like a layout engine); creates' is
`NoModelEngine` in `apps.py`. Names mix the brand (`computes.py`, `composes_search.py`), the document kind
(`workbook_lens.py`, `slide_lens.py`, `SheetGrid.vue`) and the model (`WorkbookModel`, `TextModel`).
**Recommendation:** `SheetSession` / `sheet-session.ts`, `SheetWorkspace.vue`, `WorkbookStandIn`, `TextStandIn`; and
one rule written down (e.g. the brand names an app's package or folder, the document kind names the things in it).

### CODE-39 · `OpenDialog.vue` does five jobs in 1,615 lines · P3 · new, open
Server bookmarks (connect, switch, rename), the shell bridge, the document list with collections and drag and drop,
file import, recovery and details editing, plus remembered settings, in one component. `SheetGrid.vue` (1,568) and
`Workspace.vue` (1,389) are next. All 85 components sit in one flat folder.
**Recommendation:** `ServerList`, `DocumentList` (with collections) and `FileImport` as components or composables
that `OpenDialog` arranges; components grouped by app and purpose (`sheet/`, `text/`, `slide/`, `admin/`,
`dialogs/`), which Nuxt resolves with path prefixes.

### CODE-41 · Import cycles in computes are worked around with function-level imports · P3 · new, open
**Measured:** ruff's PLC0415 is off for the whole repository ("local imports break the kernel's import cycles on
purpose"); there are 44 such imports, 29 in `claudia_computes`. Two directions of knowledge cause most of them:
`CellRegion.transformed` (`region.py` 43) imports and switches on command classes, so every new structural command
means editing the region; `WorkbookModel` imports its own commands (`model.py` 488, 655) to build its first sheet and
to rename a sheet as commands.
**Recommendation:** let a command say how it moves a region (a method, or a table keyed by command kind) and move
command construction out of the model; then turn PLC0415 on per package with named exceptions.

### CODE-47 · Words of a docx with a font of their own are a `formatting` loss · P3 · new, open
**Measured** (reported as bug C, size 3): a run with its own `w:rFonts` (not through a style) keeps the paragraph
style's font and is reported as `formatting`, since the text model has no direct formatting (D306). Belongs with the
way direct formatting comes in (D379 for computes: provisional styles); until then the loss report is right.
**Batch 4** (D2004 decided, not built): a paragraph has one style and no styled words inside it, so D2004 needs those
first (`implementation-notes/bug-eater-batch-4.md` says what); a smaller step would give a paragraph whose words all have
the same font of their own a provisional paragraph style. **Postponed** by the owner (2026-11-25); the decision is
written as D2004.

### CODE-53 · The failure text of a rendered container is clipped in a small frame · P3 · open
**Read** (`RenderedFace.vue`, `.state` has `overflow: hidden`; the frame is as big as the picture was): a long message,
and the lines of the diagnostics under it, are cut off with no way to read the rest in the container. Recommendation:
the face shows the first line and the full message is in a tooltip and in the object's description, or in a popover
opened with Enter; the message stays an alert for screen readers in full. Acceptance: a test that a 300-character message
is reachable in full from the face (text in the DOM, not hidden from assistive technology).

**Re-checked 2026-11-24 (bug eater triage):** the face is `ContainerFace.vue` now (`RenderedFace.vue` is gone); `.state{overflow:hidden}` and the diagnostics cut to three are still there.

## Round of 2026-11-17 (stabilisation, `main` at `f150f0d`)

### CODE-63 · The Format ▸ Styles menu lists composes' contents styles as "custom" · P3 · new, open (read)
`TextWorkspace.vue` groups the styles of a text: headings, Body text, three called-out blocks, then `customStyles()`,
which is every paragraph style that is neither of those nor a heading. `contents-title` and `contents-1`…`contents-9`
are built-ins of composes (the look of a table of contents' lines) and are paragraph styles by kind, so they land in
the trailing "custom" group of every document. Found while replacing the web's own list of built-in ids (CODE-60).
**Fix.** Decide whether a person applies them to a paragraph at all (the contents entries take them by themselves). If
not, send a flag with each style view (`"for": "entries"`) and leave them out; this is also the way to remove the
three hand-written ids. **Acceptance.** A new text's Format ▸ Styles menu has no `Contents 1`.

### CODE-62 · A window that revives the shared server while the old one still holds the port starts it on a random port · P3 · new, open
**Measured** (found while fixing the `deb.yml` job on 2026-11-17, reported to the owner as a size 3 bug): D445 says
every app of the suite talks to one shared local server on the same port. When the server is gone, a shell window
revives it (`_keep_presence` in `clients/linux/src/claudia_shell_gtk/private_server.py`, then `desktop_server.py`). If the old server process
is still shutting down and holds the port, `free_port` chooses a random one, so the revived server lives on a port
nobody has remembered and `desktop-server.json` and `CLAUDIA_SERVER_PORT` no longer agree with it. The CI job showed
it: the window was ended after the server, revived it on a random port, and the new server then found the folder lock
of the old one ("another Claudia server uses …/documents"). The Neutralino twin, `clients/neutralino/src/private-server.ts` (then `desktop-server.ts`),
is built the same way and is likely affected (**read**, not run).
**Acceptance:** a test in which the first server still holds the port while a window revives it: the revived server
waits for the port (a bounded time) and starts on the same one; only when the port stays taken does it say so, instead
of silently using another.
**Worked around** in `deb.yml` (the window is ended first, then the server is waited for); the cause is not fixed.
**Since E8.5 part 1 (2026-11-25, `mac-installer`):** a revived server is started again on the port its page is on when
that is free; when it is held, on the next port of her range (D1621), written down as `instead`, so her apps agree on
it. The bounded wait the acceptance asks for is not built.

## Round of 2026-11-19 (object interaction, branch `object-interaction`, D1221–D1231)

### UX-45 · A resize from the top or left handle is two history entries in composes · P3 · new, open
An object in a text hangs from a character and an offset (`dx`, `dy`); `resize_object` in composes takes only `w` and
`h` (`Placement.frame` is empty for `IN_TEXT`), so a handle that moves the top left corner has to send `move_object`
and `resize_object`, which are two entries and two undo steps (creates sends both in one, `x`/`y` come with the size).
**Fix.** Give `IN_TEXT.frame` the offset (`dx:int? dy:int?`) as `move` has it, and let the client send one call.
**Acceptance.** A drag of a top left handle changes the history by one entry and one Undo takes it all back (`objects.cjs`, composes, any kind; the check in step 4 of the battery says one entry for the size).
Found while building D1228.

### UX-46 · Edit ▸ Select Next Object is not built in computes (and composes) · P3 · new, open
D1063 and D1222 decide that **Tab and Edit ▸ Select Next Object (Ctrl+Alt+Shift+B) reach an object without a pointer** in
composes and computes (`notes/rotation-ui-and-the-composes-object-layer.md`). In computes Tab belongs to the cells and the
only way is Ctrl+Alt+PageDown/PageUp, which has no menu entry and so no key in the key table; in composes the objects
take Tab (`tabindex`) but the menu entry does not exist either. **Fix.** Add `edit.select-next-object` to the composes and
computes manifests with the decided key and make the computes grid step through its objects with it.
**Acceptance.** A person who uses no pointer can select, move (arrows), turn (Rotate By…) and delete an object in computes
and composes (`objects.cjs`). Found while building D1230.

### UX-47 · Delete of a selected object or table has no menu entry and no key in the key table · P3 · new, open
In composes and computes, Delete on a selected object (and, in composes, a selected table) deletes it, and the context menu
shows the hint "Del" (`web/app/lib/object-menu.ts`, written by hand). The manifest has no entry for it, so the key is in
no key table (`keys.generated.ts`, `keyboard-shortcuts.md`), the desktop menus do not show it, and BITV ("every menu entry
has a key") cannot be checked for it. Creates has `edit.delete` (`KeyOwner.VIEW`, Delete).
**Fix.** Composes: `edit.delete` as in creates, acting on the selected object or table. Computes: Delete already clears
cells, so either a second entry with the same key that acts on what is selected (object, else cells), or the cell entry
is named *Clear Cells* and Delete *Delete Object* is a separate entry; the owner decides. The context menu takes its hint
from the manifest instead of a typed string.
**Acceptance.** Edit ▸ Delete (composes) / Edit ▸ Delete Object (computes) is in the web menu and both desktop menus,
Delete is in the generated key table, and selecting an object and pressing it removes the object in one history entry
(`objects.cjs`, step "delete"). Found while auditing rotation and key coverage 2026-11-19.

### UX-48 · The object clipboard copies pictures only · P3 · new, open
D1229 gives the three apps one object clipboard (`web/app/lib/object-clipboard.ts`) for pictures. A box or a shape has
paragraph content the server cannot copy yet, and a picture from another program cannot be pasted (no import from the
system clipboard). **Fix.** A `copy_object` / `paste_object` pair in the kernel for every kind of `OBJECT_KINDS`; the web
reads image data from the paste event. **Acceptance.** Copy a box, a shape and a rendered container in each app and paste:
same body, new id, one history entry; paste an image from another program: it arrives capped as D1229 says
(`objects.cjs`, a clipboard step per kind).

### UX-49 · A table has no width handle · P3 · new, open
D1224 lists "scale the width" among what a table does as an in-flow object; D1228 builds select, move and the menu, and
leaves the width to Table options…. **Fix.** One handle on the right edge of the table frame (`ObjectFrame.vue`) that sends
the width of the table options. **Acceptance.** Drag the handle: the width changes by one history entry, and the options
dialog shows the new value (`objects.cjs`, composes, table).

### UX-50 · Composes tables have no row and column headers · P3 · new, open
The table menu of the workbook has *Height / width…* and *Insert / delete ▸* for a row or a column; composes draws no header
for them. Not part of the object work (`notes/object-interaction-contract.md`, open point 2). **Acceptance.** A header
click selects the row or column and opens the menu of the workbook; the entries do what computes' do.

### UX-52 · A dropped object snaps to a cell border in computes · P3 · needs decision
The anchor of an object in computes is a cell (D1230): during the drag the frame follows the pointer, on release the object
goes to the nearer line at a cell border, so the position the person chose is lost. Stated as by design; entered because
the owner listed it as open. **Decision needed:** keep (and say so in the help), or let an object hold an offset inside its
cell as composes does (`dx`, `dy`), which XLSX and ODS can write (`xdr:from` offsets, `svg:x`).

### UX-53 · An object keeps its pixel size when rows or columns change · P3 · new, open
Insert, delete or resize rows and columns under a picture or a chart: the object keeps its width and height (E6.17,
D1230 "Not changed"), whereas Excel and Calc may move or scale it with the cells (`twoCellAnchor`, `table:end-cell-address`).
**Fix.** An object's *Move and size with cells* property, with the files' two modes mapped onto it. **Acceptance.** Per
mode, a row inserted above moves the object, a row resized inside it scales it or not, and the XLSX/ODS export says the same.

### CODE-68 · Computes cannot make a text box or a shape · P3 · new, open
The model can hold one on a sheet (a workbook from another app, a command from the AI) and the exports report it as `object`;
there is no Insert entry and no host support for writing in it from the sheet. **Fix.** Insert ▸ Text Box and ▸ Shape in the
computes manifest (the same entries as creates and composes), Edit text through D1232, XLSX `xdr:sp` and ODS `draw:custom-shape` export.
**Acceptance.** Insert a box and a shape in computes, write in them, export to XLSX and ODS and reimport: the same words; the loss report no longer says `object` for them.

### PROC-30 · The desktop clients were not run for this branch · P2 · new, open
Definition of done: all desktop clients work with the latest server and do not diverge from the web. For `object-interaction`
the Neutralino menus (`menu.composes.json`, `menu.computes.json`) were regenerated and the Linux manifest tests
pass; the Neutralino tests, the Windows and macOS clients and the GTK client's windows were not run. **Acceptance.**
The client tests of the three desktops pass, and a hand check on each of Format ▸ Rotate, Tools ▸ table commands and
Edit text in composes and computes is recorded in the implementation note.

## Method, this round

### CODE-74 · `export_content` is a third kind of export nobody asked for · P3 · new, open
`export_content` (a JSON object with `format: "claudia-export 1"`) predates D1270 and is not called by any window. It is
recorded like every export (`leaves="export"`), under a format name the panel does not know. Either remove it or make it
answer with the zip; removing it changes the network API (a minor version while the major is 0).

## Round of 2026-11-20 (tracker update, `main` at `f34365f`)

### UX-60 · "Moved an object" for a move to another paragraph · P3 · new, open
D1352's mock shows the history entry of a drag to another paragraph with the object's name and the paragraph's ("Moved
Picture 1 to Paragraph 3"). The build uses the generic label "Moved an object" for every move. Belongs with UX-22 and
CODE-31 (how the history speaks). Related assumption of the same branch: a selection someone holds on an object still
names the paragraph the object was in before the move. **Acceptance.** The entry names the object and, when it changes,
the paragraph, in the user's language.

## Round of 2026-11-22 (CI of `main` after merging `architecture-improvements`; the E6.31 mockups)

### UX-68 · A sheet or a slide cannot be deleted in computes · P2 · size 2 · new, open
**Found** while drawing the mockups of E6.31 (slides in computes): the tab strip (`web/app/components/FooterBar.vue`)
renames a tab on double-click and does nothing else, and no menu entry deletes a sheet or a chart tab. The model can
(`RemoveSheet`, which refuses to orphan a chart that reads the sheet) and so can the server (`remove_chart`), but no
client calls either. A person who added a sheet by mistake keeps it. Evidence: **read** (the web client, the GTK
manifest and the web menus searched for `removeSheet`, `remove_sheet`, `removeChart`, "Delete"). After E6.31 the same
holds for a slide, except that a slide goes by itself with its last object (owner, Q20 of the chart session).
**Acceptance:** a person deletes the sheet she is on (with a question first when it holds cells or objects, and one undo
step), and is told why when a chart still reads it. The menu entry and its key wait for the menu rework against
`notes/claudia-menus.xlsx` (owner, 2026-11-22).

## Round of 2026-11-22 (Penpot file of the Styles dialog and the Search & replace dialog, branch `penpot`)

### UX-64 · Dark mode: the sidebar is not readable enough · P2 · size 2 · needs decision
Seen on 2026-11-22 when the app was looked at in the dark scheme (composes, `prefers-color-scheme: dark`, History &
Chat / Help sidebar). The symptom was reported to the owner as "dark-mode sidebar bug, size 2" but not written down;
the session that saw it was compacted before this entry. A re-check on 2026-11-22 showed the sidebar in dark mode
without one clear defect (the inactive tab "Help" and the hint texts are the dimmest candidates; not measured).
**Needs the owner to say which part he saw** (or a contrast measurement of the sidebar in both schemes). Related: the
contrast report of 2026-11-06 (`--app-dark` as literal text, see `StyleMenu.vue`). **Acceptance.** Every text in the
sidebar has contrast 4.5:1 in both schemes, measured by a test over the computed colours.

### UX-65 · Search results overflow the panel in the find-only state · P3 · size 3 · new, open
**Measured** in the running app (composes, Ctrl+H, a word with two matches): in the find-only state (no replacement
open) the results list is wider than the panel body, so the "text" badge at the end of a result row is cut off at the
panel's edge. In the replace state the rows fit. **Acceptance.** In every state of the panel the right edge of every
result row, badge included, lies inside the panel (DOM-geometry test, English and German).

## Round of 2026-11-22 (step code for the cross-app spec; branch `e2e-guard`; CODE-17 fixed above)

### UX-69 · A viewer is not told that she can only look · P2 · size 2 · open
**Measured** with the new step code of `specs/objects/the-same-in-all-three-apps.feature` (all three apps, a server
of all apps, Chromium): for a viewer, Edit ▸ Image… and Insert ▸ Container ▸ … are greyed, the Rename links of
Format ▸ All Styles… are not shown, the controls of Format ▸ Colours… are off, and dragging, scaling, turning or deleting
an object does nothing; in none of these is she told "You can only look at this document." Only Delete on an object
of a sheet says it. What D1432 promises (nothing is sent, the document and the colleague's page stay as they were)
holds everywhere. **Fix.** Tell her once when she tries: a greyed entry, a gesture on an object, the dialogs.
**Test:** the viewer scenario of that file, `@pending:UX-69` (strict: the day it passes, the tag has to go).

## Round of 2026-11-22 (E6.31 step 2: slides in computes, branch `e6-31-slides-in-computes`)

### UX-71 · Text on a workbook's slide is tiny · P2 · size 2 · needs decision
**Found** in the screenshots of `web/e2e/computes-slides.cjs`: a text box on a slide in computes is drawn in the
workbook's Body text, 13 px for the cells of a sheet, which on a slide of 1600 × 900 units is a fortieth of its height
(creates' Body text is made for a slide). Evidence: **measured** (`computes-slides-1-the-slide.png`). **Decision
needed:** whether a workbook's slides get text styles of their own (as creates has), or the slide is drawn at another
scale. Until then a person makes the text larger with a style of her own.

## Reported while building the macOS installer (E8.5; branch `mac-installer`, 2026-11-25)

CODE-99, CODE-100 and UX-94 were fixed by parts 1 and 2 and moved to `bugtracker-fixed.md` (2026-11-26). Found in the
code review and the use-it run of part 2 (`implementation-notes/e8-5-shared-place.md`), logged at the owner's request:

### SEC-28 · On Windows anyone can make everyone's apps list her own server as "Shared on this computer" · P2 · size 1 · open
**Read** (the spec review of E8.5 part 2): the apps find the computer's service through
`%ProgramData%\Claudia\service.json` (D1622). By default every account of a Windows PC may create files and folders in
`%ProgramData%`, and the installer changes the rights only of the service's state folder. On a PC without the service
(or after it was removed), one person can write a `service.json` naming a claudia server of her own on 127.0.0.1;
every other person's apps then list it as "Shared on this computer", and they sign in there with their own passwords.
macOS is not affected: `/Library/Application Support` is writable by root only. D1622 refused to find the service by
probing 8765 for the same reason. **Proposed fix:** on Windows, the installer writes the service's address and state
folder to `HKLM\Software\Claudia\Service` (writable by administrators only) and the apps read it there; or the apps
trust the file only when its owner is `Administrators` or `SYSTEM`. Either changes D1622 for Windows: a new decision.
**Acceptance:** a test where a `service.json` written by an ordinary account is not listed.

### UX-95 · With User Account Control, an administrator is told to ask an administrator · P3 · size 2 · open
**Read** (D1624, known limit): the Windows installer opens the service's state folder, with its setup code, only to
`Administrators`, `SYSTEM` and the service. With User Account Control on, an administrator's apps run without the rights
of the `Administrators` group, so they cannot read the code and her setup page says "Only an administrator of this
computer can name this server's first administrator. Ask one." She can read
`%ProgramData%\Claudia\state\admin\setup-code` in Explorer (which asks for her consent) and type it. macOS has no such
split. **Proposed fix:** the installer also gives read access to the account that ran it (`{username}`); or the page
names where an administrator finds the code. **Acceptance:** CI's Windows install check reads the code as the installing
account without elevation.

### UX-96 · A page reloaded after its server restarted gets the old setup code · P3 · size 3 · open
**Read** (the spec review of E8.5 part 2): the shell reads the setup code when it shows a server (`Core.show`), and a
reloaded page gets the code kept from then. If the server started again meanwhile (a new code), the page sends the old
one, the server refuses it, and the code field appears with the usual hint. The same holds for her own server since
D1373. **Proposed fix:** the core reads the code anew at every hello of the page (the bridge asks the core instead of
keeping it). **Acceptance:** a core test where the code changes between two hellos.

## Found after batch 3 of the bug eater (2026-11-25)

## Found in batch 4 of the bug eater (2026-11-25)

Logged by the owner's word of 2026-11-25. "Helper" means a helper of batch 4 found it while fixing CODE-66, CODE-70 or
PROC-37; the evidence label says how far it was checked.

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

### UX-92 · History & Chat says "undo" and "redo" in English · P3 · size 3 · open
**Read:** `SidePanel.vue` shows `{{ row.entry.origin }} ·` before an undone or redone step, the raw `undo` or `redo`;
the "History of the original" (D2005) copies the same words into its lines on the server. Close to CODE-31 (the
summaries are English too), but these two words are the web's own. **Acceptance:** with German chosen, the panel says
"Rückgängig ·" / "Wiederholt ·" (or the agreed words); the note of an imported export keeps the origin apart from the
words, so the reader's language says it.

### CODE-101 · A pptx placeholder's inherited size and alignment are lost silently · P3 · size 2 · open
**Read** while fixing CODE-45 (and seen in the browser: the title of a "Title and Content" slide comes in at the size of
body text, left aligned). A placeholder takes its size and alignment from its layout and master (a title's 44 pt,
centred); the import reads only the bullet (CODE-45) and the font (`_pptx_fonts`), and `pptx_import_losses` reports
nothing (CODE-45's acceptance). An explicit size on a run is a `look` loss; an inherited one is not seen at all.
**Acceptance:** the title of the default "Title and Content" slide comes in centred and at its size, or the import says
that its size is not kept.

### CODE-102 · A pptx box with several bulleted paragraphs has one bullet · P3 · size 2 · open
**Measured** in the browser (batch 4): a body placeholder with "First point" and "Second point" shows a bullet before
the first only. The model holds one paragraph per box, with one list item, and the import joins the paragraphs with
line breaks; it reads the bullet of the first paragraph only. Text boxes always did so; CODE-45 makes it common, as
every body placeholder is bulleted. Nothing reports it. **Acceptance:** a box of three bulleted paragraphs comes in
with three bullets, or the import says that the bullets after the first are not kept.

### CODE-103 · ods: a chart in a cell moved and described in one export is written anew · P3 · size 3 · open
**Read** by a helper (CODE-66), not reproduced: in `ods_chart_patch`, a chart frame anchored in a cell that is both
moved and given a description since the import gets two edits of the same element; the patch raises `UnsupportedEdit`
and the export falls back to a fresh file (`not-patched`), losing what the kept file had beyond the model.
**Acceptance:** that export patches the kept file, with the chart at its new place and with its description.

### CODE-104 · Pictures of a file LibreOffice wrote are not read in · P3 · size 3 · open
**Measured** by a helper (CODE-66) with LibreOffice: an xlsx that LibreOffice wrote from one of our files comes in
without any of its pictures; such an ods loses the turned ones. Files we write, fresh or patched, are read back with
their pictures. The cause was not found. **Acceptance:** a picture (and a turned one) of an xlsx and an ods that
LibreOffice saved comes in at its place.
**Re-measured** (triage of 2026-11-25, LibreOffice 24.2): our own fresh xlsx and ods, with a turned picture, survive
LibreOffice in all four directions. What fails is an ods we patched, saved by LibreOffice as xlsx: 0 of 2 pictures.
Cause: `xlsx_pictures.py` takes a `twoCellAnchor`'s size from its cells (36×20), `keeps_proportions`
(`file_pictures.py`) rejects that against the 40×20 picture, and the anchor's own `a:xfrm/a:ext` is not read. The turned
ods case was not reproduced. **First test:** a `twoCellAnchor editAs="absolute"` whose cells differ from its `a:ext`
comes in at its size.

### CODE-105 · docx: a paragraph mark's run properties count as a loss · P3 · size 3 · open
**Measured** by a helper (CODE-47 analysis): a docx paragraph whose mark has run properties of its own (`w:pPr/w:rPr`,
which Word writes for nearly every paragraph) is counted as a `formatting` loss, though the properties of the mark are
not visible in the text. So the import over-counts what it leaves out. **Acceptance:** a docx whose only run properties
are those of paragraph marks reports no `formatting` loss.

## Found by the menu audit (2026-11-25; branch `menus`)
## Found in the architecture review of 2026-11-25

Logged by the owner's word of 2026-11-25 (`/tmp` report "Architecture review · claudia", candidates 1, 3 and 6, and the
triage that went with it). SEC-25 was widened by the same triage. CODE-109 and PERF-15 were logged on `batch-5` as
CODE-106 and PERF-14, numbers the `test-quality` branch had taken meanwhile; renumbered 2026-11-26.

## Found in batch 5 of the bug eater (2026-11-26)

Logged by the owner's word of 2026-11-26. Found while fixing SEC-25 and SEC-27 and in the code review of batch 5
(`implementation-notes/bug-eater-batch-5.md`, where they were proposed as SEC-28, CODE-108 and PROC-67: numbers other
branches had taken meanwhile).

### CODE-110 · The desktop shells cut a long path without a word · P3 · size 3 · open
**Read** by the helper of batch 5 (SEC-27): the GTK shell's `file_result` and the Neutralino core's `fileResult` cut a
path to 4096 characters, so a picture whose path is longer would be kept with a wrong path ("Don't save the path"
unticked, D2009). **Acceptance:** a path the shell cannot pass whole is not passed (the dialog then offers no path), or
the limit is the contract's and refused with a word.

### PROC-70 · The Linux client's tests do not load in the uv environment · P3 · size 3 · open
**Measured** by the helper of batch 5: `uv run pytest clients/linux/tests` stops at collecting `test_contract.py`
because `jsonschema` is not in the uv environment; the Linux README says to run the tests with the system `python3`,
which has it. CI runs them its own way. **Acceptance:** one documented command runs all of the Linux client's tests
that need no display, in the uv environment, or the README and `check_debt.py` say the same one.

### SEC-31 · A viewer's export of a kept file carries that file's own who and when · P3 · needs decision
**Read** in the spec review of batch 5: when a document's imported file was kept, `export_office` patches that file.
`apply_edits_to_docx` and `apply_edits_to_xlsx` get no document info, so the kept `docProps/core.xml` (creator, created,
lastModifiedBy, modified) passes through; for odt, `update_meta` with an empty info keeps `initial-creator`,
`creation-date`, `dc:creator` and `dc:date`; the file's own tracked changes keep their authors and dates. This is the
original file's metadata, not Claudia's history, so SEC-26 (D2008) does not cover it. **Decision** (owner): does a
viewer's export of a kept file keep the original's own who and when, or say none of it, as for a document made here?

## Found while fixing UX-104 (2026-12-01; branch `ux-104-end-of-text`)

### UX-107 · An empty container is lost on export · P3 · size 3 · open
**Measured** (Chromium, the real server): a LaTeX container inserted and left empty, then File ▸ Manage ▸ Export… as
odt and as docx; each file, opened as a new document, has the words and no object. Not read further: whether the
export leaves it out on purpose (nothing drawn yet) and whether the export's report of losses says so. **Acceptance:**
the two `@pending:UX-107` rows of "A text that ends with a <kind> still ends with it after saving as <format> …"
(`invariants/objects-in-composes.feature`) pass, or the owner decides that an empty container is left out and the file's
report says so.

## Found while charting E17 Writing tools (2026-12-01; branch `e17-wayfinder`)

Found by the research tickets of the E17 map (`notes/e17-wayfinder/`), from reading the code; nothing was run.

### CODE-145 · docx: editing a paragraph of a kept file drops its language and no-check marks · P2 · size 2 · open
**Read:** when a kept docx is patched (D217, D456), an edited paragraph goes through `_clear_runs`
(`claudia_composes_io/docx.py:311, 332`), which removes every text run with its `w:rPr`; the words are written back
without them. A run's `w:lang` (an English quotation in a German text) and `w:noProof` (names, code or citations the
author silenced) are lost, and the export's report of losses does not say so. The odt path changes only the characters
that differ and keeps its spans. **Acceptance:** a kept docx whose paragraph has an English run and a `w:noProof` run,
one other word of it edited and the file exported, still has both runs' `w:lang` and `w:noProof`; or, where a run
cannot be kept, the report of losses names it.

### CODE-146 · docx: a fresh file claims English and Arabic and a finished spell check · P3 · size 3 · open
**Read:** `write_language` (`claudia_composes_io/_docx_setup.py:168`) sets only `w:lang w:val`; a file written fresh
keeps python-docx's template values `w:eastAsia="en-US" w:bidi="ar-SA"`, `w:themeFontLang` en-US/ja-JP and
`w:proofState spelling="clean" grammar="clean"`, so Word is told the East Asian and complex-script language whatever
the document says, and that spelling was already checked. **Acceptance:** a docx exported from a document in German
states no East Asian or complex-script language Claudia did not set, and no proofing state.

### CODE-147 · docx and odt: a changed style loses its language on export · P3 · size 3 · open
**Read:** in a kept docx a changed style is cleared whole (`_clear` in `claudia_composes_io/_docx_styles.py:160`
drops the style's `w:rPr`), in a kept odt the whole `style:style` is replaced (`odt.py`, around line 1330); either way
a language the style stated in the original file is gone. **Acceptance:** a kept docx and odt whose "Quote" style is
English, the style's size changed and the file exported, still say the style is English.

### UX-112 · Esc that closes a dialog on the slide also reaches the slide · P3 · size 3 · open
**Measured** 2026-12-01 while building E10.34 step 4 (branch `e10-1-order-and-groups`): with a group selected,
Ctrl+Alt+D opens Name & describe…; Esc closes it, and the group is no longer selected; inside a group the same Esc also
leaves the group. The dialog is rendered inside the slide's element (`SlideCanvas.vue`), so the native `<dialog>`'s Esc
bubbles to the slide's `onKey`, whose guard `closest('[role=dialog]')` matches only an explicit role, not a `<dialog>`
element. `SheetGrid.vue` has the same guard. Also on `main`. **Acceptance:** a scenario: Esc in a dialog opened on the
slide (and on the grid) closes the dialog and keeps the selection and the place inside a group.
**Creates, 2026-12-04** (merge of `main` into `e10-4-templates-and-layouts`): the slide's key handler asks
`keysAreTheirs` (UX-78, D1541), which sees a native `<dialog>`, so Esc in Name & describe… on a slide no longer reaches
the slide; `test_groups.py`'s paste scenario, which leaned on the old behaviour, was changed. `SheetGrid.vue` still has
the old guard, and no scenario for Esc is written yet: open until both are done.

## Found while working the E17 map (2026-12-02; branch `e17-wayfinder`)

### PROC-78 · Literal colours in web components bypass the tokens · P3 · size 3 · open
**Read:** besides `web/app/assets/tokens.css`, 21 components carry literal `#rrggbb` colours (BackChip, DocDetails,
PaletteDialog, PivotPanel, PresentShow, RedactionDialog, SidePanel, StyleColorPicker, StyleMenu, TextObjectLayer,
Workspace, AppIcon, DeleteStyleDialog, DocumentFrame, PivotSqlDialog, PrintPreview, SlideNotes, StyleCssEditor,
TableDialog, TextEditor, ToggleSwitch). Some are deliberate (the app icons' brand colours, the palette's own default
swatches); the others cannot follow the dark scheme (UX-05) or the server's theme file agreed in the E17 map (How
glosses look in composes). **Acceptance:** every interface colour outside the deliberate cases comes from a token; a
test lists the files allowed to hold literal colours and fails on any other.

## Found while building E6.33 (2026-12-04; branches `e6-33-move-to-sheet-build`, `e6-33-channels-build`)

Found by the builds of slices D and A of #606; logged at the owner's word of 2026-12-04.

### UX-121 · A refused undo is said in English to every reader · P3 · size 3 · open
**Read** 2026-12-04: when an undo or redo would overwrite a colleague's later work, `Document.undo` (`claudia_core/
document.py`) raises `UndoConflict` with an English sentence made there ("… changed this after you (…). Undoing “…”
would overwrite their work.", and "“…” can no longer be undone: …"); the server passes it on as it is
(`protocol.py`), so a German reader gets it in English, in all three apps. The inner reason of a refused command has a
German text; the sentence around it has none, and the step's label inside it is the English one. **Acceptance:** both
sentences, with the step's label and the colleague's name, are in the reader's language, in English and German, for an
undo and a redo.

### UX-122 · On a slide, a press on a chart's margin goes through to the slide · P3 · size 3 · open
**Read** 2026-12-04 (found by the build of slice D): `SlideCanvas.vue` gives `.chart`, the drawn figure, `pointer-events:
none`; the object's own box carries the class `chart` too, and since that rule comes after `.obj`, it applies to the box
as well. A press on a chart's margin, where the figure draws nothing, reaches what lies under it: the slide, or an
object behind. On a sheet a chart is taken. **Acceptance:** a press anywhere in a chart's frame on a slide selects the
chart, also on its margin and over an object behind it; the figure itself still takes no presses.

### UX-123 · Move to Sheet can leave part of a chart outside the sheet as shown · P3 · size 3 · needs decision
**Read** 2026-12-04 (built literally after D1868, question 4 and 5 of slice D): a chart moved to a sheet goes beside its
source, else below it, wherever all of it can be seen; when neither fits it goes over the source's first cell, and a
second chart at that cell steps one row down and one column right, stopping at the edge of the sheet as shown
(`chart_places.py`). Near the last rows or columns shown, for a source in the last rows or a chart at ZV6, part of the
chart then lies outside the sheet as shown. **Proposed:** pull it in, left and up, so that all of it shows, even where
it covers cells. **Acceptance** (once decided): after Move to Sheet, a chart lies within the sheet as shown, for a
source in the last rows, in the last columns, and for a second chart at the same cell.
## Found while fixing batch 7 (2026-12-04; branch `batch-7`)

### CODE-159 · An lxml reader error comes back from the pool as a `TypeError` · P3 · size 3 · open
**Measured** (2026-12-04, while fixing SEC-19): a reader that raises lxml's `XMLSyntaxError` in a worker cannot send it
back, because its `error_log` (`lxml.etree._ListErrorLog`) cannot be pickled; the pool raises
`TypeError: cannot pickle 'lxml.etree._ListErrorLog' object` instead. The person reads "… cannot be read" either way;
the log names the wrong error. **Acceptance (first test):** a docx with broken XML imported through the pool logs the
reader's error (its type and message), and the person reads that the file cannot be read.

### CODE-160 · The export's comment date and the test's "today" disagree after midnight · P3 · needs decision
**Measured** (2026-12-04, 00:30 CET): `test_names.py::test_export_offers_a_paragraphs_description_as_a_comment_d1318`
failed with `('docx', 'ann', '2026-12-03')`: the comment in the file carries the UTC day, the test takes the local day
before and after the export (`date.today()`), so between local midnight and midnight UTC they differ; it passed again
after 01:00. **Decision:** is a comment dated by the server's UTC day (then the test takes the UTC day), or by the
person's day (then the export is wrong for a person east of UTC)? **Acceptance:** the test passes at any hour, with the
clock set to just after local midnight.

## Found in the report on which spec scenarios run in CI (2026-12-04, `main` at `f4b7162`)

Measured: the spec suite run without a browser, through its own hooks, against the totals of CI run 47226117898 (they
match). The report is the owner's doc "E2E spec scenarios: what runs in CI and what does not".

### PROC-79 · A green CI run does not show what it skipped · P3 · size 3 · in progress
**Measured:** CI's log of a green end-to-end job ends in "ok … 471 passed, 359 skipped" and "(some tests were skipped:
see its log)"; the log is uploaded only when the job fails. The specs README says the list of skips "is shown in every
run". The specs run (`./run-e2e.sh specs`) did not even ask pytest for the skips (`-rs`). **Escaped:** test passed but
wrong: `test_on_a_computer_a_run_that_only_skipped_is_not_a_failure` checked the outcome, not what the person sees.
**Fix** on `proc-79-80-e2e-reporting` (D2019): after a pytest run that passed, the runner shows every reason it skipped
for, with how many, most first; the specs run uses the same pytest options as the regression run.
**Test:** `tests/test_run_e2e.py::test_a_green_run_shows_what_it_skipped_and_why`.

### PROC-80 · Most @core scenarios never ran in Firefox · P2 · size 2 · in progress
**Measured:** the Firefox job takes the scenarios tagged `@firefox` only: 187 of 430 `@core` ones (and 46 `@extended`).
Whole files never ran there: document-file, server, objects/names, objects/the-same-in-all-three-apps,
desktop/shared-place. The specs README asks for every `@core` scenario in Firefox; `notes/e2e-rework-plan.md` (O6) had
put them in a nightly run that was never built. **Escaped:** spec gap: nothing checked the README's rule.
**Fix** on `proc-79-80-e2e-reporting` (D2020, the owner's choice of 2026-12-04): in Firefox every `@core` scenario runs,
and `@firefox` adds an `@extended` one; the Firefox job gets poppler and 60 minutes. **Test:**
`tests/test_specs_in_firefox.py`. Which `@core` scenarios fail in Firefox is shown by the branch's CI (Firefox cannot be
downloaded in this workspace).

## Found in batch 8 of the bug eater (2026-12-04; branch `batch-8`)

### PROC-81 · The memory-cap test failed once under the full server suite · P2 · size 2 · open
**Seen** (2026-12-04, batch 8): `test_server_memory_cap.py::test_a_task_that_needs_too_much_is_stopped_and_the_worker_then_has_its_memory_back`
failed in one of two full runs of the server suite on a 2-core machine: the worker capped at 64 MiB died
(`BrokenProcessPool`) instead of raising `TooMuchMemory`. Run alone it passed twice; batch 8 does not touch the pool or
the cap. A flaky test (coding standards §2: fixed or deleted within a week). **Acceptance:** the test passes 20 times in a
row under the full suite on a 2-core machine, or the cap leaves the worker room to raise.

### PERF-22 · Typing in a very long text is slow in the web app · P3 · size 2 · open
**Seen** (2026-12-04, the delivery run of batch 8): in a text of 40,000 short paragraphs imported from Word, "Checked "
typed in the first paragraph reached the history as two steps 30 s apart. The model's cost of a keystroke is the same on
`main` before and after batch 8 (45 and 50 ms), so the time goes elsewhere: the server's answer (settling, names,
events) or the client. Not measured further. **Acceptance (first test):** a keystroke in a 40,000-paragraph text is
answered within the typing budget, measured through the server and in the web app.

### PERF-23 · Many named bookmarks make an import quadratic · P3 · size 3 · open
**Read** (2026-12-04, batch 8): `name_paragraphs` calls `distinct_name(name, taken)` for each bookmark that gives a
name, and `distinct_name` builds the set of `name_key`s of all names taken so far on every call. **Acceptance:** importing
a file of twice as many named paragraphs is at most about twice the work (`work_of`).

### PERF-24 · Reading an import's fonts opens the file once more · P3 · size 3 · open
**Measured** (2026-12-04, batch 8, counting openings): `OfficeFormat.read` gives the model and the losses from one
reading (D2021), and then `fonts_in` checks and reads the docx or odt package again. **Acceptance:** `DOCX.read` and
`ODT.read` open the package once (the guard of `tests/test_import_reads_once_performance.py` without the fonts' share).

### PERF-25 · Copying a document reads its kept original on the event loop · P3 · size 3 · open
**Read** (2026-12-04, batch 8): `imported.original_may_go` calls `ctx.original()` on the event loop, which reads and
decrypts the original from the document file, as `export_job` did before D2022. **Acceptance:** as PERF-17's, for a copy.

### PROC-82 · Two coverage floors lag behind · P3 · size 3 · open
**Measured** (2026-12-04, the gate of batch 8): `check_coverage.py --ratchet` would raise claudia-render from 92 to 96
and claudia-test-documents from 89 to 94. **Acceptance:** the floors are raised in a patch of their own.

## Found in batch 9 of the bug eater (2026-12-04; branch `batch-9`)

### CODE-163 · pptx: a field in a kept box is written as plain words · P3 · size 3 · open
**Read** (the spec review of batch 9): a field (`a:fld`: a slide number, a date) is read as the words it shows; when
the words of its box change, the patch writes them again as runs (`_pptx_words.write_words`, and before CODE-134
`text_frame.text`), so the field is gone: the number no longer follows the slide, and the export's report does not say
so. **Acceptance (first test):** a kept pptx box "Slide ‹field 3›" whose first word is changed still holds the field,
with its type and its id, after the patched export.

### CODE-164 · odt: a heading's own style is dropped without a loss · P3 · size 3 · open
**Read** (the spec review of batch 9): `_own_style` (`claudia_composes_io/odt.py`) returns no style for a `text:h`
whose style resolves to none of the text's, so the heading comes in as the text's heading of its outline level and its
style, with its font, is gone; `_losses_of` reports nothing for it. **Acceptance (first test):** an
odt heading of level 2 in a common style "Chapter heading" (Garamond, no outline level) imports with a style named
"Chapter heading", based on Heading 2, with the font Garamond, the paragraph a heading of level 2 and no `style` loss.

### CODE-165 · odt: a style name that does not round-trip gets a second style · P3 · size 3 · open
**Read** (batch 9): a style of the file comes in under its decoded name; the patch names a style of the text by
encoding that name again, so `P_Custom` (no `_5f_` escape, as LibreOffice would write it) becomes `P_5f_Custom` and an
edited paragraph in it is written with a new style of that name. **Acceptance (first test):** a kept odt with a
paragraph in the common style `P_Custom`, its words changed and the file patched, has the paragraph in `P_Custom` and
no other new paragraph style.

## Reported in Taiga, 2026-12-04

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

## Reported in Taiga, 2026-12-07

### PROC-90 · The gate's browser step was skipped on every machine: spylls installs a package named "tests" into site-packages, which hid tests/e2e · P2 · in progress (ready for test)
#### The gate's "e2e greeting" step never ran · P2 · fixed on qa-round-2026-12
**Measured:** `check_debt.py` asked `from tests.e2e.test_greeting import SKIP`; since spylls 0.1.7 (E17 language
packages) ships a top-level `tests` package, that import found site-packages' `tests`, and the step was skipped
everywhere with "the browser test cannot load (No module named 'tests.e2e')" — on CI too, where the skip is allowed, so
nobody noticed. It also ran all of `tests/e2e` (the specs, 45 minutes) rather than the two quick tests its docstring
names.

**Fix:** the module is loaded from its file (`_module_of`), and the step runs `test_greeting.py` and
`test_computes_grid.py`. Tests in `tests/test_check_debt.py`.

**Follow-up worth considering:** add `tests/__init__.py`-free imports elsewhere? `grep -rn "from tests\." scripts` finds
no other.

### CODE-173 · Undoing an inserted table, an added slide or an added sheet took a colleague's work with it (E1.4: an undo never destroys a colleague's work) · P2 · in progress (ready for test)
#### Undo of a new table, slide or sheet deleted a colleague's work · P2 · fixed on qa-round-2026-12
**Measured** (kernel tests, failing before the fix): Ann inserts a table, Ben types into a box, Ann presses Ctrl+Z: the
table and Ben's words were gone (`ForgetTable` kept `TableCommand`'s default `overwrites()`, nothing). Ann adds a slide,
Ben gives it notes, a time or a description: Ann's undo removed it (`RemoveSlide.shifted_by` refused only after
`AddObject`). Ann adds a sheet, Ben types into it: Ann's undo removed it (`computes.RemoveSheet` had no `shifted_by`).

**Fix:** `ForgetTable.overwrites()` is every box; `RemoveSlide` refuses after anything about the slide (`slide` field,
rename, describe, an object on it); `RemoveSheet` likewise (its cells, looks, lines, print setup, a structural edit, an
object, rename or describe; the engine's `ApplyCalculated` is nobody's work). Tests: `test_text_tables.py`,
`test_notes_and_times.py`, `test_computes.py`.

**Not done:** computes' own `RemoveSlide`/`TakeBackSlide` (E6.31 slides) were not checked the same way.

### SEC-39 · Four readers parsed a file's XML with lxml's default parser, against SEC-15's rule (pptx presProps on every import, xlsx worksheet parts on export) · P3 · in progress (ready for test)
#### SEC-15's rule broken again: four default-parser reads · P3 · fixed on qa-round-2026-12
**Read and measured:** `pptx_setup.py:71/90` (`presProps.xml`, read on every pptx import) and `xlsx_names.py:247/267`
(kept worksheet parts, on export) used `etree.fromstring` without a parser. lxml 6.0 / libxml2 2.14 already refuse
external entities and cap amplification, so the effect is defence in depth, not an open hole.

Also measured: `parse_xml`'s docstring promised entities are "never expanded"; libxml2 always puts an internal entity's
text into an attribute value. Its amplification limit still refuses a billion laughs. The docstring now says so.

**Fix:** the four calls use `claudia_opc_io.parse_xml`. `tests/test_xml_read_safely.py` reads the sources of every
`*-io` package and fails on a parser-less `etree.fromstring` whose argument is not XML our own code built, so the rule
is now checked, not only written down. `test_pptx_setup_edges.py` sends an external entity and a billion laughs through
`read_print_setup`.

### SEC-40 · Anyone can find out whether a document of a given name exists, even with the list of documents switched off: hello with an upload says "is here already" before credentials, and POST /api/uploads answers exists and same_document · P2 · new, open
#### Document existence leaks with listing off · P2 · open (read)
**Read:** `app.py:534` `_hello` calls `_read_upload` before `_admit` (:539); `_read_upload` (:447) raises `bad_request`
"<id> is here already" for an existing id. That refusal is a `HubError`, so `login_throttle.failed` is not called, and
`uploads.peek` does not spend the token: one small upload allows unthrottled guessing. `POST /api/uploads` (:1011–1014)
returns `exists` and `same_document` for a `.claudia` file whatever `list_documents` says, while `/api/docs/lookup` is
gated on it. This undoes SEC-04's intent for a server that switches listing off.

**Fix:** in `_hello`, `_admit` before `_read_upload` (existence is checked again under `_creating`); or answer the
generic `unauthorized` and count a failure. Pass `list_documents` into the upload routes and leave out
`exists`/`same_document` when it is off.

**Acceptance:** with `list_documents=False`, a hello with an upload for an existing and for a missing name gets the same
refusal, and each counts against the throttle; the upload answer has neither key.

### SEC-41 · The Linux client takes a native message from any frame of a server's page: it checks the main view's address, not the sender's frame · P3 · new, open
#### Linux shell: messages from sub-frames accepted · P3 · open (read; unsure whether WebKitGTK exposes the handler to sub-frames)
**Read:** `clients/linux/src/claudia_shell_gtk/webpage.py:165-169` checks `self._view.get_uri()`, not the frame that
posted the message; the handler is in the main world (:84). A cross-origin iframe in a server's page could call
`window.webkit.messageHandlers.claudia.postMessage`. Mitigated today by our CSP `frame-src 'self' blob:`
(`security_headers.py:131`), but the client connects to any server a person adds, whose CSP is not ours.

**Fix:** accept only messages from the main frame (WebKitGTK 6: check the frame of the
`ScriptMessageReply`/`script-message-with-reply-received`), or inject the entry point as a `TOP_FRAME` user script.

**Acceptance:** a client test (GTK, under xvfb) with a page holding a cross-origin iframe that posts: the shell ignores
it.

### PERF-26 · A heavy formula that always overruns its 30 s is sent again on every later change to the document, and holds the document's turn and a server token each time · P3 · new, open
#### Timed-out heavy formulas fill the worker pool · P1 · open (read; to be measured first)
**Read:** `heavy_dispatch.py:122-131` waits with `asyncio.wait_for(workers.submit(...), 30)`. A `ProcessPoolExecutor`
cannot stop a job that has started, so the process keeps computing, while the `finally` lowers `_waiting` and
`max_waiting` no longer counts it. `discard_heavy` puts the key into `forced`; the next settle defers it again and
`_on_event` sends it again (`calc.py:807-816`). One formula of more than 30 s thus occupies every worker in turn;
exports (`office_export.py:167`) and imports (`app.py:450`) then queue with no timeout of their own.

**Fix:** keep the slot counted until the concurrent future really ends (`add_done_callback` lowers `_waiting`); mark the
key as given up (`#TIMEOUT` as its value) instead of forcing it again; optionally recycle the worker that overran
(shutdown with `cancel_futures`, then `_discard`). E3.15 (one process per document) may replace this path: decide
whether to fix it here or there.

**Acceptance:** a test with a stand-in heavy function that sleeps past a short deadline: it is sent once, the cell shows
the timeout, and an export submitted meanwhile finishes.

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

### PERF-30 · A language package is read on first use under a lock, for seconds, and a passing OSError is kept for ever: the first writing-tools method called from the loop will stall the server · P3 · new, open
#### Language packages: lazy blocking read · P3 · open (read; latent)
**Read:** `claudia-language/src/claudia_language/_later.py:28-38`: the first `is_right`, `senses` or `zipf` reads
hundreds of MB while holding a lock; any other thread asking meanwhile waits. A temporary `OSError` is stored and raised
for every later call. Today no server method calls them (`languages.py` only lists packages), so nothing stalls yet.

**Fix:** before E17.2–E17.5 call them: an `async` facade in the language service that runs them in `asyncio.to_thread`
(or warms them in a thread after start); store only `PackageError`, let an `OSError` be tried again.

**Acceptance:** a test in which the first read raises `OSError` and the second succeeds; and a server test that another
document answers within 50 ms while a package is read.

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

### UX-143 · Tag suggestions in Name & Describe can only be picked with the mouse: no arrow keys, Tab hides the list, no combobox role · P3 · new, open
#### Tag suggestions mouse-only · P3 · open (read)
**Read:** `DetailsFields.vue:52-60, 108-114`: `onKey` handles no arrows; Tab blurs the field, which hides the list; the
field has no `combobox` role, `aria-expanded` or `aria-controls` (WCAG 2.1.1, 4.1.2).

**Fix:** the combobox pattern with `aria-activedescendant`; ArrowDown/Up move, Enter picks, Esc closes.

**Acceptance:** a vitest: type "fi", ArrowDown, Enter adds the first suggestion.

### CODE-174 · The web app's coverage thresholds are global, so modules with no test hide behind well-tested ones: slide-host, use-draggable (every Modal), text-style-host, use-search, font-faces, switch-session · P3 · new, open
#### Web coverage: no per-file floor · P3 · open (read)
**Read:** `web/vitest.config.ts` holds app/lib to 90/87/86/91 overall. No test file names `lib/slide-host.ts` (247
lines), `lib/use-draggable.ts` (76; used by every Modal and floating panel), `lib/text-style-host.ts`,
`lib/use-search.ts`, `lib/font-faces.ts`, `lib/switch-session.ts` (some may be reached indirectly).

**Fix:** tests for `slide-host` and `use-draggable` (including listener teardown); then turn on vitest's `perFile`
thresholds at a floor the files reach today (ratchet, as `check_coverage.py` does for the Python packages).

**Acceptance:** `npm run coverage` fails when a file in app/lib drops below its floor.

### CODE-175 · A Word file's paragraph formatting of its own (centred, indented, spacing, right to left) is dropped on import without a loss being reported · P2 · new, open
#### docx: paragraph properties lost silently · P2 · open (read)
**Read:** `claudia-composes-io/src/claudia_composes_io/docx.py:637-684` counts only run-level `w:rPr` as formatting. A
paragraph's own `w:jc`, `w:ind`, `w:spacing` and `w:bidi` are dropped and no loss is said. odt automatic paragraph
styles likely behave the same (not checked).

**Fix:** count `w:pPr` children other than `pStyle`, `numPr` and `rPr` as a loss ("paragraph formatting"), and the same
for odt; or, better where the model has a place, carry alignment and indent over.

**Acceptance:** a `test_docx_losses.py` case with one centred, one indented paragraph: a loss is reported (or they come
back centred and indented).

### UX-144 · Rows past 10,000 and columns past ZZ of an imported workbook are calculated but can never be seen, reached or edited, and nobody is told · P2 · new, open
#### Grid limits hide data silently · P2 · open (read)
**Read:** `claudia-computes/src/claudia_computes/limits.py:8-9` and `web/app/lib/cells.ts:107` cap the grid at 10,000
rows and ZZ. An xlsx of 50,000 rows calculates every row, but rows beyond 10,000 cannot be shown, scrolled to or edited;
there is no import loss and no notice.

**Fix (decide):** either raise the limits to what the grid can draw virtually, or say it: an import loss "rows
10,001–50,000 are kept and calculated but not shown" and let Go To reach them.

**Acceptance:** import a sheet of 10,001 rows: the person is told, in the import notice.

### CODE-176 · A sheet's print setup (orientation, scale, repeated rows, gridlines) is never written to xlsx or ods, and the export does not say so · P2 · new, open
#### computes: print setup not exported, not reported · P2 · open (read)
**Read:** `SheetPrintSetup` (D1004) has no reader or writer in claudia-computes-io, and `_unwritten.py:25` has no
`sheet_print` facet, so an export says nothing about it. creates does report its print setup
(`claudia-creates-io/.../_unwritten.py:45`).

**Fix:** write xlsx `pageSetup`/`printOptions`/print titles and ods page layout; until then, a `sheet_print` facet that
reports the loss.

**Acceptance:** an export round trip in which a landscape, 80 %, row-1-repeated setup comes back (or is reported).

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

### CODE-178 · Removing a sheet may leave its pivot's definition behind: the PIVOT() cell and the names go, the entry in model.pivots stays and keeps its name taken · P3 · new, open
#### Pivot left behind by a removed sheet · P3 · open (read; to confirm)
**Read:** `claudia-computes/src/claudia_computes/model.py:1466` (`drop_sheet`) removes the `PIVOT()` cell and the names
on the sheet, but not the entry in `model.pivots`; it is then shown nowhere and blocks its name. Undo of the removal
must bring it back.

**Fix:** `drop_sheet` returns the pivots it drops as part of the restore; undo puts them back.

**Acceptance:** add a pivot on Sheet2, remove Sheet2: `model.pivots` has none and the name is free; undo: the pivot is
back.

### PROC-91 · 279 bound browser scenarios are "not automated yet": composes 92 of 159 (tables 87 of 112, E9.32 is done), creates 50 of 159 (templates 21 of 27), the AI specs ~60; E9.30 Cross-Reference has no browser test at all · P2 · new, open
#### Spec scenarios not automated · P2 · open (measured statically)
**Measured** (pytest-bdd step definitions matched against every feature step; an outline row counted once): composes
92/159 not automated, worst `composes/tables.feature` 87/112 — including the `@core @two-users` block (locked box, rows
not removed from under somebody, "Undo is my own") although E9.32 is done; computes 31/210 (plus 185 checked by tagged
unit tests), worst `computes/slides.feature` 19/29; creates 50/159, worst `templates.feature` 21/27,
`layout-editor.feature` 13/35, `groups.feature` 8/36; platform 106, worst `server/claude-as-ai-provider.feature` 26/34,
`claude-answers.feature` 22/30, `document-file/ai-consent.feature` 15/30. The steps blocking most: "I have inserted a
table of 2 columns and 2 rows" (10), "the header is …" (9), "Claude is the server's AI provider…" (9). E9.30
Cross-Reference has no feature file and no test of `ReferencePicker.vue`.

**Fix:** write the table steps first (they unlock ~25 composes scenarios, the two-user ones among them), then the
template and AI-provider steps; a spec for E9.30. Consider a gate rule: a story is not `done` while its `@core`
scenarios are "not automated".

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
