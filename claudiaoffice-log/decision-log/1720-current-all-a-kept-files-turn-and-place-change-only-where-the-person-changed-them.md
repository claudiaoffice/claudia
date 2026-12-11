---
id: D1720
title: "A kept file's turn and place change only where the person changed them"
status: current
applies-to: all
date: 2026-11-30
round: "Rotation through the office files (branch rotation-files): E10.32, CODE-119"
supersedes: []
superseded-by: []
---

# D1720 · A kept file's turn and place change only where the person changed them

**Decided 2026-11-30** by the owner (E10.32; review of `specs/objects/turning-files.feature`, questions 1, 2 and 5;
CODE-119).

**Rule.** When an imported file is kept next to the document and an export patches it (D441), an object's turning
angle and place in the file change only when a person (or the ai) changed the object's turning angle, its place or its
size in claudia. New words, a new name, a new description or a new style leave the file's turn and place as they are.
What a move is depends on the anchor:

- on a slide: x and y (and the slide);
- on a sheet: the row and the column (and the sheet);
- in a text: dx and dy. Wrapping and the gap are not the place, and neither is the paragraph or the character the
  object hangs from.

One function says it for all ten patchers (pptx, odp, the boxes and pictures of docx and odt, the pictures and charts
of xlsx and ods): `frame_changed(before, after)` in `claudia_core/turning.py`, which answers `moved`, `resized` and
`turned` (D1720 cited there). Each patcher writes only what changed: a move writes the place, a new size the size, a
turn the turning angle.

**An object claudia read otherwise than the file has it** keeps what the file has until the person changes its frame:

- read upright because its turn cannot lie on the slide (D1022, D1721): new words keep the file's turn. Turned in
  claudia, claudia's turning angle is written. Moved or made another size (not turned), it is written as claudia holds
  it, upright, and the export reports `turn`;
- nudged onto the slide on import (D1022): new words leave it where the file has it;
- flipped (D1722) or a turned chart (D1723): the same principle.

**Notes.** Before, the pptx patch wrote place, size and turn of every object whose anything changed: a text box read
upright lost its turn when its words changed (CODE-119), a nudged one moved to its nudged place, and the round trip
through slide units moved others by an EMU or two. The loss code `turn` has no words yet (CODE-127).
