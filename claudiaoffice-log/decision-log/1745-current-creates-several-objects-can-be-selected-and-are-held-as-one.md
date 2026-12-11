---
id: D1745
title: "Several objects can be selected at once and are held as one; they move, delete, copy and arrange together, and are grouped to scale or turn"
status: current
applies-to: creates
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1745 · Several objects can be selected at once and are held as one; they move, delete, copy and arrange together, and are grouped to scale or turn

**Several objects are selected with Shift and a press, a frame drawn on the empty slide (it takes what lies wholly inside), Edit ▸ Select all objects (Ctrl+A when the slide has the focus and no words are being written; inside words Ctrl+A selects the words), or several rows of the list.** The selection is one hold (an `ObjectSet` of their ids, D82), shown as their frames without handles. Together they move, are deleted, copied, cut and arranged (Bring to front keeps their order among themselves), each as one command and one entry; they cannot be scaled or turned: Group is the way (D1746). A colleague's press on one of them is refused with who holds it. Select all and a frame leave out what a colleague holds and say so. The selection lives in the shared web session (`BaseSession`) so computes and composes get it with their stories.

**Notes.** E10.13 listed multiple selection as open since the first draft (D77); moved into E10.34 on 2026-12-01. The server already took a selection of up to 64 objects; only the web selected one. Answers to `groups.review.md`, 2026-12-01.
