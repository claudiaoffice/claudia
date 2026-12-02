---
id: D1722
title: "Claudia has no flip: a flipped pptx text box or shape comes in unflipped with `flip`, and its kept file keeps the flip"
status: current
applies-to: creates
date: 2026-11-30
round: "Rotation through the office files (branch rotation-files): E10.32, CODE-125"
supersedes: []
superseded-by: []
---

# D1722 · A flip is not held; it is reported, and the kept file keeps it

**Decided 2026-11-30** by the owner (CODE-125; review questions 4 and 5; architecture question 4).

**Rule.** Claudia has no flip. A text box or a shape of a pptx that is flipped (`flipH`, `flipV` of its `a:xfrm`)
comes in unflipped, and the import reports the new loss code `flip`. One that is flipped and turned comes in at its
turning angle; only the flip is lost. A flipped picture is refused, as before (`picture`).

A kept file keeps the flip while the object is not moved, made another size or turned in claudia (D1720). When it is,
it is written as claudia holds it, unflipped, and the export reports `flip`.

**Notes.** The pptx patch now gets the export's loss log, as the odp, docx, xlsx and ods patches do
(`claudia_server/creates.py`). The code `flip` has no words in the interface yet (CODE-127).
