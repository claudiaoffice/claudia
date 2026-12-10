# E10.37 Arrange bar — implementation note

Task 1 (Taiga #928): the bar with align, relative to the anchor, the selection or the slide. Task 2 (#929): the preview
on hover and keyboard focus. Decisions D2501, D2502;
spec `specs/creates/arrange-bar.feature` (a draft until the owner has reviewed it).

## Where things are

* `web/app/lib/arrange.ts` — the arithmetic, pure: `anchorOf` (the pinned object while selected, else the one picked
  last; `state.selection` keeps the order objects were picked in, `SlideActions.toggle` appends), `referenceBox`,
  `alignedAt`, `alignMoves`. Objects are lined up by the upright box around their outline (`outlineBox`), so a turned
  object lines up by what is seen; the move is the same shift applied to its anchor, in slide coordinates, as
  `moveSelectionBy` does. A centre line on an odd size is rounded down, as `outlineBox` rounds.
* `alignPreview` in the same file — the ghosts and the line for the preview, built from `alignMoves`, so what is shown
  is exactly what a click does; an object that would not move has no ghost.
* `web/app/components/ArrangeBar.vue` — the toolbar: "relative to" (a native select) and the six edges, a roving
  tabindex with Left, Right, Home and End, a live region for what an alignment came to. It emits `preview` with the
  button pointed at, else the one focused, else none: the preview is the same on focus as on hover (BITV).
* `SlideCanvas.vue` — shows the bar over a selection of two or more (not to a viewer, not while words are edited), the
  pin on each selected object while aligning to the anchor (the anchor's says "Anchor" in words), the preview (dashed
  ghosts and a dashed line, `aria-hidden`: the button's name already says what it does, and dashes, not colour, mark
  them), and sends the moves. The preview is dropped when the bar goes.
* `key-owner.ts` — a key pressed in a toolbar on the slide is the toolbar's, so the arrows move between its buttons and
  do not nudge the selection.
* Server: `align_objects` in `object_methods.py`, beside `move_objects`, sharing its body: the moves as one command,
  named for the edge in the history ("Aligned 2 objects at the top"), a single move wrapped in a batch so it is named
  the same way. D2501 needs nothing new: a command touching an object somebody else holds raises `RegionHeld` in the
  kernel, which the server answers as `locked`, naming the holder, with nothing changed.

## Why the client works out the moves

The preview of task 2 needs the same arithmetic before anything is sent, and the boxes of turned objects and members of
groups are already worked out in the browser (`outlineBox`, `pagePlace`). The server checks each move as it checks
`move_object` (on the slide, within the limits) and applies them as one step.

## Not done here

One object alone aligning to the slide (it shows no bar; Format ▸ Arrange, task 7), the other
"relative to" choices (task 6). The method is on the shared object layer, so composes and computes answer it too, as
they answer `move_objects`; only creates shows the bar.
