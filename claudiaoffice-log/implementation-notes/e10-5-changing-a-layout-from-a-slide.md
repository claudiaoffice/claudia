# Changing a layout from a slide (E10.5)

Branch `e10-5-changing-a-layout-from-a-slide`, from `main` at `e0337e04`. Story in Taiga: user story 9743277 (#185),
tasks #774 to #780. Design: `notes/creates-templates-architecture.md`; mocks A and C in
`notes/mockups/creates-layouts-offer.svg`.

## The owner's answers (2026-12-05, task #774)

1. A slide that changes layout: a box with words whose purpose the new layout lacks stays as a free box where it is;
   an **empty** one goes; the slide gets an empty box for each placeholder of the new layout it has nothing in.
2. The Before | After preview of "Update layout · n slides" is built here (task #778); E10.28 keeps Delete layout and
   Change template.
3. E10.26's scenarios moved to `specs/creates/all-layouts.feature` (still `@draft`); pasting between decks is E10.25's.
4. The E10.5 scenarios of `layouts.feature` are approved; Format ▸ Layout ▸ Choose Layout… on the provisional key
   Ctrl+Shift+Alt+7.

# Slice 1 — the layout chip, and boxes for a slide's placeholders (task #775)

## What was built

* **Model** (`layout_plans.py`): `_follow` now gives the steps that let a slide follow a layout: empty boxes without a
  placeholder of their purpose taken away, the rebinding (`SetSlideLayout`), and an empty box for each placeholder
  nothing is bound to. `set_layout_command` and `delete_layout` use it, so the slides of a deleted layout get the boxes
  of the one they move to. `add_slide_command` adds a slide on the layout asked for, else the one of the slide before
  it, with its boxes; one step, one undo. `empty_boxes` is shared with `start_from_template`, whose first slide now has
  the boxes of its layout. `SlideModel.layout_for_new_slide` is public for it.
* **Server**: `add_slide` uses `add_slide_command` (a new slide after one on "Two lists" has its boxes);
  `set_slide_layout` already used `set_layout_command`.
* **Web**: `LayoutPicker.vue` (mock C): the chip in the tool bar names the layout of the slide shown and lists the
  layouts to choose (not hidden, plus the slide's own), with what each is for, how many slides follow it and a tick;
  "Edit This Layout…" at the bottom. `SlideSession.chooseLayout`; `layoutsToChoose`, `slidesCounted` in
  `lib/layout-editor.ts`. Off for a reader, while a layout is open, and on a server without layouts.
* **Menu**: Format ▸ Layout ▸ Choose Layout… (`format.choose-layout`) opens the chip's list with the slide's layout
  focused. Workbook row 108, keyboard-shortcuts, the Windows/macOS menu JSON; German strings.
* **Specs**: `layouts.feature` approved and bound in `tests/e2e/specs/test_layouts.py`; the four scenarios of this slice
  have step code, the others skip with "not automated yet" until their slices. The lab the layout editor's specs set up
  their presentation with moved to `tests/e2e/specs/layout_lab.py`, shared by both files.

## Assumptions

1. Choosing the layout a slide already follows gives back an empty box for a placeholder whose box was deleted, and
   changes nothing else.
2. New boxes are put in front of the slide's own objects, back to front as the layout has its placeholders.
3. The chip lists a hidden layout only when the slide shown follows it, so that the chip can say what it is.

## Tests changed, and why

* Two fixtures (`test_layout_deviation.py`, `test_layouts.py`) bound empty headings and then moved their slide to a
  layout without a title, expecting a free box; with the owner's rule an empty one goes, so the headings now hold words
  (and the test of a deleted placeholder asks for empty ones by name).

# Slice 2 — the offer in the model and the server (task #776)

## What was built

* **Core**: `ObjectModel.planned(command)`, what a change of one object a person asks for comes to; the change itself
  by default. The server's `move_object`, `resize_object`, `rotate_object`, `remove_object` and `set_object_style` send
  their command through it.
* **Creates**: `SlideModel.planned` → `layout_plans.offered`: a change to a box on a slide that takes a placeholder of
  the slide's layout is `deviate_layout` (D1533); on the only slide of a provisional layout nobody named yet it is made
  on that layout (`update_layout`), so later edits go into the same provisional layout (Q35) instead of "Two lists 3".
  `name_layout` names a layout and says what it is for (New layout from this slide).
* **Server**: `name_layout` method; `layouts` says `to_name`. *Update layout · n slides instead* needs no method of its
  own: it is `undo` and the same change on the layout's placeholder, which the object methods take by its id (D1533,
  D1545). `docs/server.md` says so.

## Assumptions

1. Once a provisional layout is named, it is the document's: a change on its slide is offered again ("Wide list 2").
2. The methods for several objects (`move_objects`, `remove_objects`) do not plan: a bound box among several is refused
   as before ("change the layout instead"). Several boxes deviating in one step need the copies of the first deviation
   for the second; left for when the page moves several boxes of placeholders.
3. Until the strip (task #777), a person who moves a box of a placeholder in the page sees the slide on "Two lists 2"
   in the chip and nothing that says why.
