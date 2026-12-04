# Review of `chart-kinds-line-area-scatter.feature` (draft of 2026-12-04)

How to answer: "ok" accepts the proposal; anything else replaces it. Settled, not asked again: the three kinds on A's reader
and binder; gaps for line and area, 0 for bar (D1870); names at line ends, an option of line, on from two series (D1878);
dates as the sheet shows them (D1872); no WebGL, no maps.

"Ran" = seen in a probe on 2026-12-04: Plotly 4.2.0 in Chromium, LibreOffice 26.2 drawing hand-patched xlsx and ods
(made from today's bar export). "Read" = only read. Excel was not available: what Excel does is "read", from memory.

**Please look first at Q3, Q9, Q14, Q18 and Q25.**

## Files (handoff point 1)

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 1 | xlsx of each kind | Line: `c:lineChart`, grouping standard, `c:smooth val=0` (ran: without it LibreOffice drew curves). Area: `c:areaChart`, stacked or standard. Scatter: `c:scatterChart` "lineMarker", `c:xVal`/`c:yVal`, two value axes; no line unless Lines is on. All: `c:dispBlanksAs` gap. | |
| 2 | ods of each kind | `chart:class` line, area, scatter; `chart:stacked`; `chart:treat-empty-cells="leave-gap"`; scatter's X as `chart:domain`. A line needs a stroke style: bar's `draw:stroke="none"` makes lines invisible (ran). | |
| 3 | Where LibreOffice or Excel draw otherwise: a text in a line (LO: gap, ran; Excel: 0, read); an overlapping area's gap (LO: 0, ran). | Not reported as a loss: the data and the kind are in the file, only the drawing of a missing value differs. | |
| 4 | Names at line ends in a file | A label with the series name on each line's last point: xlsx `c:dLbl` + `showSerName` (ran: LibreOffice draws it), ods `chart:data-label-series` on a data point (LibreOffice writes it so, ran; I did not see it drawn). Read back: such labels on every last point mean the option is on. | |
| 5 | Recordings | As for bar: `recordings/line`, `area`, `scatter` (figure, xlsx, ods, what comes back), about 8 cases each: gaps, text/error/truth cells, one row, dates out of order, split (a loss), names at ends, stacked off, Lines on. A script draws each file with LibreOffice into PNGs for a person to look at; not compared by pixel. | |
| 6 | What of a file's line/area/scatter claudia takes as its own | Only what it writes itself (Q1, Q2). Smoothed, stepped, 3D, stacked to 100 %, with up-down bars or drop lines: left in the file and counted, as D462 does. | |

## Pictures (point 2)

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 7 | A kind with no chart in a format: a picture or a loss? | Loss for now (D1877); line, area and scatter all have native charts, so B needs no picture. Server pictures would need either the client's SVG sent with the export (print already makes one, `chart-picture.ts`; but no browser, no picture), or a headless Chromium or Kaleido on the server (about 150 MB, a process per export). A story of its own (#607). | |

## Channels (point 3)

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 8 | Channel names | Line and area: bar's Category and Value, so switching between them keeps a choice. Scatter: X and Y; from bar, Value becomes Y. | |
| 9 | Scatter's X | Numbers or dates, not texts (a text column is not offered). Automatic: the first column if it holds numbers or dates, else the first column of numbers; Y takes the other numbers. "Sales" gives X Amount, Y Costs. Departs from D207 for scatter only. | |
| 10 | A row with a text, error or empty cell in X or Y | No point; the panel says how many rows have none. | |
| 11 | Split by | Applies to all three (D1871). Line and area: categories joined as for bar, a missing pair is a gap. Scatter: each series only its own rows, nothing joined. | |
| 12 | Rows with the same X | Line and area: as bar, drawn as they are, the panel names the pivot table. Scatter: normal, nothing said (binder.py says it for every kind today). | |
| 13 | Several Y columns in a scatter | Yes, one series each over the same X. | |

## Area (point 4)

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 14 | Stacked or overlapping by default | Stacked (option "Stacked", on). Overlapping areas hide each other (ran, Plotly and LibreOffice). Off: overlapping and see-through. | |
| 15 | A gap in a stacked area | 0: the band is 0 thick there, as Plotly and LibreOffice do (ran); the panel says so. Overlapping: a real gap; Plotly fills across it (ran), so each run becomes its own area. | |

## Line (point 5)

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 16 | Markers | Option "Markers", off. A value with no neighbour (one row, between gaps) is always a dot: Plotly draws nothing for it otherwise (ran). | |
| 17 | One row | A dot per series, for line and area alike. | |
| 18 | Spacing along X | Dates: by time, labels as the cells show them (D1872), as LibreOffice's date axis does (ran). Texts and numbers: one step per row, as bar. Spacing by value is what scatter is for. | |
| 19 | Dates out of order | Drawn in the order of the rows, so the line goes back; the panel says the days are not in order and that sorting helps. LibreOffice does the same with an xlsx (ran). The other way: sort by date and say nothing. | |
| 20 | Scatter's "Lines" | Off; on, the points are joined in the order of the rows. | |

## Options (point 6)

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 21 | Options and defaults | Line: Gridlines on, Markers off, Names at the ends of lines. Area: Gridlines on, Stacked on. Scatter: Gridlines on (both ways), Lines off. | |
| 22 | "On from two series" depends on the data, but options are yes/no with a fixed default | The option is stored as automatic until a person sets it, as axis titles are (D1875): automatic is on from two series. Once set, it stays. | |
| 23 | Names at ends and the legend | While names are on, the lines named at their ends are not in the legend (no legend at all for a line chart alone). | |
| 24 | How a name looks | Right of the last value, in the text colour (four of the eight colours are under 4.5 as words, D1878); moved apart when two would touch; cut with "…" after 16 characters, whole on pointing. | |

## Anything else (point 7)

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 25 | A bar chart over dates in xlsx: LibreOffice makes a time axis of it and writes plain numbers (46082) under it (ran, today's export; `c:auto val=1`, `numFmt General`). Against D1872. | Fix it in B: bar writes a category axis that is not a date axis; its recording changes, a named exception like D1872's. Line and area write a date axis with the cells' number format. | |
| 26 | Purposes in the picker | Line, Area: "Show change over time". Scatter: "Show how two measures relate". Order: Bar, Line, Area, Scatter. | |
| 27 | Same background, two series (D1878) | Line: the later one dashed. Area: hatched. Scatter: another marker shape. | |
| 28 | Not in B | Error bars, bubble size, point labels, log axes, a second Y axis, "connect across gaps" (Excel has it). Later, each when asked for. | |
| 29 | A time of day as X (a number, D1872) | Line: one step per row; scatter: by value. No time axis. | |
