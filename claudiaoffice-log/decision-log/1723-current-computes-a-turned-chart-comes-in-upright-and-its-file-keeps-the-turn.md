---
id: D1723
title: "A turned chart of an xlsx or ods comes in upright with `turn`, and its kept file keeps the turn until the chart is moved or resized"
status: current
applies-to: computes
date: 2026-11-30
round: "Rotation through the office files (branch rotation-files): E10.32, CODE-126"
supersedes: []
superseded-by: []
---

# D1723 · A turned chart comes in upright, and its kept file keeps the turn

**Decided 2026-11-30** by the owner (CODE-126; review question 5; architecture question 5).

**Rule.** Charts do not turn (D1021). A chart of an xlsx (`rot` of its `xdr:xfrm`) or an ods (the `draw:transform` of
its frame) that is turned comes in upright at the corner of its unturned frame, and the import reports `turn`. A kept
file keeps the turn while the chart is not moved or made another size (D1720); a new definition or new numbers do not
count. A chart that is moved or made another size is written upright, as claudia holds it, and the export reports
`turn`.

Two codes on purpose: the fresh export keeps saying `chart` with the detail `rotation` (a chart of the model with a
turn, which no command makes); the import and the patch say `turn`, as pptx and odp do.

**Notes.** Found with it and fixed under the same rule: the ods chart patch dropped the `draw:transform` of a moved
chart without a word, and a resized one kept its old transform and so turned about another centre. A chart made larger
keeps the corner of its unturned frame in the file, as an upright one keeps its `svg:x` and `svg:y`.
