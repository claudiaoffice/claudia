# A turned object drawn and printed alike (E10.31, branch `rotation-drawn`)

UX-51, CODE-115 to CODE-118; decisions D1700 to D1708; spec `specs/objects/turning-drawn.feature`; architecture:
section "Workstream A" of `notes/rotation-drawn-and-files-architecture.md`. Base: `main` at `5fbc528`.

## What changed, by bug

| Bug | Cause | Fix | Proof |
|---|---|---|---|
| CODE-115 | Composes handed the server's objects (`ref`) to the layout, which looked for `shape`/`image`; `printExtras` hid every failure. | The layout's objects are the wire form; `drawnOf(o, assets)` in `layout/src/apps/objects.ts` finds outline, picture, container drawing or chart picture by kind (D1701). Composes prints from its session; only the tables are fetched (`printTables`). | `layout/tests/composes.test.ts` "reads what an object draws from its ref…", `web/tests/print-setup.test.ts` "passes the objects the session holds…"; scenario "Everything I put into a text is printed…" |
| CODE-116 | `layoutText` placed every wrapping object from the text laid out without any. | Placed one by one in text order, the text settled after each (D1703); paragraphs no new object reaches are kept. Print hangs an object at the top of its character's letters, as the editor does; Page view uses the document's paper and margins. The editor's band is `bandOf`'s. A row the objects push off a page starts the next one (`Slot.newPage` → `Line.newPage` → pagination breaks), and such a paragraph is counted from below the block before it, so the text settles. | "`composes-wrap.test.ts` "places each object where the text with the objects before it puts its character" and "puts a paragraph on the next page when an object leaves it no room", `composes.test.ts` "hangs an object at the top of its character's letters", `wrap-flow.test.ts` "keeps the band print keeps"; scenario "Everything I put into a text…" (each object within 2 pt of Page view) |
| CODE-117 | Only creates looked up a container's picture; a container without one was dropped silently. | `drawnOf` reads `containers` in every app; a container not drawn yet is named (D1702); the reasons are translated (D1708). | `creates.test.ts` "prints a container as the picture it shows, and names one…", `print-sheets.test.ts` "gives the containers…", `print-note-reasons.test.ts`; scenarios "A container prints as its drawing", "A container that was never drawn…" |
| CODE-118 | Computes kept only the unturned frame for the used range, `hasInk`, the page test and the cut. | `Prepared.objects` has `rect` (frame) and `bounds` (`turnedBounds`); the used range, ink and pages take `bounds` (D1706). | `computes.test.ts` "turned (CODE-118, D1706)"; scenario "A turned object on a sheet prints whole" |
| UX-51 | Print and editor took the unturned w × h for the wrap; the editor's float could not rise above its paragraph and its top margin pushed earlier lines down. | Print: `standing` keeps a frame and the turned box, the box makes the band, the reach and the margin clamp (D1704). Editor: `measureFloats` uses the turned box and `bandOf`, hangs the float in the paragraph where the band starts and shapes it with `shape-outside` (D1705); `floatBox`/`objectRect` keep the turned box in the column. | `composes-wrap.test.ts` "a turned object (UX-51…)", `wrap-flow.test.ts`, `text-object-layer-layout.test.ts`; scenarios "The words give way…", "A turned object that reaches above its paragraph" |

Also: one box function (`layout/src/display/turning.ts`, D1700; the web re-exports `turnedExtent`), pinned to
`claudia_core.turning` by `layout/tests/turning.test.ts`, which reads the Python table and cases (the must-not-break
test of E10.31). The container's source editor is turned back upright over the turned container
(`ContainerEditor.vue`'s `turn`, D1707).

## Measurements

- Placing objects in text order settles the text once per object. Without keeping the paragraphs no new object reaches,
  40 objects in 77 pages took 16 s; with it about 1.7 s; 100 objects in 87 pages 3.9 s. `main` takes 1.3 to 1.5 s for
  the same, but does not settle (its preview says "the text round the objects did not settle" from 10 objects on);
  this branch settles all three. Guard: `layout/tests/perf.test.ts` "places 40 objects…" (< 8 s).
- A picture turned by 30° in the third paragraph stands 0.3 pt from where Page view shows it (before: 3 pt, and other
  line breaks, because Page view was a Letter page).

## Assumptions

- The print preview is not laid out again when only an object changes (the owner: frozen on purpose). `textSource`'s
  `watched()` is unchanged; a layout started for another reason takes the objects as the session holds them then.
- `printExtras` became `printTables`, which now reads only the tables: the name says what it does.
- An object hangs at the top of its character's letters (line top plus half the leading), as the browser measures a
  character; for a title whose letters reach above its line, the box is then kept inside the top margin.
- Page view takes the document's paper, the way it lies, and its margins (it was a fixed Letter page): needed for the
  2 pt of CODE-116's acceptance. In a window narrower than the paper it is narrowed (and its lines break differently).
- The hyphenation reasons lose ", so words are not hyphenated": the note's kind says that.
- The step code's comparisons: the corners of the turned frame from the screen's element and from the preview's
  drawing, carried to page points by the drawing's own transforms; the PDF against the preview by rasterising both,
  one pixel a point, and asking that 90 % of either's ink in 2 pt cells meets the other's within a cell.

## "Use it before delivery"

The scenarios of the feature (`tests/e2e/specs/test_turning_drawn.py`, 40 in Chromium) and a journey script outside the
repository (`/tmp/drawn-check/use-it.cjs`, on a server with Latin Modern) in all three apps: turned text boxes, shapes,
pictures and containers on screen, in the preview and in the PDF (rasterised and looked at); composes in Flow and Page
view with four objects and a picture turned by 90°; computes with a picture turned by 30° and a container; the empty
container's note in German. No console errors.

## What could not be run

- **Firefox**: not installed in this workspace; the `@firefox` scenarios ran in Chromium only.
- **The desktop clients** (GTK, Neutralino): not run here; they show the same web page and hand the same PDF to the
  system's viewer (D502), so their print was not run.
- **The server's compiled catalogue** (`packages/claudia-server/src/claudia_server/locale/de/LC_MESSAGES/claudia.mo`)
  is not rebuilt: that folder belongs to the other workstream. `scripts/check_debt.py`'s "mo compilation server" fails
  until `uv run python scripts/compile_mo.py po/de.po de --locale-dir packages/claudia-server/src/claudia_server/locale`
  is run (one command, no hand edits).
- **Red before green in the browser**: the scenarios were written against this branch; their failures on `main` are
  the survey's of 2026-11-30 (`main` at `b49fe65`), not a run of this step code there. The unit tests were red first.
- **LaTeX in the spec runs** needs Latin Modern: the step module gives its server this computer's (`kpsewhich`); on a
  computer without TeX the container scenarios skip with the server's words.

## Found on the way (not logged; sizes and suggested ids in the report)

- Page view was a Letter page with an inch of margin whatever the page setup (fixed here, it blocked CODE-116).
- Print hung objects at the line's top, the editor at the letters' top (fixed here, same reason).
- A paragraph an object pushed off a page was printed on that page, under the object, and the text "did not settle"
  (found in "use it before delivery"; fixed here: pagination did not know of a row the objects put on the next page).
- An editor float with a top margin pushed the lines before it down (D1068's limit 2; fixed with D1705).
- The preview says "An object cannot be printed: …" for the `pages` and `wrap` notes, which are not about an object.
- Computes' container editor on a sheet is still turned with its container (out of D1707's scope: an open question).
