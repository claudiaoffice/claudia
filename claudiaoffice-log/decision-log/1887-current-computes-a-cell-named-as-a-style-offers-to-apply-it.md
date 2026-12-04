---
id: D1887
title: "A cell whose text is the name of a style offers to apply it first in its menu"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: series colours from name cells (E6.33, task #606 slice C, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1887 · A cell whose text is the name of a style offers to apply it first in its menu

**While a cell's text is the name of a style that counts for D1879 (not a built-in one), the first entry of its context
menu is "Apply style “Revenue”"** (German: Stil „Umsatz“ anwenden). It is the one place where a name meets a style:
there is still no matching by name (D1878), only an offer a person takes or leaves. It is part of slice C.

* The text is compared as style names are: case and extra spaces do not count. Not for a hidden style, not when the cell
  has the style already, not for someone who may only look.
* It goes into the slots of the cell the style fits: both for a paragraph style, the box for a box style (D305, D316),
  whose background colours a series as well. A shape's outline style fits no slot of a cell and is not offered.
* It acts on the cell pressed only, whatever else is selected.
* A cell of a `SQL()` result or a pivot table is offered it as any other; the style lies on the place, so when the
  result's columns move it stays where it was (as seen, D1878).
* One step in the history, "Apply style “Revenue”", undone as one.

**Notes.** Settled by the owner on 2026-12-04 (answer 9, then "yes to all" for the review's Q12 to Q15).
