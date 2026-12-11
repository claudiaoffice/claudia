# E10.37 Arrange bar — implementation note

Task 1 (Taiga #928): the bar with align, relative to the anchor, the selection or the slide. Task 2 (#929): the preview
on hover and keyboard focus. Task 3 (#930): distribute, evenly or with a fixed gap. Task 4 (#931): same width, height or size.
Task 5 (#932): stack, dock, fill, stretch and swap. Task 6 (#933): relative to the content area and the grid.
Task 7 (#934, Format ▸ Arrange entries) was dropped: the commands are in the bar only (D2511). Decisions D2501–D2511;
spec `specs/creates/arrange-bar.feature` (a draft until the owner has reviewed it).

## Where things are

* `web/app/lib/arrange.ts` — the arithmetic, pure: `anchorOf` (the pinned object while selected, else the one picked
  last; `state.selection` keeps the order objects were picked in, `SlideActions.toggle` appends), `referenceBox`,
  `alignedAt`, `alignMoves`. Objects are lined up by the upright box around their outline (`outlineBox`), so a turned
  object lines up by what is seen; the move is the same shift applied to its anchor, in slide coordinates, as
  `moveSelectionBy` does. A centre line on an odd size is rounded down, as `outlineBox` rounds.
* `alignPreview` in the same file — the ghosts and the line for the preview, built from `alignMoves`, so what is shown
  is exactly what a click does; an object that would not move has no ghost.
* `distributeMoves` in the same file — distributing (D2503): the objects in the order they lie (left or top edge,
  ties in the order picked), evenly between the outer ones (or the slide's edges), or with a fixed gap from the
  anchor, the first object, or centred on the slide. Gaps are whole units, the first ones a unit wider when the room
  does not divide. `movesPreview` turns any moves into ghosts; a distribution has no line.
* `sizeResizes` and `sizePreview` in the same file — same width, height or size (D2504) on each object's own frame
  (not its turned outline), its top-left corner kept; an object keeping its proportions takes the width asked (the
  height for *Same height*) and the other follows, as the server refuses a picture out of its proportions. The ghost is
  the box around the resized, turned outline.
* `stackMoves`, `dockMoves`, `swapMoves`, `reachFrames` and `reachPreview` in the same file — task 5. Stacking
  (D2505) is a fixed-gap distribution with no gap, in the order picked (`rowMoves` is shared), and a row that would
  run off the slide is moved back onto it. Docking (D2506) chains the objects on each side of the anchor, nearest
  first. Swapping (D2508) exchanges the top-left corners of two boxes. Fill and stretch (D2507) give new frames
  (`Reframe`: the anchor's new place and the size), the edge away from the anchor kept; turned objects (but upside
  down) are left out, as their own frame does not run along the slide.
* Task 6: `AlignTo` gains `content` and `grid`. The content area (D2509) is passed in as `area` where the slide was,
  and every command treats it as it treats the slide (`isArea`); `areaOf` falls back to the slide for a layout
  without placeholders, and `contentArea` is the box around the placeholders' outlines. `SlideSession.contentAreaOf`
  finds them among the layout's objects (`anchor.purpose`), which the session keeps loaded and follows as the layout
  is edited. Relative to the grid (D2510) only aligning differs: `gridAlignMoves` moves each object to its own nearest
  line (`GRID_SIZE`), the other line where the nearest would leave the slide; everything else works as the selection.
  The server needs nothing new: it receives moves as before.
* `web/app/components/slide/ArrangeBar.vue` — the toolbar: "relative to" (a native select) and the six edges, a roving
  tabindex with Left, Right, Home and End, a live region for what an alignment came to. It emits `preview` with the
  button pointed at, else the one focused, else none: the preview is the same on focus as on hover (BITV). After
  the edges: distribute across and down, the spacing (evenly or a fixed gap) and, for a fixed gap, a number field in
  slide units (0 to 1600). The arrow keys find the controls in the bar's DOM, since the field comes and goes; inside
  the field they are the field's (caret, number up and down), and Tab leaves the bar from there.
* Task 5 adds, after the measures, stack, dock, fill and stretch, each across and down, and *Swap*, which stays in the
  bar with fewer or more than two selected (`aria-disabled`, so the arrows still reach it) and says that it needs two.
  The places of the controls for the roving tabindex are constants (`MEASURE_AT` …). The bar wraps onto more lines
  where the slide is narrow (its width is at most the slide's), and is measured again when the scale changes.
* `SlideCanvas.vue` — shows the bar over a selection of two or more (not to a viewer, not while words are edited), the
  pin on each selected object while aligning to the anchor (the anchor's says "Anchor" in words), the preview (dashed
  ghosts and a dashed line, `aria-hidden`: the button's name already says what it does, and dashes, not colour, mark
  them), and sends the moves. The preview is dropped when the bar goes. The bar is measured again when the gap field
  comes or goes, so it stays on the slide. The spacing and the gap stay while the window is open, like "relative to".
* `key-owner.ts` — a key pressed in a toolbar on the slide is the toolbar's, so the arrows move between its buttons and
  do not nudge the selection.
* Server: `align_objects` in `object_methods.py`, beside `move_objects`, sharing its body: the moves as one command,
  named for the edge in the history ("Aligned 2 objects at the top"), a single move wrapped in a batch so it is named
  the same way. D2501 needs nothing new: a command touching an object somebody else holds raises `RegionHeld` in the
  kernel, which the server answers as `locked`, naming the holder, with nothing changed. `distribute_objects` is its
  twin: `axis` across or down and `gap` (none for evenly), named "Distributed 3 objects across, evenly" or "… 20
  apart". `size_objects` takes `sizes` (`id`, `w`, `h`) and `measure`: a plain object is resized in place, a group
  scales with its members (`scale_command`, D1746), and members are resized together by the new
  `ObjectModel.members_resize_command` in claudia-core, which refits their groups once (as `members_command` does for
  moves). Its sizes are checked by `_size`, not by `resize_object`'s words, since in creates those want the corner
  too. Task 5: `stack_objects`, `dock_objects` and `swap_objects` (in `_add_moving_methods`, with align and
  distribute) are moves named for the step; `fill_objects` and `stretch_objects` take `frames` (`id`, `x`, `y`, `w`,
  `h`), resized by the same helper as `size_objects` (`resized`), the place checked as `move_object` checks it; a
  group scales from its new corner. The pins show while dock, fill or stretch is previewed, as those always take the
  anchor.

* Holds (D2501): the bar sends only the objects that move, so the server alone would not see a colleague's hold on
  one that stays, such as the anchor. `heldAmong` (in `arrange.ts`) finds every selected object a colleague holds;
  `refusedAsHeld` in `SlideCanvas.vue` then arranges nothing and names the object and the holder. A stack is sent as
  its whole row (`wholeRow`), the staying objects at their own place, so the server holds all of them for the step and
  names it for the row ("Stacked 3 objects across"). Each step has its own method on the session (`stackMany`,
  `dockMany`, `fillMany`, `stretchMany`), and `rowPlan`/`laidOut` replace a row helper that had a switch for stacking.

## Why the client works out the moves

The preview of task 2 needs the same arithmetic before anything is sent, and the boxes of turned objects and members of
groups are already worked out in the browser (`outlineBox`, `pagePlace`). The server checks each move as it checks
`move_object` (on the slide, within the limits) and applies them as one step.

## Not done here

One object alone aligning to the slide: it shows no bar, and the commands are not in Format ▸ Arrange (D2511). The method is on the shared object layer, so composes and computes answer it too, as
they answer `move_objects`; only creates shows the bar.
