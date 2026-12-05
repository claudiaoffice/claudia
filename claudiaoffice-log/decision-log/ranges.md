# Decision numbers: who may use which

Every branch or agent that may write decisions gets its own block of numbers **before** it starts, and records it
here in the same commit as its first decision. Nobody picks "the next free number" from the folder: that is how
parallel branches kept giving one number two meanings. A block is 20 numbers; ask for another when it runs out.
Unused numbers in a closed block stay unused.

`tests/test_decision_log.py` fails if a decision's number lies outside every row of the first table.

## Handed out

| Range | Given to | Date | State |
|---|---|---|---|
| D1–D99 | the original single-file log | 2026-11-01 | closed |
| D100–D119 | renumbered container and Linux-client decisions (see `_rounds.md`) | 2026-11-05 | closed |
| D120–D135 | rounds 19–22 | 2026-11-05 | closed |
| D141–D161 | rounds 23–29 | 2026-11-07 | closed |
| D168–D182 | server settings, worker pool, shared object layer | 2026-11-07 | closed |
| D200–D213 | colour roles, charts, styling dialogs, office export | 2026-11-08 | closed |
| D214–D240 | the 2026-11-10 restructuring: renumbered duplicates (D214–D220), former open questions (D221–D240) | 2026-11-10 | closed |
| D241–D250 | E5.8 Linux client: three apps, other servers, HTTPS (branch `linux-client-complete`) | 2026-11-10 | open |
| D251–D260 | E5.11 macOS client: three apps, command line, server flow (branch `macos-client-complete`) | 2026-11-10 | open |
| D261–D270 | the AI agent: rights, modes, proposals, Claude as a provider (E7; branch `ai_server`) | 2026-11-11 | open |
| D271–D280 | E5.11 Windows client: three apps, command line, server flow (branch `win-client-complete`) | 2026-11-12 | open |
| D281–D290 | search & replace in all three apps: the dialog, the pattern builder, the engine, replace in computes (branch `regex-builder`; D281–D289 used) | 2026-11-13 | open |
| D291–D299 | random numbers, alternatives and following a computation in computes (E6.21–E6.23; branch `random-in-computes`; D291–D299 used) | 2026-11-13 | open |
| D320–D339 | complete interface internationalization: web UI, Linux shell, server messages, help (branch `i18n`; D320–D323 used; first given D320–D299, which `random-in-computes` had too, renumbered at the merge) | 2026-11-13 | open |
| D340–D349 | presenter mode in creates: rights, frozen show, Markdown notes, planned times, keys, and the open points (E10.2; branch `presenter`; D340–D348 used) | 2026-11-13 | open |
| D360–D369 | QA follow-up: UX consistency across clients: one key table, every menu entry everywhere, setup of a new document (branch `qa`; D360–D362 used; first given D340–D359, which `presenter` had too, renumbered at the merge) | 2026-11-13 | open |
| D370–D389 | real-world documents: xlsx as Excel writes it today, slide templates, cell formats and number formats (branch `real-world-docs`; D370–D380 used; first given D340–D359, which `presenter` had too, renumbered at the merge) | 2026-11-13 | open |
| D390–D399 | rendered text containers: object kind, plugin layer, tool registry, LaTeX, Mermaid, Typst (branch `containers`; D390–D396 used; first given D340–D359, which `presenter` had too, renumbered at the merge) | 2026-11-13 | open |
| D560–D569 | rendered text containers, the screens: Insert menu, editing in place, fences, composes floating (branch `containers`; D560–D564 used; first given D520–D529, which `search-ui` and `file-handling` had too, renumbered at the merge) | 2026-11-15 | open |
| D901–D920 | pages, print preview and PDF: the layout library, fonts for clients, page setup (branch `layouting`; D901–D918 used) | 2026-11-12 | open |
| D600–D619 | names, tables and SQL(): named ranges, structured references, spilling, SQL(), chart source (branch `named-ranges-sql`) | 2026-11-11 | open |
| D620–D639 | pivot tables: a pivot is a named definition that compiles to SQL, its grid, its interface, its files (E6.30; branch `pivot`; D620–D628 used) | 2026-11-15 | open |
| D640–D659 | code review follow-up: the text app's AI acts or suggests like the others (CODE-27 follow-up; D640 used) | 2026-11-15 | open |
| D300–D319 | styles as facets, slots and bundles: Format menu, Edit dialog, cell styles (D300–D318 used) | 2026-11-10 | open |
| D401–D420 | OpenDocument import and export: odt, odp, ods (branch `openoffice`; D401–D414 used) | 2026-11-11 | open |
| D430–D449 | one server for all three apps: app modules, addresses, limits, idle exit, folder lock, isolation (branch `one-server`; D430–D448 used) | 2026-11-14 | open |
| D480–D499 | Excel function coverage: matrix results, cell-by-cell operators, the first 300 functions (branch `excel-functions`; D480–D481 used) | 2026-11-14 | open |
| D450–D469 | import and export wiring: every function of the three apps reaches the OpenDocument and Office formats, and what does not is said (branches `import-export-wiring`, `import-export`; D450–D468 used) | 2026-11-14 | open |
| D1001–D1020 | printing sheets: the computes print preview, scale, print area, page cuts, footer, charts (E6.19; branch `computes-print`; D1001–D1010 used) | 2026-11-14 | open |
| D1021–D1040 | rotation in the three apps: a turn is one command, the outline stays on the slide, charts do not turn, composes objects float at a free offset, the handle, the menu and the keys (E6.17, E9, E10; branch `rotation-ui`; D1021–D1024 used) | 2026-11-15 | open |
| D500–D519 | the three desktop clients: the shared server on macOS and Linux, fonts every server has, files through the shells' dialogs, printing from a window, the front page's File menu, port 8765, drops on Linux, closing the macOS window through the page (branch `clients`; D500–D506 used) | 2026-11-15 | open |
| D520–D529 | the search panel and movable dialogs: moving, the one-button "Look in", "n matches", Markdown in help topics and the topic opened from the panel (branch `search-ui`; D520–D522 used) | 2026-11-15 | open |
| D550–D559 | the dock: names of things, replaying the history by scrubbing, tags in the chat (branch `dock`; D550–D554 used, D554 by the QA of 2026-11-15; first given D520–D539, which `search-ui` and `file-handling` had too, renumbered at the merge) | 2026-11-15 | open |
| D470–D479 | search & replace in composes and creates: what is searched, shortcuts in a text, locks (E9.28, E10.19; branch `search`; D470–D472 used) | 2026-11-14 | open |
| D530–D549 | document description and tags, the front page's way back from a collection, moving and copying documents between places (branch `file-handling`; D530–D536 used, D536 by the QA of 2026-11-15) | 2026-11-15 | open |
| D660–D679 | code review follow-up: one Neutralino package for macOS and Windows (CODE-14; D660 used) | 2026-11-15 | open |
| D680–D699 | the AI in composes: a model-driven participant, its document lens, words by quoting them (E7.10; branch `composes-ai`; D680–D681 used) | 2026-11-16 | open |
| D700–D719 | code review follow-up: no claudia-client, one way to write a file (CODE-33, CODE-34; D700–D701 used) | 2026-11-16 | open |
| D720–D739 | the redaction contract: what a redacted step keeps, the plan, dependents, imports, hidden lines and chat, the store rewritten, the wire and its screens (E1.8, SEC-05; branch `redaction`; D720–D729 used) | 2026-11-16 | open |
| D740–D759 | the Windows installer: self-contained server, packaged client, Inno Setup, the service, signing (E8.1; branch `win-installer`; D740–D745 used; D746–D753 on branch `win-installer-fix`, the first real install) | 2026-11-17 | open |
| D760–D779 | stabilisation of main, second round: style loss in the creates exporters, one name for facts Python owns, pinned and promoted CI (CODE-58, CODE-60, PROC-27; D760–D762 used) | 2026-11-17 | open |
| D1041–D1060 | font management: who may receive a server's fonts, Server settings ▸ Fonts, fonts kept honest from import to export; continued 2026-11-30 for fonts in the document: kept fonts, the Fonts… dialog, embedded fonts in import and export (E3.13 slices g–k, E3.3; branch `font-server-ui`, then `fonts-in-document` from D1042; D1041 used) | 2026-11-16 | open |
| D1061–D1080 | the floating object layer in composes: wrap, the engine first, grabbing an object behind the text, the cycling key (branch `floating-objects`; D1061–D1068 used) | 2026-11-17 | open |
| D1101–D1120 | workflow: focus and quiet mode, corkboard, scrapbook and its private notes, open points, session intent and timeline (E16; branch `workflow`; D1101–D1116 used) | 2026-11-18 | open |
| D780–D799 | deleting and hiding styles: origin, hidden, the held look, the stand-in, collisions, the screens (E1.10; branch `style-delete`; D226 settled, D780–D786 used) | 2026-11-17 | open |
| D1201–D1220 | tables in composes: own tables, linked tables, merged cells, looks, keys (E9.32, E9.33; branch `tables-in-composes`; D1201–D1214 used) | 2026-11-18 | open |
| D1221–D1240 | object interaction in the three apps: one contract for select, move, scale, turn and the object menu, tables as in-flow objects, holding, E2E (branch `object-interaction`; D1221–D1233 used) | 2026-11-18 | open |
| D1241–D1260 | spec-first E2E tests: the specs as Gherkin, the runner, the first table decisions and fixes (branch `main`; D1241–D1243 used) | 2026-11-19 | open |
| D1261–D1280 | the document container and its security, second round: what a viewer receives, role changes and key rotation, failed-login waits, the password-hashing cost, unencrypted export and import and the record of what leaves (E2, SEC-11, SEC-17; branch `e2-document-sec`; D1261–D1279 used) | 2026-11-19 | open |
| D1281–D1299 | the document container and its security, slice C of the second round: key pairs and the sealed inbox, renewal on removal and downgrade, private domains, the format number (E2.2, E2.3, E2.4; branch `e2-document-sec`; D1281–D1285 used; narrowed from D1281–D1300 at the merge, D1300 being E1's) | 2026-11-19 | open |
| D1300–D1329 | E1 core, closing out the open stories: the style model's last points, names of things, the manifest, the what-if API and the macro and worker design (E1.9, E1.10, E1.13, D235, D236, D239; branch `e1-core`; D1300–D1320 used, D1314–D1316 being the worker-pool decisions salvaged from D177–D179 and D291–D293) | 2026-11-19 | open |
| D1330–D1349 | bug fixes: leaving a table in composes (B5), resizing objects in composes (B6), the least and most a new picture or container takes in all three apps (branch `fix-table-exit-object-sizes`; D1330–D1334 used) | 2026-11-20 | open |
| D1350–D1369 | bug fixes: stale regression and end-to-end tests, the caret at the edges of a composes text, dragging an object to another paragraph (branch `fix-stale-tests-caret-drag`; D1350–D1352 used) | 2026-11-20 | open |
| D1370–D1389 | SEC-12: the first administrator needs a setup code on every server, the desktop apps hand it over, resetting and naming administrators at start (branch `sec-12-setup-code`; D1370–D1376 used) | 2026-11-20 | open |
| D1390–D1409 | bug fixes after SEC-12: the red CI, the keys of dialogs on the grid and the slide, the arrow keys of composes objects (branch `main`; D1390 used) | 2026-11-21 | open |
| D1410–D1429 | glossary session: domain notions and what follows from them, starting with the number format of a cell (glossary.md; D1410–D1413 used) | 2026-11-21 | open |
| D1430–D1449 | architecture improvements and the glossary words in the code: one asset store in the object layer, one web document session (with CODE-75), then the renames of E1.18 (branch `architecture-improvements`, merged; D1430–D1433 used); the remaining renames of E1.18, part, ai and proposal (branch `e1-18-remaining-names`; D1434 used, D1435, D1436 and D1437 are the ai, D1438 the references in the chat, D1439 the proposal slice, D1440 `state.restoreProposal`; tag → keyword and "line" → branch in the history messages are a later round) | 2026-11-21 | open |
| D1450–D1469 | the E2E guard: every spec runs somewhere or says why, and a computer runs the browser scripts CI runs (E11.8, PROC-40, PROC-50, PROC-46, PROC-48, PROC-51, CODE-17, step code of E1.13; branch `e2e-guard`) | 2026-11-22 | open |
| D1470–D1489 | E6.31 Slides in computes: the slide in the core, two collections and one tab order in computes, a chart as a slide, Move to Slide, the chart names of E1.18 (branch `e6-31-slides-in-computes`) | 2026-11-22 | open |
| D1490–D1509 | E7.11 Claude as an AI provider: the provider choice and key in the server settings, the owners' consent kept in the document file, what the chat says about who answered, the Preferences menu (branch `e7-11-claude-provider`) | 2026-11-22 | open |
| D1510–D1529 | CODE-78: a refusal of the models reaches a person in her language, typed refusals in the core and the apps (branch `code-78-translated-refusals`) | 2026-11-23 | open |
| D1530–D1559 | E10.4 Templates, layouts and placeholders, with E10.5, E10.22, E10.23 and E10.27: the layout model, the offer, the template as an export, the server's templates, the layout editor (branch `e10-4-templates-and-layouts`, D1530–D1547 used; the design is in notes/creates-templates-architecture.md) | 2026-11-23 | open |
| D1560–D1579 | E7.2 Skills and persona per app, with CODE-80 (what a remote provider is first sent), CODE-81 (doubled braces in the prompts) and CODE-82 (an empty answer, Claude's answer length) (branch `e7-2-skills-and-persona`; D1560–D1568 used; the design is in notes/e7-2-architecture.md) | 2026-11-23 | open |
| D1580–D1599 | E7.12 AI action catalog: the catalog of what a person can do per app, the checker and its rules, the ai's seeing, and the first gaps closed (lists in composes, turning in creates; UX-76, UX-77) (branch `e7-12-ai-action-catalog`; the design is in notes/e7-12-architecture.md) | 2026-11-24 | open |
| D1600–D1619 | Menus in all three apps and all clients: the workbook `notes/claudia-menus.xlsx` against the apps (phase 1 audit, notes/menu-audit.md), the rebuild to the workbook, and menus that show only what fits the context (branch `menus`; D1600–D1619 used) | 2026-11-25 | open |
| D1620–D1639 | E8.5 macOS installer: a person's apps use only her own server (Private on this computer), the service as a place of its own (Shared on this computer), the macOS package, its launcher, service and uninstaller (CODE-99, CODE-100; branch `mac-installer`; the design is in notes/e8-5-architecture.md) | 2026-11-25 | open |
| D1640–D1659 | Menus, second block: what a viewer may copy, the owner's answers on the mock-ups of menus that show what fits, and the architecture of the menu rebuild, and the bugs of slices 4 and 5 (branch `menus`; D1640–D1656 used) | 2026-11-25 | open |
| D1660–D1679 | test quality: no flaky tests (PROC-63 to PROC-66: the time-coupled tests, the sleeps in the tests, the wall-clock performance check, the environment-bound LibreOffice check) and tests that assert outcomes and contracts, not implementation details (coding standards §2), then PROC-67, PROC-68, PROC-69, CODE-106, PERF-14 (branch `test-quality`, merged; D1660–D1663 used) | 2026-11-25 | open |
| D1680–D1699 | one server, three apps, desktop and browser: a window's check of a server that runs all apps, `?app=` preselects the kind of a new document (CODE-108, E3.12; branch `code-108-multi-app-connect`; D1680–D1681 used) | 2026-11-29 | open |
| D1700–D1719 | rotation drawn and printed alike: one bounding box for print and editor, composes objects placed in text order, the layout reads the wire's `ref`, containers print, a turned sheet object prints whole, the container source editor upright (E10.31; UX-51, CODE-115 to CODE-118; branch `rotation-drawn`) | 2026-11-30 | open |
| D1720–D1739 | rotation through the office files: a kept file's turn and place change only where the person changed them, pptx and odp read a turned object alike, flips and turned charts reported and kept (E10.32; CODE-119 to CODE-126; branch `rotation-files`) | 2026-11-30 | open |
| D1740–D1759 | E10.33 to E10.35: stack order of objects (Arrange, the objects list), groups in creates (the drop in the list, copy and paste of any object, pptx and odp groups) and the names of objects (E10.1; CODE-135; branch `e10-1-order-and-groups`; the design is in notes/e10-1-order-and-groups.md; D1740–D1757 used) | 2026-12-01 | open |
| D1760–D1779 | UX-103: the print preview narrows the menus to printing (a `preview` reason and an allow-list marker in the fits), its pages are frozen at the state it was opened in, and the page refuses edits while it is open (branch `ux-103-print-preview-menus`) | 2026-12-01 | open |
| D1780–D1799 | UX-104: whatever ends a composes text, the caret can go past it (floating objects, tables, a table of contents), Enter keeps a floating object where it is, a click below the end of any text, and a table put into an empty last paragraph uses it up (branch `ux-104-end-of-text`) | 2026-12-01 | open |
| D1800–D1819 | E3.13 slice d: Get open fonts from font sources — the shipped list of font sources (Google Fonts at a pinned commit, Liberation), Get by any editor for the families a document asks for, one Get per family, the server's switch and limits, a got font as a font collection of its own, removing a font collection deletes its copies too (branch `font-sources`) | 2026-12-01 | open |
| D1820–D1839 | E3.17 One office format interface; import and export on the worker pool: `OfficeFormat` and its six adapters in the new package `claudia-office-io`, late answers in the protocol, one export at a time per person, the exit record when the file reaches the window, one rule for what a patched or fresh file reports (CODE-107, CODE-109, CODE-149, CODE-150, PERF-15, PERF-16; branch `e3-17-office-formats`) | 2026-12-01 | open |
| D1840–D1859 | E17 Writing tools (map `notes/e17-wayfinder/`): glasses and glosses, language apart from style, the document-specific dictionary, the language packages and their sources, the pluggable language detector, the server's theme file (branch `e17-wayfinder`) | 2026-12-02 | open |
| D1860–D1879 | E6.33 Charts in claudia: the catalogue of chart kinds, format 2 with subplots, channels, the live preview and its panel, the colours of series, the conformance suite (#605 first; branch `e6-33-charts`; D1860–D1866 used; #606 slice D, branch `e6-33-move-to-sheet`: D1867–D1869 used; slice A, branch `e6-33-channels`: D1870–D1877 used; slice C: D1878, D1879) | 2026-12-02 | open |
| D1880–D1899 | E3.15 Module workers and offloading: one process per open document, its helper (the DocumentExecutor), keys, stale results, heavy formulas off the loop, the AI host, the supervisor and its limits (#617, #683; grilling of 2026-12-04; branch `e3-15-crash-isolation`; D1880–D1898 used) | 2026-12-04 | open |
| D1900–D1919 | Object invariants for every pilot kind in all three apps: the shared test library of the invariants, the kept file in all three apps, copy and paste as an invariant (`specs/invariants/`; branch `invariants-test-lib`; first meant D1880–D1899, which `e3-15-crash-isolation` has) | 2026-12-04 | open |
| D1920–D1939 | E6.33 #606 slice B: the chart kinds line, area and scatter on the reader and binder of slice A; gaps, names at the ends of lines, their files and recordings (branch `e6-33-channels-build`; D1920–D1925 used); slice C, series colours from name cells, on the same branch: D1926 onwards (D1926–D1928 used); first reserved as D1880–D1899, which E3.15 has, and renumbered when merged into main | 2026-12-04 | open |
| D1940–D1959 | E6.33 #607: the chart kinds pie, histogram, box and heatmap, Excel's newer charts, pictures of charts sent by the window (branch `e6-33-pie-histogram-box-heatmap`; D1940–D1944 used) | 2026-12-05 | open |
| D2001–D2100 | the bug eater: every batch of `bugtracker.md` fixes, the architecture track and the domain-language renames worked from `notes/bug-eater.md` (owner's rule of 2026-11-24: all bug-eater decisions above D2000; first branch `batch-1`; numbers handed out in order across batches; D2001–D2018 used by batches 1 to 7; D2019–D2020 reserved for PROC-79 and PROC-80 on branch `proc-79-80-e2e-reporting`; D2021–D2022 used by batch 8 (PERF-17, PERF-18, PERF-21) on branch `batch-8`; D2023–D2024 used by batch 9 (kept office files keep what they had: CODE-134, CODE-138, CODE-145, CODE-146, CODE-147, CODE-105, UX-107) on branch `batch-9`; D2025 used by batch 10 (CODE-164) on branch `batch-10`; D2026–D2028, reserved by batch 9 and not used, are handed out next) | 2026-11-24 | open |

## Never to be used

| Numbers | Why |
|---|---|
| D136–D140 | left empty by the second renumbering pass (2026-11-07) |
| D162–D167 | the server-settings round's first numbering, moved to D170–D175 when it was merged; an old citation of D163 lived on in the code until 2026-11-10 |
| D183–D199 | skipped on purpose by the colour-roles round, so no live branch could reach them |
