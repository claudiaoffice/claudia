# Review of `chart-series-colours.feature` (draft of 2026-12-04)

How to answer: "ok" accepts the proposal; anything else replaces it. Settled, not asked again: D1878 and the owner's ten
answers of 2026-12-04 (every style but a built-in one counts; a palette colour at full strength; the background the cell
shows; header cell or the row's first cell; "first free" by exact colour only; files as drawn, read back from the cells;
the panel's two sentences only; recolour at once everywhere; "Apply style" in the cell menu; no glossary entry). They
are the drafts D1879, D1886 and D1887. Slice B's Q27 (line dashed, area hatched, scatter another shape) is taken as
accepted.

"Read" = only read in the code, nothing run. Contrasts were worked out with `claudia_core.palette.contrast` (ran).

**Please look first at Q1, Q2, Q9 and Q22.**

## Colours

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 1 | Ten series, two with colours of their own. D1878 says patterns "from the ninth series by position". | The eight go in turn to the series without a colour of their own; patterns begin only when all eight are used. So here no pattern at all. Other way: series 9 and 10 patterned while two of the eight are unused. | |
| 2 | What a "pattern" is for each kind, from the ninth series on. Read: line, area and scatter repeat the colour with no pattern today (`chart_kinds/line.py:23`, `area.py:21,52`, `scatter.py:20`), against D1864. | The marks of a clash: bar and area hatched, line dashed, scatter another marker shape; each further round the next mark. | |
| 3 | Three or more series with one background | Each later one the next mark: hatches `/ \ x`, dashes dash, dot, dash-dot, shapes square, diamond, triangle. | |
| 4 | The dark outline | The palette's text colour (#1F1A33). Bar and point: 1 px around. Line: 1 px edge on each side. Area: its top edge 1.5 px; the fill stays see-through as it is. | |
| 5 | Panel words | "Profit has the same colour as Cost and is hatched." (dashed, drawn in another shape) and "Cost is hard to see on white." German: „Gewinn hat dieselbe Farbe wie Kosten und ist schraffiert.“, „Kosten ist auf Weiß schwer zu sehen.“ | |
| 6 | The legend | Shows each series as drawn: hatch, dash, shape, outline. | |
| 7 | Hover | Unchanged: name and value, no colour words. | |

## Which backgrounds

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 8 | A background nobody sees: `transparent` (imports write it, `cell_looks.py:57`) or a palette colour at /0 | Counts as no background. | |
| 9 | A white background (#FFFFFF). Files often fill cells white. | Counts as no background: a white series is no colour. Otherwise it is drawn white with an outline and "hard to see". | |
| 10 | The category's header (Region) has the same style as one series name | Only series names count for "shares": Region names no series. | |
| 11 | An empty name cell with a style of its own (the series is called "2") | Counts: it is the cell at that place. | |

## The menu "Apply style"

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 12 | When it is offered | A text cell whose text is a style's name as style names compare (case and extra spaces ignored); not a hidden style; not when the cell has it already; not for viewers. | |
| 13 | Several cells selected | Acts on the cell right-clicked only, whose text names the style. | |
| 14 | Cells of a SQL() result or a pivot table | Offered as anywhere. The style lies on the place, so when the result's columns move, it stays where it was (D1878: as seen). | |
| 15 | Undo and history | One step, "Apply style “Revenue”", undone as one. | |

## Edges

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 16 | A style deleted while a name cell has it | Nothing of its own: the rule follows what the deletion leaves. Assign another style: that style's colour (by position if built-in). "Keep its look": the stand-in "… (kept)" is a person's style, so the colour stays. | |
| 17 | Undo of a style change | Nothing of its own: the chart follows the cells back. | |
| 18 | Redaction | Nothing: colours are never stored, so there is nothing in a past step to remove. | |
| 19 | Print | As on the screen, marks and outlines included. No grey print mode. | |
| 20 | Dark mode | The chart stays on white and is drawn as in light mode; styles do not change. Read: `ChartView.vue` has no dark mode of its own. | |
| 21 | How marks go into files | xlsx: hatch `a:pattFill` (bar does it already), dash `a:prstDash`, shape `c:marker/c:symbol`, outline `a:ln`. ods: `draw:hatch`, `draw:stroke-dash`, `chart:symbol-name`, `svg:stroke-color`. New recordings: own colours, clash, hard to see. Pictures by LibreOffice for a person, as in slice B. | |
| 22 | The preview in the open panel | Follows a style change at once too. Read: today it follows cells and names only (`ChartPanel.vue:166`), not styles. | |
| 23 | Slice B's pending scenario "Two lines of the same colour are told apart by a dash" | Moves into this file (the "What each kind draws" outline) when this one is accepted, and goes from the line file. | |
