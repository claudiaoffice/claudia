---
id: D1757
title: "A paste that would lie over an object at the same corner is shifted one step of the grid right and down, again for each copy there"
status: current
applies-to: creates
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1757 · A paste that would lie over an object at the same corner is shifted one step of the grid right and down, again for each copy there

**What is pasted lands where it was copied from; if an object of the slide already has its corner there, everything pasted together moves one step of the slide's grid (50 units, E10.15) right and down, and again, until none of it lies with its corner on another object's.** So a copy pasted onto its original is seen at once, and pasting again lays the copies out like cards; a paste onto another slide, where nothing lies there, keeps the place. Each pasted object is kept on the slide: near the right or bottom edge it stays where the edge lets it. Several objects pasted at once move together, so they keep their places among one another. A member of a pasted group keeps its place in its group. The server decides the place (`ObjectModel.paste_anchors`, `paste_step`), so every client and a replay agree.

**Notes.** The owner, 2026-12-01 ("yes, shift"), answering whether a pasted object should be offset; the step of one grid square is my default, given so that what lies on the grid stays on it. Composes and computes keep a paste where it was copied (`paste_step` 0) until their stories. Adds to D1751.
