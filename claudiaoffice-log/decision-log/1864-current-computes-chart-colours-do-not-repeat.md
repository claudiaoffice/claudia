---
id: D1864
title: "Series five to eight get colours of their own, and later ones a pattern; the screen and the files share one colour function"
status: current
applies-to: computes
date: 2026-12-02
round: "Charts: the catalogue of chart kinds (E6.33, task #605, branch e6-33-charts)"
supersedes: []
superseded-by: []
---

# D1864 · Series five to eight get colours of their own, and later ones a pattern; the screen and the files share one colour function

**No two of a chart's series look alike.** Series one to four keep the colours of D206, five to eight get four more, and
the ninth and later repeat the eight with a pattern fill. The eight are checked in their order by the validator D206
names. The figure, xlsx and ods take the colours from one function.

**Supersedes D206 in part:** the fifth series no longer folds into "Other", which would add values up: wrong for
averages, and not a chart over the same cells in a file. The code never did it; it repeated the four colours.

**Notes.** Settled by the owner on 2026-12-02 (grilling Q10): a commit of its own after the refactoring (D1866). If no
eight colours pass, the owner decides. An xlsx or ods exported before with five or more series is no longer recognised
as drawn by claudia and keeps its drawing until the chart's definition changes (D462, D463). Not chosen for #605: one
colour per concept (D1862), because any two colours can then be neighbours, and teal and rose fail that check for
red-green colour blindness (ΔE 4.5 against a target of 8).

**As built (2026-12-02).** Five to eight are brick, blue, olive and plum (`#B03A2E, #2A78D6, #7A5A00, #A02D7A`); the eight pass
the validator in order (colour blindness ΔE 10.2, normal vision ΔE 15.5 between neighbours, light surface). Seven patterns
follow the solid fills, so 64 series differ; a larger chart begins again. An ods defines its hatches in the `styles.xml`
of the chart's folder. `claudia_computes.chart_colours`.

**Superseded in part, 2026-12-04, by D1928:** a series repeats a colour with a pattern only when all eight are used,
which a name cell's colour may delay (D1879), and a line, an area and a scatter chart mark it as their kind does (a
dash, a hatch, a shape). The eight colours and their order stand.
