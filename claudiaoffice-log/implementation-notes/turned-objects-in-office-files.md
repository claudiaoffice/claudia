# Implementation note: turned objects through the office files (E10.32)

Written 2026-11-30, branch `rotation-files` (from `main` at `5fbc528`). Workstream B of the rotation work; the
architecture is section "Workstream B" of `notes/rotation-drawn-and-files-architecture.md`, the spec
`specs/objects/turning-files.feature`, the decisions D1720–D1725 (D1726–D1739 stay free). Bugs CODE-119 to CODE-126.

## The one rule, and where it lives

A kept file's turn and place change only where the person changed them (D1720). `frame_changed(before, after)` in
`claudia_core/turning.py` answers `moved` (by the anchor's own place: slide x, y and the slide; cell row, column and
the sheet; paragraph dx, dy), `resized` and `turned`. All ten patchers ask it:

| Patcher | Where | What it writes now |
|---|---|---|
| pptx | `pptx.py` `_patch_frame` | the place when moved, the size when resized, the turn when turned; a shape with no `a:off`/`a:ext` of its own (a placeholder) gets all four once its frame changes; moved or resized, an object read upright is written upright (`turn`), a flipped one unflipped (`flip`) |
| odp | `odp.py` `_Patch._framed` | moved: the model's place, only the values that changed or that the element lacks, and the stale `svg:x`/`svg:y` or `draw:transform` taken off; turned or resized only: `turned_in_place`; an object read upright and moved or resized: `turn` |
| docx boxes, docx pictures | `_docx_pictures.py` `reframe` | position, extent, turn (`transform_in` + `set_turn`), and `wp:effectExtent` for a turned drawing |
| odt boxes, odt pictures | `_wrap.py` `odf_reframe` | moved: from the character and line (D1067, as before); turned or resized only: `turned_in_place` (style and reference kept) |
| xlsx pictures | `xlsx_picture_patch.py` | moved or resized: pinned again; turned: `transform_in` + `set_turn` |
| ods pictures | `ods_picture_patch.py` | moved or resized: placed again (as before); turned only: `turned_in_place`, in its cell too |
| xlsx charts | `xlsx_chart_patch.py` | moved or resized: pinned again, written upright, `turn` when the file had one |
| ods charts | `ods_chart_patch.py` | moved: placed again, the transform taken off, `turn`; resized: a turned one upright at its unturned corner (`turned_in_place`), `turn`; an upright one as before |

## Shared pieces (and the copies they replace)

- `claudia_opc_io.drawingml`: `flipped`, `turning_angle` (`turn_of` is built on them and still answers `None` for a
  flip), `transform_in(properties, cx, cy)` (replaces `xlsx_picture_patch._transform`), `set_turn` (replaces xlsx
  `_turn` and the two docx copies), `unflip`.
- `claudia_odf_io.transform`: `own_box` / `OwnBox` (with `degrees`) replaces odp `_box`'s reading, `frame_corner`'s and
  `odf_offset_of`'s; `turned_in_place(element, rotation, size)` returns the attributes to set and to take off (a
  `Placing`) instead of changing the element, because the ods and odp patches change a frame through
  `XmlPart.set_attributes` (a splice) and the odt patch a copy (`place_on`). The architecture called it
  `turn_in_place(element, w, h, rotation)`; this is that function with the size optional.
- `claudia_composes_io._wrap.docx_effect_extent(w, h, rotation, line_width)`: the box beyond the frame plus half the
  line, from `turned_extent` (integers, D910), never below 0; zeros for an upright drawing (as written before).
- `claudia_computes_io._read_back`: `FileObject.turn`, `lost_turns(held)`; `FileChart.turn` read by each format.
- pptx `_read_turn`: one reading of a shape's frame for `pptx_to_slides` and `pptx_import_losses` (CODE-123).
- `claudia_test_documents.libreoffice.round_trip`: the one LibreOffice runner of the tests (replaces five copies);
  skips with its reason without `soffice`.

## Per bug

| Bug | Test written first (seen red) | Escaped because |
|---|---|---|
| CODE-119 | `test_creates_io_turning_files.py`: `test_an_object_read_upright_keeps_the_files_turn_when_its_words_change`, `test_turning_an_object_read_upright_writes_my_turn`, `test_moving_an_object_read_upright_writes_it_upright_and_says_so`, the pptx row of the outline, `test_a_words_only_edit_leaves_a_nudged_object_where_the_file_has_it`; `test_server_import.py::test_a_patched_pptx_download_carries_what_the_patch_itself_lost` | missing test |
| CODE-120 | `test_composes_io_turning_files.py::test_turning_an_odt_frame_does_not_move_it`, `test_libreoffice_shows_a_turned_odt_frame_about_the_centre_it_had` (4 cases each); catalogue `odt-boxes-turned` | missing test |
| CODE-121 | `test_a_word_drawing_without_a_transform_of_its_own_is_turned`, `test_word_wraps_the_words_round_the_box_of_a_turned_drawing`, `test_the_box_of_a_turned_drawing_is_what_libreoffice_writes`; catalogue `docx-boxes-turned` | missing test |
| CODE-122 | `test_computes_io_turning_files.py::test_turning_a_picture_of_a_kept_ods_keeps_its_place_in_the_cell`; `test_pictures.py::test_api_a_picture_an_ods_has_in_a_cell_that_is_only_turned_turns_where_it_is` | test passed but wrong (the in-cell test asked a turn to take the picture out of its cell) |
| CODE-123 | `test_an_empty_placeholder_is_no_lost_turn` | spec gap |
| CODE-124 | `test_a_turned_object_that_sticks_out_is_moved_in_in_either_format`, `..._can_never_fit_comes_in_upright_in_either_format`, `test_an_odp_object_read_upright_keeps_its_transform_until_it_is_moved`; `test_odp.py`'s "left out" test became "moved in" (D1721) | spec gap (D1022) |
| CODE-125 | `test_a_flipped_shape_comes_in_unflipped_and_the_kept_file_keeps_the_flip`, `test_a_flipped_object_that_is_changed_is_written_unflipped_and_the_export_says_so`, `test_a_flipped_and_turned_text_box_keeps_its_turning_angle_and_only_the_flip_is_lost`, `test_a_flipped_picture_is_refused_as_before` | missing test |
| CODE-126 | `test_a_turned_chart_comes_in_upright_and_the_kept_file_keeps_its_turn`, `test_a_turned_chart_that_is_moved_or_resized_is_written_upright_and_the_export_says_so`, `test_libreoffice_keeps_the_turn_of_the_kept_ods_chart` | missing test |

The outline "a turned … of a kept … file stays as the file had it" is the key risk of E10.32 (`must_not_break`) in the
three packages. Where LibreOffice is installed, odt, ods and odp are also opened in it (review answer 7).

## Assumptions (the owner may veto)

- A turn or a new size alone keeps the corner of the unturned frame that the file has (D1724): turned alone the object
  turns about its own centre; resized, it keeps its corner, as claudia keeps its anchor. This holds for odt, odp and a
  turned ods chart. An xlsx or ods picture that is resized is placed again from its cell, as before (its offset in the
  cell goes, as an xlsx's always did).
- pptx: a resize of an object nudged onto the slide writes the size only; the file keeps its own (un-nudged) place.
- A kept Word drawing turned back to 0° gets `wp:effectExtent` `0 0 0 0`, as a fresh upright one (D1725).
- The odp `turn` import loss counts pictures too (one read upright because its turn cannot fit).
- `turn` and `flip` are export codes without words until CODE-127 (`tests/test_loss_words.py` names them in
  `WORDS_LATER`; the Export dialog shows them by their code).

## Open questions (with my proposal)

- D1022's "Importers" paragraph still says odp leaves such an object out; D1721 says it replaces that sentence, but
  D1022 is outside this branch's range. *Proposal: add "(superseded for ODP by D1721)" to D1022 on the backlog branch.*
- An upright drawing of a fresh docx has `wp:effectExtent` 0 even with a line, where LibreOffice writes half the line.
  *Proposal: leave it (Word wraps the same within a line), or give upright drawings half their line in a later patch.*

## Use it before delivery

The real server and web client (`scripts/start.py --port 8772 --dir /tmp/claudia-files`), driven by Playwright in
Chromium with the specs' `Person` (`tests/e2e/specs/conftest.py`): for each of pptx, odp, docx, odt, xlsx and ods a
file with turned objects was given to the front page and opened as a new document, the words were changed (creates:
the turned text box's own words; composes: a paragraph; computes: a cell), and the document was exported to its kept
file (File ▸ Manage ▸ Export…). The files: a turned text box and picture (pptx at places that are no whole slide units,
odp as LibreOffice writes them, docx from claudia), `test-documents/odt/boxes/source.odt` (LibreOffice's, a turned
rectangle placed from its paragraph), a workbook with a turned picture and a chart turned in the file (xlsx, ods).

- In all six the turned objects' place and turn in the exported file are the original's, attribute for attribute; the
  new words are in the file; no export loss; no console error.
- LibreOffice 24.2 drew the original and the exported file of each as a picture, and I looked at them: the turned
  text box, the odt's turned rectangle and the xlsx and ods charts (turned by 30° in the file) stand where they stood.



- Word, Excel and PowerPoint: not on this machine. Every check of the Office formats is against the files python-pptx,
  python-docx, openpyxl and claudia write, against LibreOffice-written files (`test-documents/docx/boxes`), and against
  LibreOffice 24.2 drawing and reading them.
- Firefox: not installed; "use it before delivery" and the E2E run used Chromium only.
- The desktop clients (GTK, Neutralino) were not driven: this change is in the server's converters only, which the
  clients reach through the same `export_office` and import of the server as the web client.
