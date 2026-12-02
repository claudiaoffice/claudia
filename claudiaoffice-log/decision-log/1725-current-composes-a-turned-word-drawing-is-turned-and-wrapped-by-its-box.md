---
id: D1725
title: "A kept Word drawing without a transform gets one when it is turned, and a turned drawing's wrap extent is its box"
status: current
applies-to: composes
date: 2026-11-30
round: "Rotation through the office files (branch rotation-files): E10.32, CODE-121"
supersedes: []
superseded-by: []
---

# D1725 · A turned Word drawing is turned, and the words wrap round its box

**Decided 2026-11-30** by the owner (CODE-121; architecture question 7).

**Rule.** A drawing of a kept docx that has no `a:xfrm` (Word writes some that way) gets one when it is turned in
claudia: the first child of its `wps:spPr` or `pic:spPr`, its `a:ext` the drawing's `wp:extent`. Then the turn is
written in it.

A turned drawing, fresh or kept, says in its `wp:effectExtent` how far the box that holds it reaches beyond its frame
(D1226), plus half the width of its line, on each side, as LibreOffice writes it, never less than 0 (checked against
LibreOffice 24.2: a box of 1143000 × 571500 EMU turned by 20° with a line of 19050 EMU, 73025 and 187960 EMU, which this
rule meets to a twip). The box is the one `turned_extent` gives, in whole EMU and integer arithmetic (D910).
`docx_effect_extent` in `claudia_composes_io/_wrap.py` is the one place.

An upright drawing keeps what it had: none (`0 0 0 0`) in a fresh file, and in a kept file what the file says, until it
is turned or, turned, made another size.

**Notes.** One `a:xfrm` writer for the three Office formats: `transform_in` and `set_turn` in `claudia_opc_io/drawingml.py`
replace the xlsx picture patch's copy and the two of docx.
