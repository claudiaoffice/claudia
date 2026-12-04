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

### Open (135)

By priority (P1, P2, P3, then items that wait for a decision without one), then by ID.

| ID | Pri | Category | Title | Status | Opened | Fixed |
|---|---|---|---|---|---|---|
| SEC-19 | P1 | Security / Perf | Imports run on the worker pool with no memory cap; `check_package` bounds the input, not the parsed model | **new, open** |  |  |
| SEC-22 | P2 | Security | Who wrote which stretch (`runs`, E9.10) is part of the content state, so a viewer still receives it: in the `blocks` method, in `text` events, in the snapshot and in her own sealed file, although D1261 says no data should be behind "show who wrote what" for a viewer | **new, open**, needs the owner's decision (mask it live and in the viewer's file, or accept it as content) |  |  |
| SEC-24 | P2 | Security / privacy | An owner's export writes every chat message into the file, also the private ones between other people that she cannot read in the document | **new, open** (read) | 2026-11-25 |  |
| SEC-25 | P2 | Security | Through `apply` an editor can send any command the server knows: wipe the document with `Import` (no undo), forge checkpoints, redaction and restore records, also inside a `Batch` | **new, open** (measured; widened 2026-11-25) | 2026-11-25 |  |
| SEC-26 | P2 | Security | A viewer's office export (odt, docx) says who made and last changed the document and when, and dates the open suggestions, all from the history her role may not read | **new, open** (measured) | 2026-11-25 |  |
| SEC-27 | P2 | Security / privacy | A picture's local path (`source_path`) is stored in the document's content, so every key holder reads it (snapshot, sealed file, export), although only the importer was meant to see it | **new, open** (measured; no app sends a path today) | 2026-11-25 |  |
| SEC-30 | P2 | Security | A person's raw `core.DefineAsset` / `UpdateAsset` skips what `add_image` does to a picture: an SVG is not sanitised when an asset is read from its data | **new, open** (read) | 2026-11-26 |  |
| SEC-28 | P2 | Security / desktop clients | On Windows anyone can make everyone's apps list her own server as "Shared on this computer" (the service file in `%ProgramData%` is writable by every account) | **new, open** (read) | 2026-11-25 |  |
| PERF-10 | P2 | Performance | What-if outcomes are recalculated on the event loop: 9 s per edit in a 1,000-cell model | **new, open** |  |  |
| UX-22 | P2 | UX | The history speaks three dialects: one per app | **new, open** |  |  |
| UX-42 | P2 | UX / all | A document cannot be renamed: its name is sealed into the file, which the uid was meant to avoid | **decided, open** (D536, E5.21) |  |  |
| UX-51 | P2 | UX / composes | The words go round the unturned frame of a turned object, not its bounding box (D1226 decides the box); turning is on screen in composes since D1232 | **open** (measured 2026-11-30) |  |  |
| UX-68 | P2 | UX / computes | A sheet or a chart tab (after E6.31: a slide) cannot be deleted: nothing in the menus or the tab strip reaches `RemoveSheet` or `remove_chart` | **new, open** (read; size 2) | 2026-11-22 |  |
| UX-69 | P2 | UX / all apps | A viewer is not told she can only look: greyed entries, hidden controls and object gestures are silent (only Delete on a sheet's object says so) | open (scenario `@pending:UX-69`) | 2026-11-22 |  |
| UX-71 | P2 | UX / computes | Text on a workbook's slide is drawn in the workbook's Body text (13 px), tiny on a 1600-unit slide | **needs decision** (measured; size 2) | 2026-11-22 |  |
| UX-91 | P2 | UX / composes / Firefox | In Firefox the down arrow from the paragraph above a new table does not put the caret in its first box (Chromium does) | **new, open** (measured on CI) | 2026-11-25 |  |
| UX-93 | P2 | UX / a11y | The font banner ("This document uses fonts this server does not have …") is dark text on a dark ground, about 1.1:1 (BITV 1.4.3 asks 4.5:1) | **new, open** (measured) | 2026-11-25 |  |
| CODE-31 | P2 | Code / i18n | The history speaks English to everybody: command labels and summaries are not translated | **new, open** |  |  |
| CODE-111 | P2 | Code / i18n | The native menus of the Windows and macOS clients are always in English: the generated listing has the English labels and nothing translates them | **new, open** (read) | 2026-11-26 |  |
| PROC-15 | P2 | Process | The tracker and the backlog lag the code: fixed items still "open", 64 stories at a placeholder 50 % | partly fixed 2026-11-25 (batch 1: the index guard); the backlog's placeholder 50 % stays open |  |  |
| PROC-30 | P2 | Process / desktop clients | The Neutralino (Windows, macOS) tests and the GTK client were not run for `object-interaction`: the generated menus were rebuilt and the manifest unit tests pass, nothing more | **new, open** |  |  |
| UX-64 | P2 | UX / all apps | Dark mode: a part of the sidebar (History & Chat / Help) is not readable or has too little contrast; the exact symptom was not written down when it was seen (see entry) | **needs decision** (symptom to be re-stated; size 2) | 2026-11-22 |  |
| UX-101 | P2 | UX / creates, composes | While I edit the words of a text box, they are drawn smaller and paler than the box shows them | **new, open** (measured) | 2026-11-30 |  |
| UX-108 | P2 | UX / composes | Typing at the place an object hangs from carries the object along: the words go before its place, not after it as D1780 says, and the object moves right as the words come | **new, open** (measured; size 2) | 2026-12-01 |  |
| CODE-129 | P2 | composes / Page view | The Page view laid the text out on a Letter page whatever the document's page setup, so its lines broke differently from print | **open** (fixed on `rotation-drawn`, not merged) | 2026-11-30 |  |
| CODE-131 | P2 | composes / wrap | An editor float's top margin pushed the lines before it down (D1068's second limit) | **open** (fixed on `rotation-drawn`, not merged) | 2026-11-30 |  |
| CODE-132 | P2 | composes / print | A paragraph that an object pushes off a page was printed under the object, and the text never settled | **open** (fixed on `rotation-drawn`, not merged) | 2026-11-30 |  |
| CODE-134 | P2 | creates I/O | pptx: when an object's words change, the patch of the kept file also rewrites the words' look (font size), though the person did not change it | **new, open** (measured) | 2026-11-30 |  |
| PROC-75 | P2 | Process / tests | The E2E script `e2e-styling` fails under load: the second paragraph reads `heading-2` where `body` is expected | **new, open** (measured) | 2026-11-30 |  |
| CODE-115 | P2 | composes / print | Print and PDF of a text drop the shapes and pictures made in the editor ("its outline is missing", "its picture is missing"), turned or not | **new, open** (measured) | 2026-11-30 |  |
| CODE-116 | P2 | composes / print | Print and PDF place the floating objects elsewhere than the editor does: objects that hang from different paragraphs share one gap | **new, open** (measured) | 2026-11-30 |  |
| CODE-117 | P2 | composes, computes / print | A container is never printed in a text or on a sheet, turned or not, and the preview says nothing about it | **new, open** (measured) | 2026-11-30 |  |
| CODE-119 | P2 | creates I/O | pptx: an object read upright because its turn cannot fit on the slide loses the file's turn when it is edited and the kept file is patched, with no loss | **new, open** (read) | 2026-11-30 |  |
| CODE-120 | P2 | composes I/O | odt: turning a file's frame that is placed from the paragraph or the page makes it jump in the kept file; a box turned back upright does not get its place back | **new, open** (read) | 2026-11-30 |  |
| CODE-138 | P2 | composes I/O | docx: importing drops the file's own paragraph styles (e.g. "Footer" in Segoe UI): their paragraphs become Body text and their fonts never reach Fonts… | **new, open** (read) | 2026-11-30 |  |
| CODE-145 | P2 | composes I/O | docx: editing one word of a paragraph in a kept file rewrites all its runs and drops their language (`w:lang`) and "don't check" (`w:noProof`) marks without reporting a loss; the odt path keeps them | **new, open** (read; size 2) | 2026-12-01 |  |
| CODE-152 | P2 | fonts | The Liberation fonts are not in the shipped list of font sources, though D1807 and Server settings ▸ Fonts name them | **new, open** (read; size 2) | 2026-12-03 |  |
| PERF-21 | P2 | Performance / import | Importing a docx takes time that grows much faster than its length: 1 MiB of short paragraphs takes 62 s, 3 MiB more than 110 s, and holds a worker the whole time | **new, open** (measured; size 2) | 2026-12-04 |  |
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
| CODE-105 | P3 | composes I/O | docx: a paragraph mark's own run properties count as a `formatting` loss, though nothing is lost | **new, open** (measured) | 2026-11-25 |  |
| CODE-110 | P3 | Code / desktop clients | Both desktop shells cut a path longer than 4096 characters without a word; such a picture path would be saved wrong | **new, open** (read) | 2026-11-26 |  |
| PROC-70 | P3 | Process / tests | `uv run pytest clients/linux/tests` cannot load `test_contract.py`: `jsonschema` is not in the uv environment | **new, open** (measured) | 2026-11-26 |  |
| SEC-31 | P3 | Security / privacy | A viewer's office export of a document whose imported file was kept still carries that file's own authors and dates (metadata, tracked changes) | **needs decision** (read) | 2026-11-26 |  |
| PROC-72 | P3 | Process / tests | The composes-computes-creates scenario "The way back stays until I use it or start working" failed once in creates when the machine was busy: the text box on slide 9 was not there to click within 30 s | **new, open** (measured once) | 2026-11-26 |  |
| PROC-74 | P3 | Process / tests | `tests/test_must_not_break.py` fails on `main`: eight stories that are `done` have no test marked `must not break` (E0.6, E0.7, E11.7, E2.2, E3.11, E5.15, E5.2, E6.1); since 2026-12-01 eleven more (E10.7, E10.8, E2.8, E5.11, E6.20, E6.5, E8.1, E9.10, E9.28, E9.3, E9.32) | **new, open** (measured) | 2026-11-29 |  |
| CODE-113 | P3 | Code / tooling | `ruff check clients/linux` reports four errors (three `PLR0917`, one `PLW0108`) and `ruff format --check scripts` would reformat three scripts, on `main` already | **new, open** (measured) | 2026-11-29 |  |
| CODE-118 | P3 | computes / print | Print and PDF of a sheet cut a turned object at the edge of its unturned frame | **new, open** (measured) | 2026-11-30 |  |
| CODE-121 | P3 | composes I/O | docx: a turn is not written into a kept drawing without `a:xfrm`, and a turned drawing is written with `effectExtent` 0, so Word wraps round the unturned frame | **new, open** (read) | 2026-11-30 |  |
| CODE-122 | P3 | computes I/O | ods: a turn alone puts a kept picture back at its cell's corner (xlsx keeps the file's offset) | **new, open** (read) | 2026-11-30 |  |
| CODE-123 | P3 | creates I/O | pptx: empty title or body placeholders, which are not read in, can count as a `turn` loss | **new, open** (read) | 2026-11-30 |  |
| CODE-124 | P3 | creates I/O | odp leaves out a turned object that sticks out of the slide (`off-slide-object`) where pptx nudges it in | **new, open** (read) | 2026-11-30 |  |
| CODE-125 | P3 | creates I/O | pptx: a flipped text box or shape comes in upright and unflipped, and no loss says so | **new, open** (read) | 2026-11-30 |  |
| CODE-126 | P3 | computes I/O | xlsx, ods: a turned chart comes in upright, and no loss says so | **new, open** (read) | 2026-11-30 |  |
| CODE-127 | P3 | Code / Import | The import loss codes have no words (`turn`, `rotated-object`, `off-slide-object`, `unfit-object`, `unplaced-object`, `overhanging-object`), and the Open dialog shows only a count | **new, open** (read) | 2026-11-30 |  |
| CODE-128 | P3 | Code / docs | The docstring of composes' `objects` method describes the anchor as `container: <paragraph id>`; the key is `holder` | **new, open** (read) | 2026-11-30 |  |
| CODE-130 | P3 | composes / print | Print hung an object at the top of its line, 3 pt above where the editor shows it (the top of its character's letters) | **open** (fixed on `rotation-drawn`, not merged) | 2026-11-30 |  |
| CODE-133 | P3 | composes I/O | A turned text box in a fresh docx shows its words upright in LibreOffice 24.2 | **new, open** (measured) | 2026-11-30 |  |
| CODE-137 | P3 | Code / architecture | `ObjectModel` holds two more modules than it should: the names of things and the words of an object | **new, open** (read) | 2026-12-01 |  |
| CODE-139 | P3 | Code / Performance | Add to server… (`add_font_to_server`) reloads the server's whole font catalogue on the request path, holding every open document's requests meanwhile | **new, open** (read) | 2026-11-30 |  |
| UX-102 | P3 | UX / print | The preview says "An object cannot be printed: …" for the page-reference and wrap notes, which are not about an object | **new, open** (read) | 2026-11-30 |  |
| CODE-114 | P3 | Code / i18n | The web client has no plural forms: about 35 places pick a singular or a plural text with `=== 1`, which only fits languages with two forms | **new, open** (read) | 2026-11-30 |  |
| UX-105 | P3 | UX / accessibility, all apps | Every notice goes away after 6 seconds, also the warning "Your last edit was not saved", which should stay until it is dismissed (BITV 2.2.1) | **new, open** (read) | 2026-12-01 |  |
| PROC-76 | P3 | Process / tests | The e2e notice recorder misses a notice that replaces one still on screen: the `.toast` element is reused and recorded once | **new, open** (measured) | 2026-12-01 |  |
| PROC-78 | P3 | Process / web | 21 Vue components write colours as literal hex values instead of tokens, so they cannot follow dark mode or a theme file; some are deliberate (app icons, the palette's own defaults) | **new, open** (read; size 3) | 2026-12-02 |  |
| PROC-79 | P3 | Process / CI | A green CI run does not show what its end-to-end tests skipped and why: the log says "see its log", and that log is uploaded only when a job fails | **in progress** (measured; size 3; fixed on `proc-79-80-e2e-reporting`, D2019) | 2026-12-04 |  |
| PROC-80 | P2 | Process / CI | 243 of 430 `@core` scenarios never ran in Firefox, though the specs README says every `@core` one should: only the scenarios tagged `@firefox` were taken | **in progress** (measured; size 2; fixed on `proc-79-80-e2e-reporting`, D2020; CI shows which core scenarios fail in Firefox) | 2026-12-04 |  |
| CODE-140 | P3 | Code / server | The plain store opens its closed journal again on the next write, so a document used after its release still writes behind the provider's back | **new, open** (read) | 2026-12-01 |  |
| CODE-141 | P3 | Code / server | `Hub.stop` lets the documents go before it stops the worker pool, so a heavy result that comes in during the stop is committed to a closed store and lost | **new, open** (read) | 2026-12-01 |  |
| UX-106 | P3 | UX / creates, all apps | The history entry of Bring to front / Send to back names no object ("Brought an object to the front: 3 → 1 of 3"); D1741 asks for "Bring to front: Back, 3 → 1 of 3" | **new, open** (measured; divergence from D1741; size 3) | 2026-12-01 |  |
| UX-107 | P3 | UX / composes I/O | An empty container (nothing written in it yet) is not written to an OpenDocument or Word file: the file read back has no object | **new, open** (measured; size 3; scenario `@pending:UX-107`) | 2026-12-01 |  |
| UX-109 | P3 | UX / composes | While the paragraph after a table or a table of contents is still being made, a click elsewhere loses the caret to it when the server answers, and a key typed lands nowhere | **new, open** (seen in a test; size 3) | 2026-12-01 |  |
| CODE-146 | P3 | composes I/O | docx: a file written fresh says English for East Asian and Arabic for complex-script text whatever the document's language (`en-US`, `ar-SA` from the template), and says spelling and grammar were already checked (`w:proofState` clean) | **new, open** (read; size 3) | 2026-12-01 |  |
| CODE-147 | P3 | composes I/O | docx and odt: changing a style in a kept file replaces the whole style, so the style's own language is lost on export | **new, open** (read; size 3) | 2026-12-01 |  |
| UX-111 | P3 | UX / composes | Ctrl+Backspace and Ctrl+Delete end a word at ä, ö, ü and ß (the client's word steps know only ASCII letters), so "Grüße" is deleted in pieces | **new, open** (read; size 3) | 2026-12-01 |  |
| UX-112 | P3 | UX / creates, computes | Esc that closes a dialog opened on the slide (Name & describe…) also reaches the slide: the selection is let go of, or, inside a group, the group is left | **new, open** (measured; size 3) | 2026-12-01 |  |
| CODE-149 | P3 | I/O, all apps | A kept docx, xlsx or pptx is patched without the document's own dates and authors (`info`), which odt, ods and odp are given, so the Word, Excel and PowerPoint copies are not re-dated by D411 | **needs decision** (read; size 3; D411 keeps a kept docx's `docProps/core.xml` as the file had it; SEC-31) | 2026-12-01 |  |
| UX-113 | P3 | UX / all apps | An export to another office format shows no progress: a large file is made for a long while with only a busy button | **new, open** (owner, 2026-12-01; size 2) | 2026-12-01 |  |
| UX-114 | P3 | UX / all apps | The Export dialog says the file is saved "even if you close this window": true of the dialog, but closing the browser tab or window loses the file | **new, open** (read; size 3) | 2026-12-02 |  |
| UX-115 | P3 | UX / all apps | A choice that cannot be chosen in Add font… greys only its round button: its label and description stay in full colour ("Add to <server>" when the tab cannot sign in, or for a font that comes with Windows) | **new, open** (seen in the E2E screenshot of CODE-148; size 3) | 2026-12-02 |  |
| UX-118 | P3 | UX / computes | Retyping a column's header in a named range does not change the axis label of a chart that reads it | **new, open** (reported by the owner; cause read) | 2026-12-02 |  |
| UX-119 | P3 | UX / computes | A chart on a slide cannot be moved back onto a sheet, while a chart on a sheet has "Move to Slide" | **new, open** (reported by the owner) | 2026-12-02 |  |
| CODE-151 | P3 | Code / import | An import refused because the worker pool is full says "… cannot be read" instead of that the server is busy | **new, open** (read; size 3) | 2026-12-02 |  |
| PERF-17 | P3 | Performance | An export still reads the kept original from the sealed store on the event loop before its file is made in the pool | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-158 | P3 | Code / web | `SlideCanvas.vue` holds the Objects here list besides the slide itself (about 1,300 lines): the list's state and handlers want a component or composable of their own | **new, open** (read; size 3) | 2026-12-02 |  |
| PERF-18 | P3 | Performance | An import is not one pass: each format's `read` parses the file twice (the model, then what it does not show) | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-153 | P3 | fonts | A document unloaded while a long Get runs never gets its pin step | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-154 | P3 | fonts | Hidden staging folders left by a server stopped mid-add are ignored but never deleted | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-155 | P3 | tests | `layout/tests/fonts.ts` says no font file is committed (D93), which D500 made untrue | **new, open** (read; size 3) | 2026-12-02 |  |
| PERF-19 | P3 | Performance | Server settings ▸ Fonts loads a preview font of every family when it opens, so the first change waits about 6 s | **new, open** (read; size 3) | 2026-12-02 |  |
| PERF-20 | P3 | Performance | Gets running at once hold whole families in memory, bounded only by the space limit | **new, open** (read; size 3) | 2026-12-02 |  |
| CODE-159 | P3 | Code / import | A reader error that cannot be pickled (lxml's `XMLSyntaxError`) comes back from the worker pool as a `TypeError`, so the log names the wrong error | **new, open** (measured; size 3) | 2026-12-04 |  |
| CODE-160 | P3 | tests | "Export offers a paragraph's description as a comment" fails between local midnight and midnight UTC: the comment is dated by the UTC day, the test expects the local one | **needs decision** (measured; size 3; which day is "today" for the comment) | 2026-12-04 |  |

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

### CODE-115 · Composes print drops the shapes and pictures made in the editor · P2 · size 1 · open
**Measured** 2026-11-30 on `main` at `b49fe65` (rotation survey, Chromium, server with its fonts): in a new text, a
rectangle (Insert ▸ Shape) and a picture (Insert ▸ Image…), each in its own paragraph, show in the Flow and Page views;
File ▸ Print… notes "An object cannot be printed: its outline is missing" and "…: its picture is missing", the shape is
not printed and the picture is printed as an empty dashed box (`drawObject`, `layout/src/apps/objects.ts`). The same
with nothing turned. **Read:** `TextSession.printExtras` (`web/app/lib/text-session.ts`) turns every failed or
unexpected answer of `shapes` and `images` into an empty list (`.catch(() => [])`); which of the two comes back
without the object's outline or picture was not traced. **Acceptance:** a text with a rectangle and a picture made in
the editor prints both, with no note, in the preview and in the PDF.

### CODE-116 · Composes print places floating objects elsewhere than the editor · P2 · size 2 · open
**Measured** 2026-11-30, same run as CODE-115: a text box, a shape, a picture and a container inserted in paragraphs
2 to 5 (wrap "above and below", the default for a new object) stand each above its own paragraph in the Flow and the
Page view; in the preview and the PDF the words of paragraphs 2 to 5 run on without a gap, and one gap after the first
paragraph holds what is drawn of them. The cause was not read (`standing` and the wrap passes of
`layout/src/apps/composes.ts`). **Acceptance:** the four objects stand at the same place on the page in Page view, in
the preview and in the PDF, within a tolerance of 2 pt.

### CODE-117 · A container never prints in a text or on a sheet · P2 · size 2 · open
**Measured** 2026-11-30, same run: a LaTeX container drawn on screen in composes and in computes is missing from the
preview and the PDF, turned or not, and no note says so (in creates it prints). **Read:** `drawObject` leaves out a
container without `image` on purpose (D390); creates passes the container's picture
(`slideObjectsOf`, `pictureOf(containers[…])` in `web/app/lib/print/sheet-document.ts`), but the sheet's
`picturesOf` passes only `pointer(o, 'image')`, which a container does not have; composes was not traced.
**Acceptance:** a drawn container prints as its picture in all three apps; one that has no picture yet gets a note.

### CODE-118 · Sheet print cuts a turned object at its unturned frame · P3 · size 3 · open
**Measured** 2026-11-30, same run: a picture on a sheet turned by 30° prints with the corner that hangs below its
unturned frame cut off flat, in the preview and in the PDF. **Read:** `layout/src/apps/computes.ts` tests whether an
object reaches the printed part with its unturned `rect`, and the main part the objects are cut at does not take a
turned object's bounding box into account. **Acceptance:** a picture turned by 30° and one turned by 90° print whole,
and the page cuts and the print area count their bounding box (as composes' wrap does, D1226).

### CODE-119 · pptx: an object read upright loses the file's turn when it is patched · P2 · size 2 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): an object whose turn
cannot lie on the slide is read upright (`_turned_place`, `claudia_creates_io/pptx.py`; the import reports `turn`).
When the person later changes it (its words, say), the patch of the kept file writes `shape.rotation = body.rotation`
(`_patch_shape`), that is 0, and the file's turn is gone without an export loss. **Acceptance (E10.32 rule: a kept
file's turn and place change only when the person changed them in claudia):** such an object, given new words and
exported to its kept pptx, keeps the file's `rot`.

### CODE-120 · odt: turning a file's frame placed from the paragraph or the page makes it jump · P2 · size 2 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): the patch of a turned frame or box
(`_odt_pictures.py`, `_odt_boxes.py`) places it with `odf_place(..., dx, dy)`, and `odf_offset_of` (`_wrap.py`) reads
a place measured from anything but the character and the line as 0, 0, so a file's frame placed from the paragraph or
the page moves when it is turned. A box turned back upright does not get the file's `svg:x`/`svg:y` back (a picture
does). **Acceptance:** a frame and a box placed from the paragraph and from the page, turned by 30° and back to 0° in
claudia, stand where the file had them, measured in LibreOffice.

### CODE-121 · docx: kept drawings without `a:xfrm` are not turned; turned drawings wrap round the unturned frame · P3 · size 3 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): `restyle` (`_docx_boxes.py`,
`_docx_pictures.py`) sets `rot` only where the drawing has an `a:xfrm`, so a turn of such a kept drawing is not
written and nothing says so. Fresh and patched turned drawings are written with `<wp:effectExtent l="0" t="0" r="0"
b="0"/>`, so Word wraps the words round the unturned frame, not the bounding box (D1226). **Acceptance:** a kept
drawing without `a:xfrm` turned in claudia is turned in the file; a turned drawing's `effectExtent` covers its
bounding box.

### CODE-122 · ods: a turn alone puts a kept picture back at its cell's corner · P3 · size 3 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): `_change` in `ods_picture_patch.py`
counts a turn as a change of place and writes the place from the model's anchor (`place_of`), which drops the file's
own offset in the cell; the xlsx patch keeps it (`xlsx_picture_patch.py`). **Acceptance:** a picture of a kept ods,
placed off its cell's corner, turned by 30° in claudia, keeps its offset in the file.

### CODE-123 · pptx: empty placeholders can count as a `turn` loss · P3 · size 3 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): in `pptx_import_losses`
(`pptx.py`), a title or body placeholder with no words is not read in, but falls through to `_cannot_turn`, so a turned
empty placeholder that would not fit is reported as `turn`. **Acceptance:** a deck whose only turned object is an
empty placeholder reports no `turn` loss.

### CODE-124 · odp leaves out a turned object that sticks out of the slide · P3 · size 3 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): `_box` in `odp.py` returns
`"off-slide"` for a turned object whose outline is not on the slide, and the object is not read in; pptx moves it the
least that brings it in (`nudge_into`, D1022) and reads it upright with `turn` only when it can never fit. **Owner,
2026-11-30:** odp does as pptx does. **Acceptance:** the same deck as odp and as pptx comes in with the same objects at
the same places and turns.

### CODE-125 · pptx: a flipped text box or shape comes in unflipped, with no loss · P3 · size 3 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): `_classify` (`pptx.py`) takes a
text box or shape without looking at `flipH`/`flipV` (a picture is refused when flipped, `turn_of` in
`claudia_opc_io/drawingml.py`). **Owner, 2026-11-30:** claudia has no flip; a flipped object comes in upright with a
`flip` loss, and a kept file keeps its flip unless the object is changed. **Acceptance:** a flipped triangle reads
with a `flip` loss; exported to its kept file unchanged, it is still flipped.

### CODE-126 · xlsx, ods: a turned chart comes in upright, with no loss · P3 · size 3 · open
**Read** 2026-11-30 on `main` at `b49fe65` (map of rotation in the office formats, for E10.32): a chart's turn in the file is
not read (`file_object` in `claudia_computes_io/_charts.py` makes the chart's body without one) and no import loss
says so; charts do not turn (D1021). **Owner, 2026-11-30:** it comes in upright with a `turn` loss, and a kept file
keeps the turn unless the chart is changed. **Acceptance:** an xlsx and an ods with a chart turned by 30° report `turn`
on import and keep the turn in the kept file.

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

### CODE-129 · The Page view was always a Letter page · P2 · size 2 · open (fixed on `rotation-drawn`)
**Found and fixed** 2026-11-30 by workstream A of the rotation work (branch `rotation-drawn`, E10.31), not merged yet. The composes Page view laid the text out on a fixed Letter page, so with another page setup its lines broke
differently from the preview and the PDF, and CODE-116's 2 pt acceptance could not be met. **Fix:** the Page view
uses the document's paper and margins (decision on `rotation-drawn`). **Acceptance:** an A4 text breaks its lines at the same words in the
Page view, the preview and the PDF.

### CODE-130 · Print hung an object 3 pt higher than the editor · P3 · size 3 · open (fixed on `rotation-drawn`)
**Found and fixed** 2026-11-30 by workstream A of the rotation work (branch `rotation-drawn`, E10.31), not merged yet. Print hung a floating object at the top of its line; the editor measures it from the top of its character's
letters, 3 pt lower at body size. **Fix:** print uses the letters' top too (decision on `rotation-drawn`). **Acceptance:** an object stands
within 2 pt of the same place in the Page view and in print.

### CODE-131 · An editor float's top margin pushed the lines before it down · P2 · size 2 · open (fixed on `rotation-drawn`)
**Found and fixed** 2026-11-30 by workstream A of the rotation work (branch `rotation-drawn`, E10.31), not merged yet. In the editor, the top margin of a wrap float (`wrap-flow.ts`) pushed down the lines of its paragraph that come
before it (the second limit D1068 names). **Fix:** the float is hung where its band starts, with no margin above it
(decision on `rotation-drawn`). **Acceptance:** the lines before an object's band keep their place when the object is added.

### CODE-132 · A paragraph pushed off a page was printed under the object · P2 · size 2 · open (fixed on `rotation-drawn`)
**Found and fixed** 2026-11-30 by workstream A of the rotation work (branch `rotation-drawn`, E10.31), not merged yet. When an object's band pushed a paragraph's rows past the end of a page, print drew them under the object, and the
wrap passes never settled ("did not settle in six passes"); the same on `main`. **Fix:** a row an object pushes off a
page starts the next page (decision on `rotation-drawn`). **Acceptance:** such a text prints its paragraph on the next page and settles.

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

### UX-118 · Retyping a column's header does not change the axis label of a chart · P3 · size 2 · open
**Reported** by the owner, 2026-12-02, while accepting #605 (E6.33): a chart reads a named range; she retypes the header
of one of its columns, and the axis label of the chart keeps the old word. **Read:** the insert-chart panel writes the
headers into the axis titles as plain words when it opens (`autofillTitles` in `ChartPanel.vue`; the dialog before it did
the same), so a label that came from the cells is stored like one she typed. The legend is read from the cells and does
follow. **Acceptance:** a label that came from a header follows the header when it is retyped, for a named range and for
cells with "First row is a header"; a label she typed herself stays. Belongs with the channels of #606 (D1862).

### UX-119 · A chart on a slide cannot be moved back onto a sheet · P3 · size 2 · open
**Reported** by the owner, 2026-12-02, while accepting #605 (E6.33): a chart inserted as a slide of its own has no way
back onto a sheet of cells, while the object menu of a chart on a sheet offers "Move to Slide" (D1475). Only undo puts it
back. D1471 allows the move from a sheet to a slide only. **Acceptance:** the object menu of a chart on a slide offers the
way back; it is one undo step, the chart keeps its name and what it reads, and the slide goes when it is left empty
(D1472). Where on which sheet it lands needs the owner's decision.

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

### PERF-17 · An export reads the kept original on the event loop · P3 · size 3 · open
**Read** (2026-12-02): `office_export.export_job` calls `ctx.original()` (the sealed store decrypts the file) on the
event loop; only the file itself is made in the pool (D1822). The budget tests of E3.17 pass with it for a small
original. **Acceptance:** a large kept original is read off the loop (a thread, once the sealed store is known to be
safe there), and another document's ping stays within 50 ms while it is.

### PERF-18 · An import parses its file twice · P3 · size 3 · open
**Read** (2026-12-02): E3.17's grilling (Q16) asked that an import read each file once; `OfficeFormat.read` is one call
now, but each format's `_read` still calls its reader (`docx_to_text`, `xlsx_to_workbook` …) and then its
`*_import_losses`, which opens and parses the file again. **Acceptance:** each format reads the model and what it does
not show in one pass; the import tests show the same documents and the same losses.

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

### SEC-19 · Imports have no memory cap · P2 · open
Imports run on `hub.workers`; `check_package` refuses bombs by declared size, but a 512 MiB package may still build a
model several times that size, in the server's own address space. **Fix.** Run import in a worker process with a
resource limit (`RLIMIT_AS`), or lower the defaults for a public demo. **Acceptance.** A hostile 500 MiB part of
many small nodes is refused with a sentence and the server stays up.
**Also:** SEC-11 (no back-off on failed logins) is P2, not P3, for as long as the demo is public.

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

### UX-51 · The words go round the unturned frame of a turned object · P2 · size 2 · open (measured 2026-11-30)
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

### SEC-22 · A viewer still receives who wrote which stretch · P2 · new, open (needs a decision)
**Evidence (read, `e2-document-sec`).** The authorship (`runs`) of every block is part of the content state: the `blocks`
method, the `text` events, the snapshot and so the viewer's own sealed file (content key) all carry it. D1261 says the
viewer's "show who wrote what" should have no data behind it. **Options.** (a) Mask `runs` for a viewer live and in her
file (a viewer's snapshot would be written without them: a second snapshot); (b) accept the authorship as content and say
so in D1261. **Proposal:** (b) until the owner says otherwise, because masking in the snapshot means the content is stored
twice. Not built either way.
**Decided** 2026-11-25 by the owner, option (b): who wrote which stretch is content (note of that day in D1261).
**Guard** on `batch-5`: `test_a_viewer_receives_who_wrote_which_words_as_part_of_the_content`.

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

## Found in batch 3 of the bug eater (2026-11-25; branch `batch-3`)

### UX-91 · In Firefox the down arrow does not go into a new table · P2 · size 2 · open
**Measured** by the first Firefox job that ran (CI on `batch-3`, twice): `test_objects_in_composes.py::
test_i_can_work_in_a_new_kind_straight_away[table]` fails at "Ctrl+Home, End, ↓": no box has the caret
("expected 'r1/c1', the page shows None"); 44 other scenarios pass in Firefox. Read, not run (Firefox cannot be
installed in this workspace, and CI's screenshots cannot be downloaded from it): the editor decides that the caret is on
the last line of the paragraph from the rectangle of the collapsed selection (`onEdgeLine` in `TextEditor.vue`), which
Firefox reports differently at the end of a line. A first guess (the table not there yet when it was inserted) was
tried on CI and was wrong. **Until it is fixed** (the owner, 2026-11-25) the scenario "I can work in a new <kind>
straight away" of `invariants/objects-in-composes.feature` carries no `@firefox` tag; put it back with the fix.

## Found after batch 3 of the bug eater (2026-11-25)

## Found in batch 4 of the bug eater (2026-11-25)

Logged by the owner's word of 2026-11-25. "Helper" means a helper of batch 4 found it while fixing CODE-66, CODE-70 or
PROC-37; the evidence label says how far it was checked.

### SEC-24 · An owner's export carries private chat messages · P2 · size 2 · open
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

### SEC-25 · An editor can replace the document with a raw `Import` · P2 · size 2 · open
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

### SEC-25, widened (2026-11-25, measured)
Not only `Import`: `_apply` (`protocol.py`) decodes every command the registry knows and refuses only the assistant. As
an editor the triage sent `core.Import` (the document wiped, no undo, a forged "History of the original" taken),
`core.Checkpoint` (listed by `checkpoints` as "Approved by legal"), `core.Redaction` (a record that 1 change and 1
message were redacted, when nothing was) and `core.Restore`; all were accepted. `Switch` and `Setup` are of the same
kind. A check of the top-level command alone is not enough: `Batch.from_data` decodes nested commands. No client sends
raw commands (only the server's tests use `apply`). **Batch 5** (owner, 2026-11-25): every command kind says whether a
person may send it, kept in a golden file; `apply` checks every nested command.

### SEC-26 · A viewer's office export carries who and when from the history · P2 · size 3 · open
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

### SEC-27 · A picture's local path is readable by everyone who can open the document · P2 · size 2 · open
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

## Found in batch 5 of the bug eater (2026-11-26)

Logged by the owner's word of 2026-11-26. Found while fixing SEC-25 and SEC-27 and in the code review of batch 5
(`implementation-notes/bug-eater-batch-5.md`, where they were proposed as SEC-28, CODE-108 and PROC-67: numbers other
branches had taken meanwhile).

### SEC-30 · A raw asset skips the picture checks of add_image · P2 · size 2 · open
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

### UX-108 · Typing at an object's place carries the object along · P2 · size 2 · open
**Measured** 2026-12-01 in Chromium (the "use it before delivery" journey of UX-104): a LaTeX container inserted into
an empty last paragraph hangs from its place 0; Ctrl+End and typing "Below the formula." put the words at that place,
and the object's place moves along behind them, so the container moves right by the width of the words as they come
(the object is drawn at the place it hangs from, D1023). D1780 says the words typed there go on *after* the object's
place. The same holds wherever words are typed at the place an object hangs from. **Acceptance:** a scenario in
`invariants/objects-in-composes.feature`, for every kind that floats: typing at the end of the paragraph an object hangs
from leaves the object where it was on the page, and the words follow its place; to decide first with the owner: what
typing at an object's place in the *middle* of words does (today: the same, the object goes along).

### UX-109 · The caret jumps into a paragraph made after a click elsewhere · P3 · size 3 · open
**Seen** 2026-12-01 in a test of UX-104: Ctrl+End past a table of contents that ends the text asks the server for a
new paragraph (D1331's way, D1780); a click at the start of "Before" before the answer came was followed by the caret
jumping to the new paragraph when the answer came (`land` in `TextEditor.vue` puts the caret there after
`add_paragraph_after`). The same path serves a table. **Also seen** in Firefox on CI (2026-12-01, `main` at
`a44ed20b`): a click below a table of contents that ends the text and "Next" typed at once gave "ext": a key typed
before the answer is lost. **Acceptance:** scenarios: a click elsewhere while the paragraph is being made keeps the
caret where the click put it, and the paragraph is still made once; keys typed before the answer land in it.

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

### UX-111 · Ctrl+Backspace and Ctrl+Delete cut German words apart · P3 · size 3 · open
**Read:** `wordStart` and `wordEnd` (`web/app/lib/paragraphs.ts:246–259`) test `/\w/u`, which matches only ASCII
letters, digits and `_` even with the `u` flag; ä, ö, ü, ß and every other letter outside ASCII end a word. They serve
Ctrl+Backspace, Ctrl+Delete and the pending-word cut (`text-session.ts`). **Acceptance:** with the caret after
"Grüße", Ctrl+Backspace deletes the whole word; the same for Ctrl+Delete before it, in Firefox and in the GTK client.

### UX-112 · Esc that closes a dialog on the slide also reaches the slide · P3 · size 3 · open
**Measured** 2026-12-01 while building E10.34 step 4 (branch `e10-1-order-and-groups`): with a group selected,
Ctrl+Alt+D opens Name & describe…; Esc closes it, and the group is no longer selected; inside a group the same Esc also
leaves the group. The dialog is rendered inside the slide's element (`SlideCanvas.vue`), so the native `<dialog>`'s Esc
bubbles to the slide's `onKey`, whose guard `closest('[role=dialog]')` matches only an explicit role, not a `<dialog>`
element. `SheetGrid.vue` has the same guard. Also on `main`. **Acceptance:** a scenario: Esc in a dialog opened on the
slide (and on the grid) closes the dialog and keeps the selection and the place inside a group.

## Found while working the E17 map (2026-12-02; branch `e17-wayfinder`)

### PROC-78 · Literal colours in web components bypass the tokens · P3 · size 3 · open
**Read:** besides `web/app/assets/tokens.css`, 21 components carry literal `#rrggbb` colours (BackChip, DocDetails,
PaletteDialog, PivotPanel, PresentShow, RedactionDialog, SidePanel, StyleColorPicker, StyleMenu, TextObjectLayer,
Workspace, AppIcon, DeleteStyleDialog, DocumentFrame, PivotSqlDialog, PrintPreview, SlideNotes, StyleCssEditor,
TableDialog, TextEditor, ToggleSwitch). Some are deliberate (the app icons' brand colours, the palette's own default
swatches); the others cannot follow the dark scheme (UX-05) or the server's theme file agreed in the E17 map (How
glosses look in composes). **Acceptance:** every interface colour outside the deliberate cases comes from a token; a
test lists the files allowed to hold literal colours and fails on any other.

## Found while fixing batch 7 (2026-12-04; branch `batch-7`)

### PERF-21 · A docx import takes far longer than its length · P2 · size 2 · open
**Measured** (2026-12-04, while measuring SEC-19's memory): a docx of short paragraphs took 62 s to import at 1 MiB and
more than 110 s at 3 MiB, so the time grows much faster than the file. The import runs in the worker pool, so one such
file holds a worker for minutes, and a few hold the whole pool (CODE-151: the others are then refused). Where the time
goes was not measured. **Acceptance (first test):** importing a docx of twice as many paragraphs takes at most about
twice as long; a 1 MiB file of short paragraphs is read in a few seconds.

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
