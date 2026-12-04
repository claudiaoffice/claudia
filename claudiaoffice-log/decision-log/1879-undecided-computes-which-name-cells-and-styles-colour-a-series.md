---
id: D1879
title: "Which name cells and which styles colour a series, and with which colour"
status: undecided
applies-to: computes
date: 2026-12-04
round: "Charts: series colours from name cells (E6.33, task #606 slice C, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1879 · Which name cells and which styles colour a series, and with which colour

**Draft, waiting for review.** What the owner's answers of 2026-12-04 settle about D1878; everything else is asked in
`specs/computes/chart-series-colours.review.md`.

**Every style counts except a built-in one** (`origin == "builtin"`): a template's style, a style a person made, one
made by formatting a cell by hand (a style still to name), one an opened file brought, as long as no other name in the
chart shares it.

**The background is the one the cell shows**, taken from the style's parents where the style does not set it. A
palette colour (`@accent/14`) gives that palette colour at full strength, so a change of the palette or the theme
recolours the chart.

**The name cell** is the header cell when the series are in columns, the first cell of the row when they are in rows;
a source without a header row has none, and its series are coloured by position.

**"The first that is free"** of the eight colours of D1864: a colour is taken only by a name cell's colour exactly equal
to it. Near colours are not compared.

**Notes.** "Name cell" is a word of this rule, not of the glossary. The mock-up is
`notes/mockups/computes-name-cell-colours.svg`.
