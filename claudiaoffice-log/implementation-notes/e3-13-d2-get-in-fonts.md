# E3.13 slice d, d2: Get and Get all in Fonts… (D1800, D1802, D1803, D1804, D1807, D1823)

Branch `font-sources-d2` (from `font-sources` at 743557e9, which holds d1 and d3), Taiga #678. Board
`notes/mockups/fonts-11-get-from-a-font-source.png`, panels A–D; architecture `e3-13-architecture-slice-d.png`, middle
column. `specs/fonts/fonts-get.feature` is bound as a whole now (`tests/e2e/specs/test_fonts_get.py`); its
`NOT_BOUND_YET` entry is gone.

## What changed

| Layer | Where | What |
|---|---|---|
| File writer | `claudia_file_writer.download(..., hosts=)` | only those hosts are reached, a redirect included (D1803). |
| Fonts package | `add_collection(..., licence_file=)` | a got collection keeps `OFL.txt`/`LICENSE` beside its fonts (D1804); a name that could leave the folder or replace a font or the record is refused. |
| Fonts package | `windows_family(family)` | a family Windows or Office supplies, by name (the row's "Microsoft's font" note, D1806). |
| Fonts package | `collection_folders` | skips a hidden folder: `add_collection`'s staging folder left by a server that stopped mid-add. |
| Fonts package | `claudia_fonts.testing` | `write_font_sources(folder, google=, liberation=)` and `served_from(folder)`: a git-tree "Google Fonts" and a release-archive "the Liberation fonts" whose files lie in a folder, for the unit tests and the E2E server. |
| Server | new `font_getting.py` | `FontGetter` (one per server, made by `create_app` beside `ServerFonts`): `on`, `limit`, `offer(family)`, `get(family, listener)`, `settled(families)`; the register (one entry per family, casefold; a second asker waits on the first and hears its progress as `waiting`); `get_family` in a thread with `source_download(source)` (16 MB a file, the source's hosts); 64 MB a family (not offered beyond); `space-full` before any download when the fonts got so far, the Gets running and this one would pass the limit; files another collection holds (same SHA-256) are not added again. |
| Server | `admin_fonts.add_got` | adds the got family through `_change` (the settings' lock): "Lato · Google Fonts", licence from the list, *Anywhere*, `added_by=""`, today, source URL and version, `got=True`, its licence file. `remove` waits for `gets_settled` (edge case 22), wired in `admin_api._fonts_page_server`. |
| Server | `document_fonts/getting.py`, `methods.py`, `fonts.py`, `rows.py` | `get_fonts families:list base:revision?` (write, late, all three apps; never the ai); `DocumentFonts.to_get`, `DocumentFonts.got_step`, `getting.got_summary`; rows' `source`, `source_size`, `windows_family`, and the answer's `getting {on, limit}`. |
| Server | `protocol.Context.font_getter`, `HostedDocument(font_getter=)`, `Hub.font_getter`, `EVENTS`, `audience.EVENT_RULES` | the getter reaches a document's methods; `fonts_getting` is documented and shaped as content (a viewer's rows show it too). |
| Web | `lib/fonts-in-document.ts` | `rowActions` puts `get` first on a row with `source`; `getName`, `sourceNote`, `getAll` (≤ 20, the line by source with "about N MB"), `gettingWords` (progress, waiting, done, the four failures, `left-out`), `windowsNote`, `FontGetting`, `GETS_AT_ONCE`. |
| Web | `lib/base-session.ts`, `components/FontsDialog.vue` | `state.fontsGetting` from `fonts_getting` (heard with the dialog closed; emptied on a reload); `getFonts` (not queued behind typing: it answers late); Get (iris, accessible name "Get Lato from Google Fonts"), Get all under the sentence, the row's words in an always-present `role="status"` with a bar (`aria-hidden`), Get and Add font… inactive while got, `aria-describedby` to the words. |
| i18n | `po/*`, `web/public/i18n/*`, `.mo` | 23 strings, German by hand; Get is „Holen“, as in d3's removal words. |
| Tests | `test_server_font_getter.py`, `test_server_font_getting.py` (the `@unit` scenarios by name), `test_fonts_adding.py`, `test_file_writer_pinned.py`, `web/tests/fonts-get.test.ts`; E2E `fonts_get_steps.py`, `test_fonts_get.py`, `tests/e2e/font_sources/sitecustomize.py` | see below. |

## How other windows hear a Get

The pin step is applied in the late work, outside `Connection.handle`: `Document.execute` publishes its events to
`HostedDocument._on_event`, which delivers them to every window (through the gate, as any step's), so every window gets
`font_pins` and `command`. `fonts_getting` goes through `ctx.broadcast`; it is not ephemeral, so `done` reaches a window
after the step's own events.

## The E2E world

`studio_server_running()` writes a fake list (`write_font_sources`) into `<folder>/font-sources` and starts the server
with `tests/e2e/font_sources` on its `PYTHONPATH` and `CLAUDIA_E2E_FONT_SOURCES` set: that `sitecustomize` makes
`FontSources.shipped` the test's list and `claudia_file_writer.download` answer from the folder (as `tests/e2e/disk`
does for the disk; the server has no switch for it). Its `orders` file makes downloads `slow <s>` or `unreachable`.

## Assumptions (and accepted defaults of EDGE-CASES.md relied on)

- Rows 19 (no Get over 64 MB; the row has no "too large" words of its own, `source` is just `null`), 20 (partial
  success, one line), 21 (a running Get finishes; the buttons go when the rows are asked for again), 22 (`remove`
  waits for a running Get of the collection's families; the page is not asked to look again: such a Get cannot be
  running for a family the server already has, so the wait is for the moment between the add and the end of the Get),
  23 (the ai is refused `forbidden`), 25 (no folder: no Get), 27 (redo pins again, nothing downloaded).
- A row *as written* without a pin may be got (only pinned): another document got the family since the page looked
  (D1802). A pinned row (kept, as written, other version) is refused.
- Get all gets its families at once (each a thread); several Gets may pass the space check together only by what the
  register already counts.
- The `fonts_getting` event also carries `source` (the row says "got from Google Fonts just now" after its own row has
  lost `source`).
- Rows beyond 20 say "This document has asked for 20 fonts at once. Get the others in a moment." after Get all
  (`left-out`, the board's panel C line); the next Get all offers them.
- The collection records the font source's URL (the commit's tree), not the family's folder.
- "about 2.9 MB" sums each family's download; two families of one release archive count it twice, as they download it
  twice.
- The GTK and Neutralino clients show the same web dialog: nothing native changes (checked: no client code reads the
  rows or the events).

## Known limits

- A document whose last window closes during a long Get could be unloaded (`idle_unload`) before the pin step; the
  step would then go to a document no longer hosted. Not reached by any test (size 3, logged in the report).
- The getting state of a window is emptied on a reload; a Get that only waits on another document's archive download
  says nothing again until it ends.
- A staging folder left by a server stopped mid-add is ignored, not deleted.

## What could not be run

- Firefox (CI runs the `@firefox` scenarios); here only Chromium.
- The GTK and Neutralino shells; they show the same web page.
- The real Google Fonts and Liberation hosts: every test uses a fake font source; the shipped list still has Google
  Fonts only (d1's note).
