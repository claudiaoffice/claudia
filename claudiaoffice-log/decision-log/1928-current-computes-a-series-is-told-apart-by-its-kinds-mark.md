---
id: D1928
title: "A series that repeats a colour is told apart by its kind's mark; a colour hard to see gets a dark outline"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: series colours from name cells (E6.33, task #606 slice C, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1928 · A series that repeats a colour is told apart by its kind's mark; a colour hard to see gets a dark outline

**A series whose colour an earlier series has already is marked as its kind marks:** a bar and an area are hatched, a
line is dashed, the points of a scatter chart are drawn in another shape. That is so for two names with two styles of
one background, and for the series by position once all eight colours of D1864 are used (D1879), in every kind. Each
further series of the same colour takes the next mark: hatches `/ \ x - | + .`, dashes dash, dot, dash-dot, long dash,
long dash-dot, long dash-dot-dot, short dash; shapes square, diamond, triangle, x, cross, star, bar.

**A colour with a contrast under 3 to white is drawn as chosen with a dark outline**, the palette's text colour
#1F1A33: 1 px around a bar and a point, a dark edge of 1 px each side of a line, the top edge of an area dark at 1.5 px
with its fill see-through as before.

**Supersedes D1878 and D1864 in part:** patterns no longer begin with the ninth series by position, but when the eight
colours are used up (two series with colours of their own leave two of the eight free for the ninth and tenth); and a
line, an area and a scatter chart mark a repeated colour too, where they repeated it plainly (slice B).

**Notes.** Settled by the owner on 2026-12-04 ("yes to all" for the review's Q1 to Q4 and Q23). Slice B's pending
scenario "Two lines of the same colour are told apart by a dash" is the outline "What each kind draws" of
`chart-series-colours.feature`.

**In files** the marks and outlines are written as drawn. LibreOffice draws neither the dark edge of a line (a glow
in xlsx and ods) nor the outline of a point in a scatter chart, and ods has no place for the latter; the owner
accepted that on 2026-12-04 rather than drawing such a line or point darker in files only. Bars, areas, hatches,
dashes and shapes show in both formats.
