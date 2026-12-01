---
id: D1747
title: "A group lies where its front-most member lay, by the Group command and by a drop alike; members keep their order"
status: current
applies-to: creates
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1747 · A group lies where its front-most member lay, by the Group command and by a drop alike; members keep their order

**Format ▸ Group (Ctrl+Shift+Alt+2, a placeholder) and a drop in the list (D1750) follow one rule, in one place on the server:** the new group takes the place of its front-most member; an object that lay between the members ends up behind the group; the members keep their order inside it (an object dropped from the back side becomes the last member). Format ▸ Ungroup (Ctrl+Shift+Alt+3) lets one level go. Group, Ungroup and every change of membership are one command and one entry each (`core.GroupObjects`, `core.UngroupObject`), with an exact undo. Group is offered for two or more objects, Ungroup for a group (D1600).

**Notes.** The owner, 2026-12-01: "drop follows the Group command". The slide's preview while dragging (D1750) is the safeguard against a surprise.
