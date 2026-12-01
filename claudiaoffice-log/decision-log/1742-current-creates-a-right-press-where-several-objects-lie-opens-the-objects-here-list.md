---
id: D1742
title: "A right press where more than one object lies opens the Objects here list; dragging a row changes the order"
status: current
applies-to: creates
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1742 · A right press where more than one object lies opens the Objects here list; dragging a row changes the order

**A right press where more than one object or group lies under the pointer (a group counts once) opens the list *Objects here* instead of an object's menu;** with one object its menu opens, with none the slide's. No exception for an object as large as the slide. The right press selects nothing; an earlier selection and its hold stay. The list shows the spot first, with a switch at its foot to the whole slide; rows are front first, the top one marked FRONT and the last BACK, each with a grip, a small picture, the name and the kind; a row pointed at or focused is outlined on the slide, also where it is covered. A left press on a row selects that object and closes the list; a right press opens that object's menu. **Dragging a row reorders:** a line shows where it lands and the slide shows the new order while the line is there; letting go is one command and one entry (D82's preview-then-commit), Esc puts it back. Only the places of the rows shown are reused, so an object not under the pointer keeps its place. A row a colleague holds can be passed but not moved: it shows her colour and has no grip. **This changes the object interaction contract's row *Right press on an object*** (`notes/object-interaction-contract.md`) for a spot where more than one object lies; the contract's text changes when this is built.

**Notes.** The owner's idea of 2026-11-30, with his answers of 2026-11-30 and 2026-12-01: more than one object (not three), no background exception, the right press selects nothing, the spot first. Mock-ups `creates-list-1-right-press-drag`, `creates-list-2-keyboard-held-names-other-apps`. Scenarios: `specs/creates/stack-order.feature`.
