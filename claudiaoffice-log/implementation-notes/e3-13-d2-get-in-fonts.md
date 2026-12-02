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

## After the review of the slice (d1–d3)

| Finding | What it became |
|---|---|
| Style-linked names never pinned | `claudia_fonts.linked_families`; `Here.server_of` finds "Open Sans Light" in Open Sans, so the pin and the row follow the family the source answered for. |
| Families with a file over 16 MB failed as `unreachable` | `MAX_FILE_BYTES` (one cap, also the starter set's), `SourceFamily.largest_download`/`fits`, `get_family(max_file_bytes=)`; `FontGetter.find`/`fits`/`offer`; the row's `too_large` and "too large to get from a font source (… MB)"; `get_fonts` refuses it in words. |
| "Waiting" in a second window of the same document | `FontGetter.get(..., document)`: `waiting` only when the running Get is another document's; a second Get of one document pins nothing twice (`got_step` leaves out a pin already so). |
| Get all from one source | "got 3 fonts from Google Fonts for Studio server: Lato, Roboto and Lora" (D1802); several sources keep the board's form. |
| One "the server's fonts changed" | `FontService.watch`/`changed`, called after every change of the catalogue (settings, Add to server…, a Get) and of the getting settings; `create_app` sends the ephemeral `server_fonts_changed` to every open document of every app (`Hub.tell_open_documents`); the session counts it as a fonts change, so Fonts… and the notice on opening (now watching too) ask again. Edge case 21, the stale notice and d3's removal bug. |
| Edge case 22 | `FontGetter.removing(families)` holds them: Gets of them end first, a Get asked for meanwhile waits for the removal. `DELETE` carries `{removal}` as shown; when it changed, 409 `Refused` with the new counts, nothing removed; the dialog shows them with why and asks again. |
| Exceptions in the Get thread | anything but `GetRefused` is logged and becomes `server-error`; the web says it in its own words (and any unknown code so). |
| Loop closed under a Get thread | `tell_soon` ignores a closed loop. |
| Hash-less git-tree file | refused when the list is read (`Delivery.checks_each_file`, `folder_of`: no `isinstance` switch in `lock`). |
| `to_get` | docstring and code: Missing/Stand-in (pinned or not) and unpinned As written may be got; Kept, Other version and pinned As written are refused. |
| Blocking walks on the loop | the space check runs in the Get's thread; the settings page, the removal's walk and forgetting copies in threads. |
| i18n | sizes through `lib/sizes.ts` (`Intl.NumberFormat`, "1,5 GB"); lists through `listed()` (`getAll`, `removalWords`); history lines stay English by D1060 (see below), built from named templates and `i18n.listed_in_english`. |
| Public surface | `font_getting` uses only `claudia_fonts.__all__` (`Download`, `MAX_FAMILY_BYTES`, `MAX_FILE_BYTES` exported; codes are `GetRefused` attributes). No shared error hierarchy exists (coding standards §6 is *Planned*): noted on `GetRefused`. |
| Duplication | one per-file cap, one `SHA256_HEX`, starter uses `sha256_matches`, one size formatter on the web, `at_once` from the server's `getting`. |
| Names | `adding.any_file_from_windows`; no `Several` alias. |
| Accessibility | row ids by index (`getting-<n>`), one polite live region for the dialog's progress (`gettingAnnouncement`), `fontGettingOf` checks the event's payload. |

**Not done as asked, on purpose:** history lines are not translated. D1060 decides that history lines are English,
like every step's summary, whatever the page's language (the decision log comes before the coding standards); there is
no mechanism that translates summaries. They are named templates now, not sentences built from pieces.

## Assumptions (and accepted defaults of EDGE-CASES.md relied on)

- Rows 19 (no Get over 64 MB or with a download over 16 MB), 20 (partial
  success, one line), 21 (a running Get finishes; the buttons go at once, `server_fonts_changed`), 22,
  23 (the ai is refused `forbidden`), 25 (no folder: no Get), 27 (redo pins again, nothing downloaded). Row 19 now says
  "too large to get from a font source (… MB)"; row 22 asks again with the new counts (above).
- A style-linked row ("Open Sans Light") is pinned to every file of the family (Open Sans); which weight draws it is
  the style's.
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
