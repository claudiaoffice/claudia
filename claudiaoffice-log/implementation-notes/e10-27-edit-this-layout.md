# E10.27 Edit this layout… and New layout…: implementation notes

Branch `e10-27-edit-this-layout`, from `e10-4-templates-and-layouts`. Design: `notes/creates-layout-editor-architecture.md`;
decisions D1542–D1547; scenarios `specs/creates/layout-editor.feature` (draft, for the owner's review).

## Slice 1: the model

* **Commands** (`claudia_creates/layout_commands.py`): `SetPlaceholder(id, purpose)` sets, changes or clears the purpose of an
  object of a layout (`SlideModel.set_purpose`, checked by `check_anchor`: only on a layout, each purpose once);
  `DescribeLayout(id, purpose)` says what a layout is for. Both "person" in `command_senders.json`.
* **Plans** (`claudia_creates/layout_plans.py`), each one `Batch`, one undo:
  * `add_placeholder` adds a placeholder and an empty box bound to it on every slide that follows the layout (D1544).
  * `mark_placeholder` makes a free text box or picture of a layout a placeholder. A text box keeps its words as the hint
    (D1542); a picture is taken out and put back at its place in the stack without a picture (D1543). Then the boxes.
  * `unmark_placeholder` frees the boxes (filled: unbound by `SetSlideLayout` to the same layout; empty: removed) and clears
    the purpose. A picture placeholder is refused: it has no picture to stand as a free object with.
  * `remove_from_layout` frees the boxes and removes the object; `update_layout` (E10.5) uses it for a removal now, which
    is what it did before (empty boxes removed), except that a filled box is unbound rather than left with a binding to a
    placeholder that is gone.
  * `copy_layout` (New layout…) checks the name, defines the layout with what it is for and copies the objects; the
    copying is shared with `deviate_layout` (`_copied`).
* **Built in**: `check_anchor` refuses anything put on or changed on a built-in layout (Basic), `describe_layout` too.
* **Empty pictures** (D1543): the kernel's `check_object` lets an image without a picture and import record stand when the
  app's new hook `holds_a_place_for_a_picture(obj)` says so; creates says so for a placeholder and a box bound to one.
  `is_empty` is true for an image without a picture, so `is_place_only` keeps such boxes out of drawing and the exports.

## Slice 2: the server

* **`claudia_server/layout_methods.py`**, a sibling of `template_methods.py`: `layouts`, `layout`, `new_layout`
  (`copy_of`, since `from` is no Python name), `describe_layout`, `add_placeholder` (`text` or `picture`; "List" waits for
  a list style to exist, see below), `mark_placeholder` (also gives a placeholder another purpose, without a second box),
  `unmark_placeholder` and `set_slide_layout`. The last is E10.4's plan on the wire: without it a layout made with New
  layout… could never be followed until E10.5's chip.
* **Object methods on a layout** (D1545) needed no change on the wire: the anchor builder already takes the `slide` the
  client names, and a layout is a holder. Deleting goes through `SlideModel.remove_command`, which for an object of a
  layout is `remove_from_layout`, so the slides' boxes are freed whichever way an object is deleted.
* **`under`** (D1546) and `layout` in the `slide` read; `under` is `layout_objects_of`, back to front.
* **Presence** (D1547) needed nothing: a region is an object set whose `holder` may be a layout id.

## Slice 3: the page draws what lies under a slide

* **The session** (`web/app/lib/slide-session.ts`) keeps the layout each slide follows (`layoutOf`) and the objects of the
  layouts in `objects` and `order` under the layout's id, as it keeps a slide's. They come from the `slide` read's
  `layout` and `under` (back to front, turned front first for `order`), and stay current through the ordinary `objects`
  events of the layout. A `slide_layout` event moves a slide to another layout; one not known yet is asked for with
  the `slide` read of that slide. `underOf(slide)` leaves the placeholders out; `paintedObjects(slide)` is what lies
  under, then the slide's own objects. The objects of a layout are no things of the presentation (`things`).
* **The slide show** (`frozen.ts`) and **print** (`print/source.ts`) draw `paintedObjects`, so both draw the layout
  under the slide with no drawing path of their own.
* **The canvas** (`SlideCanvas.vue`) draws `underOf` with `SlideView` beneath the slide's objects, at the canvas's
  scale and without the white page (`scale`, `bare`), so the grid shows through; it is not pressed, selected or listed
  (`pointer-events: none`, `aria-hidden`). A workbook's slides have no layout (`underOf` is optional on `SlideHost`).
* Looked at by hand on a local server: a footer on a layout is drawn under both slides on the canvas, in the show and in
  the print preview, and a click on it selects nothing.

## Found on the way

* **Nothing gives a slide its boxes when it starts to follow a layout.** `SetSlideLayout`, `set_layout_command` and a new
  slide (`AddSlide`) bind what is there; none adds an empty box for a placeholder nothing is bound to. Only
  `add_placeholder` and `mark_placeholder` make boxes. `layouts.feature` expects "a title and two list boxes to fill in"
  after choosing a layout. Not fixed in this slice; the tests add the boxes they need.
* **There is no list style for a List placeholder.** The story says a List placeholder is "a text placeholder whose
  paragraphs take the list style", but creates has no built-in list paragraph style; lists in text boxes are list items
  (E10.21). To be settled with the panel slice.

## Not yet run

The editor (band, strip, panel, Make placeholder), New layout… and the built-in layout dialog, E2E, the desktop clients
and the translations of the new refusals follow with the later slices.
