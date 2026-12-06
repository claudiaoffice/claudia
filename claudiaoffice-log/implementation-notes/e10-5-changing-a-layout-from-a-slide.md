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

# Slice 3 — the strip on the slide (task #777)

## What was built

* **A provisional layout remembers its parent** (`Layout.parent` in core, `DefineLayout.parent`, set by
  `deviate_layout`; not written when empty, so older states read as before). `update_layout_instead(model, slide)`
  makes what was changed on the slide's provisional layout on the parent, placeholder by purpose (place, size, turn,
  look; one the provisional layout no longer has is taken away, its filled boxes freed and its empty ones with it),
  puts the slide back on the parent and takes the provisional layout away: one step, one undo. Wire method
  `update_layout_instead`; `layouts` says `parent`.
* **Why not "undo, then the same change on the placeholder"** (D1533's wording): after Q35 a person may make several
  changes before choosing; the page would have to keep the chain of them and replay it, and lose it on a reload. The
  parent in the state makes the update one step the server works out, the same after a reload and for any client.
* **Web**: `lib/layout-offer.ts` (`offerOf`, `offerSaid`, `updateSaid`); `SlideSession.offer`, `updateLayoutInstead`,
  `nameLayout`, `takeOfferBack` (undoes the person's own steps until the slide follows its parent again, at most 20);
  `LayoutOffer.vue` (mock A) under the slide while the slide shown follows a provisional layout nobody named, a region
  with a label; `NewLayoutDialog` with `naming` is New layout from this slide.
* **Specs**: steps for six more scenarios of `layouts.feature` (moving a placeholder offers, updating one slide needs
  no preview, a new layout from a slide, Undo, a box of one's own, typing and bold).

## Assumptions

1. The strip shows as soon as the slide follows a provisional layout, also while the box is still selected (mock A
   shows it so); "when the person leaves the box" (Q35) matters for the text of a layout object, which comes with
   task #779.
2. *Update layout · n slides* with more than one slide updates at once until the preview (task #778) is put before it.
3. Undo on the strip undoes the person's own last steps; a step of theirs on another slide made after the change would
   be undone first. The strip is on the slide, so that is unlikely; a server method that drops the provisional layout
   would lose the words of a deleted box, which undo keeps.
4. The strip's words say that the slide's layout changed, not what was changed ("the frame of “Right list”", mock A):
   the page does not keep what the step was.

# Slice 4 — the preview before an update reaches more than one slide (task #778)

## What was built

* **Server**: `update_layout_preview(slide)`, a read: `update_layout_instead` run on `Document.scratch()`, and for
  each slide it reaches (in slide order) the boxes that would change (as they would be), be freed or go, read by
  comparing the two states. Nothing is changed; the matching stays in one place (`update_layout_instead`).
* **Web**: `lib/layout-preview.ts` (`afterObjects`, `outlined`, `previewSaid`, `slideSaid`, vitest);
  `SlideSession.updateLayoutPreview`; `UpdateLayoutDialog.vue` (mocks E and F): Before | After, the thumbnails drawn
  by `SlideView` from what the page holds and the server's differences, the changed frames outlined, the counts in
  sentences, *Show as list* that says it for each slide in words, *Update n slides* and Cancel. The strip opens it when
  more than one slide follows the layout; with one it updates at once.
* **Specs**: three more scenarios bound (updating changes every slide, deleting a placeholder with the preview, the
  offer and the preview without a mouse).

## Assumptions

1. The preview of a deleted placeholder is the same dialog as that of a move (mock F's title "Remove … from layout"
   and its badges on each thumbnail are not drawn; the counts and the list say the same in words).
2. The dialog's title says "Update layout “Two lists” for n slides", n counting the slide the change was made on.
3. E10.28 keeps the previews of Delete layout and Change template; this one serves only the strip.

# Slice 5 — a logo of the layout, changed on a slide (task #779, first part)

## What was built

* **Core**: `SlideAnchor.copied_from`, the object of the layout a copy on a provisional layout was copied from (kept by
  a move and a resize); `ObjectModel.planned(command, slide="")`, `slide` the slide a change is seen on.
* **Creates**: `offered` takes a change of an object of a layout seen on `slide` (a logo, a footer) the same way as one
  of a placeholder's box: a deviation, or on the only slide of a provisional layout the change on that layout; a slide
  that does not follow the object's layout is refused. `deviate_layout`'s copies say `copied_from`;
  `update_layout_instead` matches the objects that are not placeholders by it, makes the original like its copy, and
  takes away an original the provisional layout has no copy of.
* **Server**: `move_object`, `resize_object`, `rotate_object`, `remove_object` (creates' `Placement.seen_on`) and
  `set_object_style` take `slide`; without it an object of a layout is changed on the layout, as the layout editor
  does. `update_layout_preview` says `taken_off` too, and `changed` holds the layout objects drawn on a slide.
* **Web**: the canvas draws what lies under a slide as objects of it, back first (no frozen layer any more), so a logo
  is selected, moved, resized, turned and deleted there; `SlideSession.fromLayout(id)` and the five changes send
  `slide`, and after a change the copy on the slide's own layout is selected. A logo is never selected with other
  objects (Shift+click selects it alone). The preview says "1 slide loses an object of its layout".
* **Specs**: the `@core` logo scenario and deleting the logo are bound.

## Assumptions

1. The words of a layout object (the footer) came with the second part of this slice, below.
2. The Style menu's look (`apply_style`) of a logo or a placeholder's box is not offered yet; it changes the layout
   for every slide (a logo) or is refused (a bound box), as before. Arranging a logo (to front, to back) on a slide
   still arranges it on its layout.
3. `set_object_style` takes `slide` in every app's table, since the style methods are one table; only a presentation
   uses it.

# Slice 5, second part — the words of a footer, written on a slide (task #779)

## What was built

* **Creates**: a change that only writes the words of one object (`write_words`: a delete and an insert in its
  paragraph) of a layout seen on `slide` is offered like a move; typing in a slide's own box is still never offered.
  `update_layout_instead` gives the original the words of its copy, changing only what differs (`word_changes`).
* **Server**: `write_words` takes `slide` (creates' `Placement.seen_on`); the preview's `changed` says `text` when the
  words change. `object_methods.planned` is the one place that turns a refused plan into `command_error`.
* **Web**: a footer of the layout is edited on a slide like any text box; the canvas writes the words when the person
  leaves the box, and `SlideSession.writeWords` sends `slide` then, so nothing is offered while typing. The preview
  draws the new words on the slides after.
* **Specs**: "Text of a layout object is offered for update when I leave the box" is bound.

## Assumptions

1. The words are compared as plain text: Update layout keeps who wrote the words that stay, and the words that come
   in are the updater's. Formatting of single words in a footer (runs) is not carried by the offer.

# Slice 5, third part — tidiness (task #779)

* **Specs**: "A layout nobody named and no slide follows goes away by itself" is bound: choosing another layout takes
  the provisional one away (`set_layout_command` and `_forgotten`, D1536, there since slice 1), and one undo brings
  the slide back on it with everything on it.
* **Delete Slide** (the owner chose to build it here, not in E10.13): the server's `remove_slide` (`slide`) runs
  `remove_slide_command`, which now takes a group away with its members; the only slide stays. Edit ▸ Delete Slide
  (no key; "has more than one slide"), and Delete on a focused slide tab; the slide after it is shown, else the one
  before. Workbook row 24. "Deleting the last slide on a layout nobody named takes the layout away" is bound.
  Duplicating and reordering slides stay with E10.13.

# Slice 5, fourth part — two people (task #779)

* **Specs**: "A slide a colleague adds while I update the layout follows the new layout too" is bound: Ben adds a
  fourth slide (after the third, on "Two lists") while Ann's preview is open; Ann's update reaches all four. A slide
  added after the third follows the layout being updated, so the update reaches it like any other.
* **Fixed on the way**: a slide added right after the changed one follows the provisional layout (a new slide
  follows the one before it). `update_layout_instead` now brings every slide on the provisional layout back to the
  updated layout, not only the changed one, so none stays behind on a layout that goes away; the preview reaches
  them, and the offer counts them ("Update layout · n slides").

# Task #780 — the desktop clients, the translations, BITV

* **Linux client**: `clients/linux/tests/test_e2e_layouts.py` drives the real client (its own server, the built page):
  Format ▸ Layout ▸ Choose Layout… and Edit ▸ Delete Slide have the web's words and keys in the native menu, Choose
  Layout… opens the chip's list, a box moved with the keyboard brings the strip with the browser's words, Undo takes
  it back, Delete Slide deletes. The layout editor's test expects Choose Layout… now. The client's tests found that
  Delete Slide had no key (D1614): Ctrl+Shift+Alt+8, provisional, in the definition and the workbook.
* **Windows client**: `windows-layout-editor-run.mjs` checks the same in the installed client on GitHub's runners:
  passed on Windows Server 2022 and 2025 (run 47609859014; the strip offers the browser's three buttons).
* **macOS client**: its menus are regenerated and its tests pass (with Windows', 628); the client itself was not run.
* **Translations**: every new string has its German; no entry is empty or fuzzy; the pseudo-locale is made again.

## BITV

* axe-core (WCAG 2.1 A and AA rules) runs in the specs on the strip, the preview (thumbnails and list) and the
  layout chip with its list. It found that every layout in the chip's list was a button inside an option
  (`nested-interactive`, 4.1.2): the options are now the things chosen, focusable, with the arrows, Home and End
  between them and Enter or Space to choose.
* The strip is a region with a name and its buttons are in the tab order; the preview's Show as list says in words
  what the thumbnails show (1.1.1); the offer and the preview are reached and used with the keyboard (2.1.1), which a
  spec checks.
* Not done: a pass with a real screen reader (Orca, NVDA). It needs a person; the steps are in the scenario "The
  preview and the offer can be used without a mouse and without seeing the thumbnails".
