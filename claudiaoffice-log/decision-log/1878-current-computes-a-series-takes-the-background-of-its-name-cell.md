---
id: D1878
title: "A series of a chart takes the background of the cell that names it"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: the catalogue of chart kinds (E6.33, slice C of #606)"
supersedes: []
superseded-by: []
---

# D1878 · A series of a chart takes the background of the cell that names it

**A series takes the background of its name cell, if that cell has a style a person added and no other name in the chart
shares that style. Otherwise it gets one of the eight colours of D1864, by position, the first that is free.** Nothing is
stored for it, in the chart, the column or the palette: the rule can be seen by looking at the sheet.

* Only the background counts, at full strength: transparency is ignored. A style that sets no background colours nothing.
* A style that several names share tells nothing apart, so an ordinary header row (the built-in Header, a style for a whole
  row, a coloured row of an imported file) leaves the colours by position. A built-in style never counts.
* The name cell alone decides, whatever styles the cells below have. In a `SQL()` result or a pivot table it is the cell at
  that place, as seen.
* There is no matching by name. While a header is the name of a style a person added, its menu offers to apply it first.
* The series of "Split by" are coloured by position: they have no name cell.
* Two different styles with the same background: the later series is hatched or dashed in that chart, and the panel says so.
* A colour with a contrast under 3 to white is drawn as chosen, with a dark outline, and the panel says it is hard to see.
  Styles never change by themselves; dark mode is a view only.
* From the ninth series by position on, patterns (D1864). No advice on many series.

**Notes.** Settled by the owner on 2026-12-03 and 2026-12-04 (grilling Q29 to Q52). `notes/mockups/computes-name-cell-colours.svg`
has the cases, `computes-ten-series.svg` why not the text colour: ten columns of coloured numbers hide the data, and four of the
eight chart colours are under 4.5 as words. Not chosen: a notion of its own ("concept") known by its name, palette entries
(E1.14), a style stored with a column, a bar under the name, styling every value of a split column. Each adds a thing to store
or a rule one cannot see. The price: a split series may change its colour when values go. Supersedes the last paragraph of
D1862 (a concept that may own a colour). Names at the ends of lines are an option of the line kind, on from two series (slice B).

**Superseded in part, 2026-12-04, by D1888:** the patterns begin when the eight colours are used up, not with the ninth
series by position, and they are each kind's mark (hatch, dash, shape). The rest stands; D1879 says which cells and
styles count.
