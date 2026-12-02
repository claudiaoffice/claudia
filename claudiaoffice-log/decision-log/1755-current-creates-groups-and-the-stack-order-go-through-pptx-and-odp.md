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

**A pptx group shape (`p:grpSp`) and an odp group (`draw:g`) are read as a group with its members, nested as in the file, and written back as one;** the members' places are scaled from the group's own space (`a:chOff`, `a:chExt`) into its frame when read, a group's turn is its turning angle, and a group read is fitted around its members (D1746). **A group that holds something the model does not show (a table, a chart, a shape outside the three), or fewer than two things, stays whole in the file** with the loss `group`, as a table does (owner, 2026-12-02). **An odp group has no turn of its own:** a turned group is written as its members, turned where they lie, and comes back upright; the export says so with the loss `group-turn` (owner, 2026-12-02). The order of a slide's objects is read and written at the file's edge (pptx and odp list their shapes back to front, D1740), also into a kept file: reordering and grouping the objects of a slide are now written, which D219 refused (`UnsupportedEdit`). In a kept file, what the model does not show keeps lying in front of the shape it lay in front of; a group made is a new group shape, one taken apart is gone.

**Notes.** E10.34 acceptance ("pptx and odp groups come in as groups, go out as groups, and nest") and the owner's "ODP and PPTX need groups added for import and export" (2026-12-01). Until now both readers dropped a group and reported the loss `group`. Tested as `@io` tests in `claudia-creates-io` (`test_groups_files.py`) on fixtures written as PowerPoint and LibreOffice write them, and by hand through LibreOffice 24.2 here (both directions, a kept file each); PowerPoint cannot be run here. The sentence of the first version that a turned group holding a chart or a table is read upright was dropped: neither reader models a chart or a table, so such a group stays whole in the file.
