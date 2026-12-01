---
id: D1746
title: "An object group is an object of kind group and the holder of its members; it has its own frame and turning angle, and its members follow it"
status: current
applies-to: all
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1746 · An object group is an object of kind group and the holder of its members; it has its own frame and turning angle, and its members follow it

**A group is an object of the kind `group`, with a body like any object (its name, its frame, its turning angle, no style of its own) and the app's anchor. Its members are objects whose anchor is a `GroupAnchor(group, x, y)`: their place in the group's upright frame.** The group is their holder, as a slide is the holder of what lies on it, so the members' order is the group's own object stack, kept like any other (`ObjectStacks`, D1753). The group's frame always fits its members: when a member is moved or resized inside it, the group is refitted in the same command, and a refit of a turned group shifts the whole group by at most one unit, never one member against another. A group turns about its centre and its members keep their own angle relative to it; scaling a group scales the frames and places of its members, not the size of their words or the width of their lines. A group has two or more members; when the second-last leaves, the group goes ("Group 1 had one object left and is gone."). Groups nest eight deep at most ("Groups go eight deep at most"). Delete on a group takes its members away too; Ungroup gives them back with their names, places and order. A press on a member selects the group; Enter or a double click goes inside, the rest of the slide is veiled and the bar names the way; Esc leaves one level. An object that follows a layout placeholder cannot be grouped (when placeholders exist, E10.4).

**Notes.** Owner, 2026-12-01: a group has its own angle ("1. yes"), the refit ("3. Yes"), and A of the architecture note, a member points at its group ("A it is"); the glossary's *Holder* now includes the object group. Rejected: a member list in the group's body (B), which would say membership twice; a turn applied to each member's frame (Q), which drifts and has no angle to show. Old files need not be read (pre-release), so no file section was added. Design: `notes/e10-1-architecture.md`.
