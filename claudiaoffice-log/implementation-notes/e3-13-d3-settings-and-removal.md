# E3.13 slice d, d3: Server settings ▸ Fonts: the switch, the space line and its limit; removing deletes for real

Branch `font-sources-d3` (from `font-sources`), 2026-12-02. Taiga #679. Decisions D1803, D1804, D1805; board
`notes/mockups/fonts-11-get-from-a-font-source.png`, panel E.

## What changed

| Layer | Where | What |
|---|---|---|
| Fonts package | `claudia_fonts/collection.py` | `CollectionRecord.got`: got on request from a font source (D1804); written as `"got": true` only when true, read back (format 1 stays: an optional field). |
| Fonts package | `claudia_fonts/adding.py` | `add_collection(..., source="", version="", got=False)` (keyword-only). `added_by` was never required and stays so: a got collection gives `""`. `rename_collection` copies the record with `dataclasses.replace`, so it keeps `got`. |
| Fonts package | `claudia_fonts/webfonts.py` | `WebFontCache.forget(sha256)`: deletes `<sha256>.woff2` if it is there; refuses anything that is not a hex SHA-256. |
| Server | `server_settings.py` | `ServerSettings.fonts` = `FontSettings(get_open_fonts=True, got_fonts_limit=2 GiB)`, saved with the other settings; `checked_got_fonts_limit` refuses anything that is not a whole number of at least 100 MiB, in words. |
| Server | `fonts.py` | `FontService.got_bytes()` (the font files of every collection whose record is `got`), `FontService.forget_copies(hashes)` (forgets each copy no font of the catalogue has any more), `font_files_of(collection)`. |
| Server | `hub.py` | `Hub.open_documents_asking_for(families)`: documents loaded **with a person's window on them** whose styles ask for one of the families (`model.requirements().fonts`, the rows of Fonts…), case-insensitive. |
| Server | `admin_fonts.py`, `admin_api.py` | `GET /api/admin/fonts` + `getting {on, limit, used}`, a card's `got` and `version`; `PATCH /api/admin/fonts/getting {on?, limit?}` (answers the page; `changed["fonts"]`); `GET /api/admin/fonts/collections/{id}/removal` → `{files, bytes, open_documents}` (all apps); `DELETE` hashes the collection's font files, removes it, reads the fonts again and forgets the copies no other font shares (every removal). `font_admin_routes` takes a `FontsPageServer` (settings, save, open documents). |
| Web | `lib/admin-fonts.ts`, `lib/admin-api.ts` | words: `spaceLine`, `spaceSize`, `spaceShare`, `limitFromMegabytes`, `collectionSource`, `collectionMeta` for a got card, `removalTitle`, `removalWords`, `removalDeleted`; calls `changeGetting`, `fontCollectionRemoval`. |
| Web | `components/AdminFonts.vue`, new `components/RemoveCollectionDialog.vue` | the switch with its line, the space line with a bar (`aria-hidden`; the line says it in words) and Change limit… (a `PromptDialog` in MB); a got card's "Got on request, <date>." and "from <version>"; Remove collection… asks the server what it deletes first and opens the dialog (Cancel focused, `.btn.danger`). It replaces the old confirmation for every collection. |
| i18n | `po/*`, `web/public/i18n/*.json`, `.mo` | the new strings, German written by hand; the old removal sentence is gone. |
| Tests | `test_fonts_collection.py`, `test_fonts_adding.py`, `test_fonts_webfonts.py`, `test_server_server_settings.py`, new `test_server_admin_fonts_getting.py`, new `web/tests/admin-fonts-getting.test.ts`, E2E `tests/e2e/specs/test_fonts_get_settings.py` + `fonts_get_settings_steps.py` | E2E binds the four d3 scenarios one by one (`scenario(...)`); `fonts-get.feature` stays in `NOT_BOUND_YET`. |

## For d2 (the contract)

- Read the switch and the limit as `settings.fonts.get_open_fonts` and `settings.fonts.got_fonts_limit` (bytes) on the
  server's `ServerSettings` (`AdminContext.settings`); the bytes used as `FontService.got_bytes()`.
- Add a got collection with `add_collection(root, files, catalogue, name="Lato · Google Fonts", licence=...,
  redistributable=True, added_by="", added=<date>, source=..., version=..., got=True)` inside `admin_fonts._change`
  (one change of the catalogue at a time, then `reload`).
- **Edge case 22** (a removal while a Get of the same family runs): the comment above the `removal` route in
  `admin_fonts._collection_routes` marks where the Get register hooks in: `removal` may say that a Get runs, `remove`
  waits for it before `_change`, then the page asks again with the new count. Nothing of it is built here.
- The E2E step `an editor of "report" who opens Fonts… sees no Get and no "Get all"` looks for any button whose
  accessible name starts with "Get" in Fonts…; `"report" shows Lato missing, with Get` checks *Missing* only: d2 adds
  the Get check there.
- German for the Get button is d2's; the removal words say „Holen“ for it.

## Assumptions

- "Documents open now" are documents loaded on the server with at least one person's window on them (the ai's
  connection does not count); a document closed a moment ago and not yet unloaded does not count.
- The count is of documents whose styles ask for one of the collection's families, even when another collection has
  the family too (then it is not really lost); the brief's rule, kept simple.
- "N font files (X MB)" counts the `.ttf`/`.otf` files in the folder, used or not; the space line counts the same
  files of got collections (not `collection.json` or a licence file).
- MB and GB are binary (MiB, GiB): 2 GB = 2·1024³ bytes, 100 MB = 100·1024² bytes; the page writes "MB"/"GB" as the
  board does. A size below 10 MB has one decimal, and never "0.0 MB" for a few bytes.
- A got collection's card says "Got on request, <added>." (with a full stop, like its siblings) and "from <version>".
- Change limit… is a small dialog in megabytes (the page's `PromptDialog`); the server's refusal below 100 MB is shown
  as the page's error.
- Removing "offers Get again" only for a got collection while getting is on.
- A WOFF2 copy is forgotten when no font **in the catalogue** has the same hash; a replaced duplicate elsewhere is not
  served, and its copy is made again if it is ever used.

## Known limits

- The settings page loads a preview font of every family as WOFF2 when it opens; the server makes each copy in
  seconds (PERF-09) and the browser queues a change of the page behind those requests, so the first change after
  opening the page can take several seconds (bug reported with size 3).
- The E2E world makes the server read its fonts again after a got collection is written to its disk by adding and
  removing a scratch collection through the settings; d2's real Get makes that unnecessary.

## What could not be run

- Firefox (CI runs the `@firefox` scenarios); here only Chromium.
- The GTK and Neutralino shells: the page is the same web page they show.
