---
id: D2511
title: "The arrange commands live in the arrange bar only, not in Format ▸ Arrange"
status: current
applies-to: creates
date: 2026-12-11
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-11)"
supersedes: []
superseded-by: []
---

# D2511 · The arrange commands live in the arrange bar only, not in Format ▸ Arrange

**Aligning, distributing, same size, stack, dock, fill, stretch and swap are reached through the arrange bar alone.
Format ▸ Arrange keeps only E10.33's stack order (Bring to Front, Send to Back, Objects Here…); it gets no align,
distribute or size entries and no *Show Arrange Bar*.**

* The bar already offers every command, with its "relative to" choice and its preview, and Tab and the arrow keys
  reach it, so the menu would only repeat it.
* As the bar shows over two or more objects, one object alone is not aligned to the slide for now.
* The story's last task (Taiga #934, Format ▸ Arrange entries) is dropped.

**Notes.** The owner, 2026-12-11, after seeing the three ways the entries could be laid out (the menu definition has
one level of submenus, so the mock-up's Format ▸ Arrange ▸ Align ▸ … would have needed a second level in every
client's menus). Rejected: nesting them, sibling submenus beside Arrange ▸, one long Arrange ▸ flyout, and a slim
Arrange ▸ with *Show Arrange Bar* and the six aligns.
