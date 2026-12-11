# E1.22 · Footprints: what the code does, and which test holds each gap of the audit

Branch `ar-37-footprints` (Taiga story #959, decision D2261, which refines D46). This note keeps what the code does not
say: where the parts are, the gaps of the audit of 2026-12-11 and the test that holds each one, the assumptions, and
what is left.

## Where things are

| Part | Where |
|---|---|
| Spots, footprints, the rule (`overlap`, `prepare`, `extents_meet`, `span_meets`, `IDENTITY`, `DOCUMENT`) | `claudia-core/src/claudia_core/footprint.py` |
| The undo loop, part by part (`_Meeting`), and `refuses(undo, later, model)` | `claudia-core/src/claudia_core/document.py` |
| What holds what: `DocumentModel.within` (a paragraph in the thing of its id), `ObjectModel.objects_within` (an object in its holder, a table entry in its row and column, a row or column in its table, a table in its object) | `model.py`, `objects.py`; the app models ask `objects_within` first |
| How extents meet: `DocumentModel.extents_meet` (spans, a style's properties); the workbook adds cells and lines | `model.py`; `claudia-computes/src/claudia_computes/model.py` and `footprints.py` |
| The spots of a workbook (cells as rectangles, lines, names) | `claudia-computes/src/claudia_computes/footprints.py` |
| The guard: every registered kind has a footprint | `tests/test_every_command_has_a_footprint.py` |

`Command.through(other)` is what the spec calls `follow`: the name `follow` was taken (`TextCommand.follow(span)` moves
a span). A positional command moves through a later step; `None` means its place is gone.

## The gaps of the audit and their tests

"Gap" is a row of the audit of all `shifted_by` lists (2026-12-11, AR-37 in `notes/architecture-reviews.xlsx`). "Real"
means the test failed on main (97b8ba89); "apply" means main refused it too, but only because the undo failed when it
ran, with a message that did not name the colleague; "held" means it already held.

| Gap | Test | Before |
|---|---|---|
| Undo of an object's words after a colleague typed or deleted in them (#958) | `claudia-core/tests/test_undo_footprints_in_the_kernel.py`, `claudia-creates/tests/test_slides.py` | real |
| Undo of adding a box after a colleague typed into it (#958) | same files | real |
| Undo of new words after a colleague's list item | `claudia-creates/tests/test_text_structure_in_creates.py` | real |
| Undo of new words after a colleague's style of them | `test_undo_footprints_in_creates.py::…gave_them_another_style` | real |
| Undo of my typing after a colleague's `SetText` (the reverse of #958) | `test_undo_footprints_in_composes.py::…replaced_its_words` | real |
| A list item set twice | `test_undo_footprints_in_creates.py::…made_it_another` | real |
| A new list a colleague numbered something with | `…numbered_a_box_with_it` | apply |
| A box restacked twice | `…restacked_the_same_box` | real |
| A box style set twice; a box a colleague styled, restacked or typed in | `…box_style…`, `…new_box_is_refused…` | real / held |
| A group a colleague moved a member of (and not one they styled) | `…my_group…` | held / real |
| A table column set twice; a table option set twice | `…same_column`, `…table_option…` | real |
| A table forgotten after typing in it (CODE-173) | `claudia-core/tests/test_table_command_words.py` | held |
| A style property after a rebase; a heading level after a rebase; a new style hidden; a new style built on | `claudia-core/tests/test_style_book.py` | real ×3, held |
| A new scheme a colleague started a list in | `claudia-core/tests/test_schemes.py` | apply |
| A new chart a colleague changed | `claudia-core/tests/test_asset_store.py` | real |
| Paragraph style, paragraph language, page setup, wrap, set twice | `test_undo_footprints_in_composes.py` | real |
| A proposal resolved twice; a bibliography entry renamed twice, removed after an add, added and renamed | same | real |
| A section moved twice | same | apply |
| An entry a colleague cites; a paragraph a colleague refers to (split undone) | same | real |
| A box moved in the text after a colleague wrote in its paragraph (coarse: an anchor's place is not moved) | same, `…paragraph_it_sits_in` | real |
| A field after a colleague typed in its paragraph (coarse: a field is named by its index) | same, `…a_field_is_refused…` | real |
| Rows put in after a colleague styled, sized, named or put a picture in them | `test_undo_footprints_in_computes.py` | real |
| A row delete's undo that would put a formula over a colleague's value | same | real |
| A sheet a colleague named a range on; a sheet's or slide's name taken; a slide put back at its tab | same | real / apply |
| A slide a colleague worked on (CODE-173), notes, time, layout | `test_undo_footprints_in_creates.py` | held |
| The layout commands, a placeholder, a slide's layout, print setup, the template note | same | real |

Each "goes through" test beside these holds the other side: work elsewhere, or on another part of the same thing,
never refuses.

## Assumptions

- A redacted step keeps its own footprint when it is blanked in place; a tombstone (`Redacted`) is nobody's work.
- The refusal names the colleague and the step, as D46's always did. When the undo would not run any more and the
  model says why with a `Refusal` (a sentence for people: "the slide it was on is gone", "There is already a slide
  called …"), the person reads that instead, as before footprints: `Document._refusal` tries the undo on a copy of
  the model that nobody sees. A reason not meant for people (an `IndexError`) never replaces the colleague's name.
- An undo of several parts (a row delete's undo) is compared part by part, the colleague's step moved through each
  earlier part first. Without it, the parts after the first were read in other places than the colleague's step.

## Left, and why

- A formula does not need the sheets and names it refers to: undoing a new sheet a colleague's formula reads turns that
  formula into `#REF!`, as before. A footprint comes from a command's own data; the sheet's name in the formula needs
  the workbook.
- Positions nothing moves are refused coarsely only where the spec names them: an anchor's character in a paragraph and
  a field's index. A cell anchor and a place in an object stack are not refused; a sheet or slide put back at its tab
  is refused after any colleague's tab put in at an index, not after one taken out.
- Taking rows or columns out with `merges=None` changes merges without writing them.

## What could not be run

The end-to-end suite and a session of two people in the running app. The server's document-process tripwires fail on
this machine under load, on main as well.
