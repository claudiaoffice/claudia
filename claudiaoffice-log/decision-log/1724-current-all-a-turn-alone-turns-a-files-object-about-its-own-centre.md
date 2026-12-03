---
id: D1724
title: "A turn alone turns an object of a kept OpenDocument file about the centre it has in the file, in the file's own coordinates"
status: current
applies-to: all
date: 2026-11-30
round: "Rotation through the office files (branch rotation-files): E10.32, CODE-120, CODE-122"
supersedes: []
superseded-by: []
---

# D1724 · A turn alone turns a file's object about its own centre

**Decided 2026-11-30** by the owner (CODE-120, CODE-122).

**Rule.** An object of a kept odt, ods or odp that is turned in claudia, but not moved, is turned about the centre it
has in the file, in the file's own coordinates, and keeps its style: a frame of an odt placed from the paragraph or the
page stays placed from it, a picture of an ods in a cell keeps its offset in the cell (as an xlsx keeps it). Turned
back to 0°, it stands where the file had it: its `svg:x` and `svg:y` are the corner of its unturned frame. Made another
size and not moved, it keeps that corner, as claudia keeps its anchor.

One function does it for the three formats: `turned_in_place` in `claudia_odf_io/transform.py`, which reads the file's
own corner, size and angle with `own_box` (also the one reader of a frame's place for odp, the ods charts and the odt
offsets) and says what to write; each patcher writes it its own way (a copy of the element, or a splice into the part).

A move is written as before: from claudia's anchor, measured from the character and the line (odt, D1067), the cell
(ods) or the slide (odp).

**Notes.** Before, the odt patch placed a turned frame from claudia's offset, which reads as 0, 0 for a frame placed from
anything but the character and the line, so it jumped (CODE-120); the ods patch counted a turn as a move and put the
picture at its cell's corner (CODE-122).
