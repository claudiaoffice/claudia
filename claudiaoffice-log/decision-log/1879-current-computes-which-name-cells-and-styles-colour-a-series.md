---
id: D1879
title: "Which name cells and which styles colour a series, and with which colour"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: series colours from name cells (E6.33, task #606 slice C, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1879 · Which name cells and which styles colour a series, and with which colour

**Every style counts except a built-in one** (`origin == "builtin"`): a template's style, a style a person made, one
made by formatting a cell by hand (a style still to name), one an opened file brought, as long as no other series name
of the chart shares it. Only the names of series count for sharing: the header of the categories names no series.

**The background is the one the cell shows**, taken from the style's parents where the style does not set it. A
palette colour (`@accent/14`) gives that palette colour at full strength, so a change of the palette or the theme
recolours the chart. Every form of colour a style may hold counts (a number, `rgb()` and `hsl()` in their spellings,
the 148 colour names, `currentcolor` as the colour of the cell's words). A background nobody sees (`transparent`, a colour at no strength) and white (#FFFFFF) count as
no background: a white series is no colour.

**The name cell** is the header cell when the series are in columns, the first cell of the row when they are in rows;
a source without a header row has none, and its series are coloured by position. An empty name cell with a style of its
own counts: it is the cell at that place.

**"The first that is free"** of the eight colours of D1864: a colour is taken only by a name cell's colour exactly equal
to it. Near colours are not compared. The eight go in turn to the series without a colour of their own; only when all
eight are used do the marks of D1888 begin.

**Notes.** Settled by the owner on 2026-12-04 (ten answers, then "yes to all" for the review's Q1 and Q8 to Q11).
"Name cell" is a word of this rule, not of the glossary. The mock-up is `notes/mockups/computes-name-cell-colours.svg`.
