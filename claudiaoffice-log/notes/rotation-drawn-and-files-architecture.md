# Rotation, the rest: drawn and printed alike (E10.31), and through the office files (E10.32)

**Status:** agreed with the owner 2026-11-30 (answers at the end). Built on `backlog` at `4ccd13a` (`main` at `b49fe65`).
Scenarios: `specs/objects/turning-drawn.feature`, `specs/objects/turning-files.feature` (approved 2026-11-30).
Two workstreams, two branches, two agents; they touch disjoint files (the one shared file is `claudia_core/turning.py`,
see "Where the two meet").

## Workstream A · E10.31 · branch `rotation-drawn` · D1700–D1719

### What is wrong, in one sentence each (from the code)

| Bug | Cause |
|---|---|
| CODE-115 | The wire sends an object's asset as `ref`; creates and computes map it to `shape`/`image` before printing, composes does not (`print/document.ts`), so `drawObject` finds neither. |
| CODE-116 | `layoutText` places every wrapping object from the text laid out *without any* object; the editor (`measureFloats`) places them in text order with the earlier ones in place. Nearby anchors overlap and merge into one band. |
| CODE-117 | A container's picture lives in `state.containers[ref].image`; only creates looks there. `drawObject` drops a container without a picture silently. |
| UX-51 | Print (`standing`, `exclusionsOn`, `reached`) and the editor (`objectRect`, `floatFor`) use the unturned `w`×`h`. The editor's float also cannot rise above its own paragraph (a CSS float only shortens lines after it). |
| CODE-118 | Computes' `prepare` keeps one `rect` per object, the unturned frame, and uses it for the used range, `hasInk`, the page test and the clip. |
| (scenario) | A container's source editor sits inside the turned element, so it is turned; the approved scenario wants it upright. |

### Where things go

```mermaid
classDiagram
    direction LR
    namespace layout {
        class turning_ts["layout/src/display/turning.ts (new)"] {
            +turnedExtent(w, h, rotation)
            +turnedBounds(frame, rotation) Rect
        }
        class objects_ts["layout/src/apps/objects.ts"] {
            +drawObject(o, frame, ctx)
            +drawnOf(o, assets) ~resolves ref by kind~
            note: "its container has not been drawn yet"
        }
        class composes_ts["layout/src/apps/composes.ts"] {
            +layoutText(doc)
            -placeInTextOrder(objects) ~new~
            -standing(o) frame + bounds
            -exclusionsOn(page) uses bounds
        }
        class computes_ts["layout/src/apps/computes.ts"] {
            Prepared.objects: rect, bounds, item
            usedRange / hasInk / page test use bounds
        }
        class exclusions_ts["layout/src/flow/exclusions.ts"] {
            +bandOf(exclusion, column)
        }
    }
    namespace web {
        class web_turning["web/app/lib/turning.ts"] {
            re-exports turnedExtent from layout
            keeps nudgeInto, snapTurn, …
        }
        class wrap_flow["web/app/lib/wrap-flow.ts"] {
            +measureFloats(hung) bounds, bandOf, host paragraph
        }
        class print_document["web/app/lib/print/document.ts"] {
            +textDocument(session state) ~like slideDocument~
        }
        class sheet_document["web/app/lib/print/sheet-document.ts"] {
            picturesOf / slideObjectsOf pass containers
        }
        class layer["TextObjectLayer.vue / SlideCanvas.vue / SheetGrid.vue"] {
            ContainerEditor upright, over the turned object
        }
        class preview["PrintPreview.vue"] {
            note reasons translated
        }
    }
    composes_ts --> turning_ts
    computes_ts --> turning_ts
    composes_ts --> exclusions_ts
    composes_ts --> objects_ts
    computes_ts --> objects_ts
    web_turning --> turning_ts
    wrap_flow --> turning_ts
    wrap_flow --> exclusions_ts
    print_document --> composes_ts
    sheet_document --> computes_ts
```

**Why there.**

- **One bounding box, in the layout library.** Print and the editor must agree to 2 pt. Today there are three sine
  tables (`web/app/lib/turning.ts`, `layout/src/display/angles.ts`, `claudia_core/turning.py`). `turnedBounds` goes
  next to `angles.ts` and uses its table. The web's `turning.ts` re-exports `turnedExtent` instead of keeping its own.
  The Python one stays, because the server judges a slide's outline (D1022). A digit-identity test pins the two
  together, as the web's test does today.
- **The layout reads the wire form** (proposed, Q1). `drawnOf(o, assets)` turns `ref` into what is drawn by the
  object's kind: a shape outline, an image, a container's picture, or a chart's picture. Each document gets
  `containers`. The layout's input then is what the server sends, as `composes.ts` already claims. The four hand-made
  mappings in `print/source.ts` and `sheet-document.ts` disappear, so a fourth app cannot forget it. The alternative
  is one web function `printedObject(o, state)` used by the four callers: smaller, but it leaves the layout's
  `shape`/`image` fields out of step with the wire.
- **Composes print takes the session's state** (objects, images, shapes, containers), as `slideDocument` does.
  `printExtras` keeps only `tables`. That removes the `.catch(() => [])` that hid CODE-115.
- **One placement rule for composes objects** (CODE-116). Print places the room-taking objects in text order: each
  stands where the text with the earlier ones in place puts it, and its own wrap never moves it. That is what
  `measureFloats` does in the editor. The band geometry is computed once, by `bandOf`. The editor uses it too, which
  removes the one-gap difference between editor and print for "above and below".
- **Room above the anchor paragraph** (owner, Q2 of round 2). The editor hangs the float span in the paragraph where
  the band starts, not always in the anchor paragraph. `measureFloats` returns the host, and `TextEditor.vue`'s
  `wrapSlots` keys on it. Print already lets earlier paragraphs give way.
- **Computes keeps the frame and the box.** `drawObject` still gets the unturned frame, because it turns and clips
  correctly. The used range, `hasInk` and the page test take the box. A box that reaches above row 1 or left of
  column A is cut at the sheet's edge, because the printed part starts at A1 (Q2).
- **The container source editor** leaves the turned element. It opens upright over the object's centre, in the
  object layer of each app. The words of a text box or shape stay edited in place and turned, which already works.
- **Note texts.** The preview puts the layout's English `reason` into a translated sentence. The new note must be
  translated, so the reasons get catalogue entries (I18N in the definition of done).

**Tests, at seams that are used.**
- `layout/tests`: `composes-wrap.test.ts` (order, bounds), `computes.test.ts` (30° and 90°), `composes.test.ts` (wire
  objects with `ref`), and a new `turning.test.ts` (digit-identity with Python).
- `web/tests`: `wrap-flow.test.ts` (bounds, host paragraph), `print-setup.test.ts` and `print-sheets.test.ts`
  (containers).
- E2E: a new `tests/e2e/specs/test_turning_drawn.py` binds the feature. The corner check reads the preview's SVG and
  the PDF; Chromium, with Firefox for the editor scenarios.

## Workstream B · E10.32 · branch `rotation-files` · D1720–D1739

### What is wrong, in one sentence

The patchers decide "changed" in three different ways, and none of them asks what the file holds. On top of that, a
few readers skip a flip or a turn without a loss.

### Where things go

```mermaid
classDiagram
    direction LR
    class core_turning["claudia_core/turning.py"] {
        +turned_extent(w, h, rotation)
        +nudge_into(…)
        +frame_changed(before, after) FrameChange ~new~
    }
    class FrameChange {
        moved: bool
        resized: bool
        turned: bool
    }
    class drawingml["claudia_opc_io/drawingml.py"] {
        +turn_of(xfrm) ~None when flipped, as today~
        +flipped(xfrm) bool ~new~
        +transform_in(sp_pr, cx, cy) ~new: makes a missing a:xfrm~
        +set_turn(xfrm, rotation) ~new: one copy, not three~
        +unflip(xfrm) bool ~new~
    }
    class odf_transform["claudia_odf_io/transform.py"] {
        +transform_of / turned_box
        +own_box(element) ~new~
        +turn_in_place(element, w, h, rotation) ~new~
    }
    class pptx["claudia_creates_io/pptx.py"] {
        _patch_shape: writes place/size/rot only where changed
        _read_turn(shape) ~one for reader and losses~
        flip loss on import and on export
    }
    class odp["claudia_creates_io/odp.py"] {
        _box nudges a turned object in as D1022 says; turn loss when it never fits
        patch: removes a stale svg:x/y or transform
    }
    class docx["claudia_composes_io/_docx_boxes.py, _docx_pictures.py, _wrap.py"] {
        restyle: transform_in + set_turn
        +docx_effect_extent(w, h, rotation) ~new~
    }
    class odt["claudia_composes_io/_odt_boxes.py, _odt_pictures.py"] {
        restyle: turn_in_place (keeps the file's style and centre)
    }
    class computes_io["claudia_computes_io: ods_picture_patch, _charts, _read_back, xlsx/ods chart patch"] {
        ods turn alone keeps the cell offset
        FileObject.turn, lost_turns(held)
        changed chart: written upright, loss reported
    }
    class server["claudia_server/creates.py"] {
        passes the loss log to the pptx patch
    }
    class lo["claudia_test_documents.libreoffice (new)"] {
        +round_trip(path, to) one soffice runner for the tests
    }
    pptx --> core_turning
    odp --> core_turning
    docx --> core_turning
    odt --> core_turning
    computes_io --> core_turning
    core_turning --> FrameChange
    pptx --> drawingml
    docx --> drawingml
    computes_io --> drawingml
    odt --> odf_transform
    odp --> odf_transform
    computes_io --> odf_transform
    server --> pptx
```

**Why there.**

- **One rule, one function.** The owner's rule ("a kept file's turn and place change only when the person changed
  them") becomes `frame_changed(before, after)` in `claudia_core/turning.py`, next to `nudge_into`. What counts as a
  move depends on the anchor:
  - slide anchor: x, y;
  - cell anchor: row, column;
  - paragraph anchor: dx, dy (wrap and gap are not place).

  All ten patchers ask it, so the rule cannot drift per format.
- **OOXML pieces in `claudia_opc_io`**, which has no dependency on the core. It reads and writes `a:xfrm`: flip, turn,
  and a missing transform. The xlsx `_turn` and the two docx copies go.
- **ODF pieces in `claudia_odf_io/transform.py`.** "The file's own corner, size and angle" is computed three times
  today (odp `_box`, `frame_corner`, `odf_offset_of`). `own_box` is the one place. `turn_in_place` turns a frame about
  the centre it has in the file, in the file's own coordinates, and leaves its style alone. That is CODE-120, and the
  ods turn-only case of CODE-122.
- **The docx wrap extent** (`docx_effect_extent`) lives in composes-io's `_wrap.py`, because only docx has it and it
  needs `turned_extent` from the core.
- **Losses flow as they do today**, as `Loss(kind, detail, count)`.
  - Import: `flip` and `turn` are added to each format's `*_import_losses`, through a reader helper shared with the
    reading (pptx `_read_turn`, computes `lost_turns`), so the two cannot disagree again.
  - Export: patchers report through their `lose` callbacks. pptx's patch gets the loss log the server already makes for
    odp, docx, xlsx and ods (`creates.py` passes `_` today).
- **One LibreOffice runner for the tests** in `claudia_test_documents`. It replaces five copies and gives composes-io
  the LibreOffice check that CODE-120 asks for. Without `soffice` the test skips with a reason.

**Folded in, found while tracing** (all under the same rule; I'd not log them separately, Q6):
- ods chart patch: a move drops the chart's `draw:transform` without a loss, and a resize keeps the old transform, so
  the chart turns about another centre.
- odp patch: a transform the file has but the baseline did not is never removed. That bites once CODE-124 reads
  objects upright.
- pptx `_patch_shape` also moves a nudged object back to its nudged place on a words-only edit, and EMU rounding moves
  it slightly.

**Tests:**
- unit and file tests in the three io packages (the files they name in CODE-119 to CODE-126);
- the real LibreOffice-written files in `test-documents/odt/boxes/` and `test-documents/docx/boxes/` for CODE-120 and
  CODE-121;
- `@io:` tags bind each scenario of the feature to its test.

## Where the two meet

- **A does not touch the io packages; B does not touch `layout/` or `web/`.**
- **The one shared Python file** is `claudia_core/turning.py`: B adds `frame_changed`, A adds nothing there (A's
  digit-identity test reads it). The one shared server file is `claudia_server/creates.py` (B only).
- **A, B and `main`:** each branch merges the latest `main` before delivery; whichever is accepted second merges the
  first.

## Questions for the owner (each with my proposal) and the answers

1. **Where the wire's `ref` is read** (CODE-115, CODE-117): in the layout library, by kind (`drawnOf`), with
   `containers` in each document. *Proposed: yes, in the layout.*
2. **A turned object on a sheet reaching above row 1 or left of column A**: cut at the sheet's edge, with no note.
   *Proposed: yes; it is rare and the printed part starts at A1.*
3. **CODE-119, an object read upright and then moved or resized**: written as claudia holds it, upright, with an
   export `turn` loss. This is the same principle as the approved review answer 5 for flips and charts.
   *Proposed: yes.*
4. **A pptx text box that is both flipped and turned**: comes in at its turning angle, and only the flip is lost
   (`flip`). *Proposed: yes.*
5. **Two codes for a chart's turn**: import reports `turn` (approved). Export already says `chart` with detail
   `rotation`, which has words. *Proposed: keep both as they are; CODE-127 gives `turn` its words.*
6. **The three folded-in findings** above are fixed in B without tracker entries of their own. *Proposed: yes.*
7. **docx wrap extent**: the bounding box plus half the line width, as LibreOffice writes it. *Proposed: yes.*
8. **Three small things found in A's trace**:
   - the preview does not refresh when objects change;
   - the note reasons are untranslated;
   - a stale docstring of composes' `objects` method.

   *Proposed: A fixes the translation (the new note needs it); the other two are logged (size 3).*

**Answers (owner, 2026-11-30).** 1–7: yes, as proposed. 8: the print preview is frozen on purpose: what another person
changes after it was opened is not shown, so that is no bug and not logged. A translates the note reasons; the
docstring is CODE-128.
