---
id: D1755
title: "Groups and the stack order go through pptx and odp"
status: current
applies-to: creates
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1755 · Groups and the stack order go through pptx and odp

**A pptx group shape (`p:grpSp`) and an odp group (`draw:g`) are read as a group with its members, nested as in the file, and written back as one;** the child coordinates are scaled into the group's frame when read, and a group's turn is its turning angle. A group that the file turns and that holds a chart or a table is read upright, with the loss `turn` (D1748). The order of a slide's objects is read and written at the file's edge (pptx and odp list their shapes back to front, D1740), also into a kept file: reordering and grouping the objects of a slide are now written, which D219 refused (`UnsupportedEdit`).

**Notes.** E10.34 acceptance ("pptx and odp groups come in as groups, go out as groups, and nest") and the owner's "ODP and PPTX need groups added for import and export" (2026-12-01). Until now both readers dropped a group and reported the loss `group`. Tested as `@io` tests in `claudia-creates-io` on fixtures written as PowerPoint and LibreOffice write them; PowerPoint cannot be run here.
