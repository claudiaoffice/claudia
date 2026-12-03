# Review of `chart-channels.feature` (draft of 2026-12-03)

How to answer: "ok" accepts the proposal; anything else replaces it. What was settled on 2026-12-03 is not asked again.
"Ran" means seen in a probe run on 2026-12-03 at `e6552fb2`; "read" means only read in the code.

**Please look first at Q1, Q6, Q13, Q16 and Q21:** they change what a person sees or has today, or decide a trade-off.

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 1 | Today a bar chart draws every column after the first, so a text column is a series of zeros (D207: by shape, never by contents). May automatic Value leave out columns that hold only texts? | Yes, and the panel says "Not in the chart: …". The first column stays the categories whatever it holds. Supersedes D207 in part. No recording has such a column (read). | |
| 2 | A column with a header and nothing below it. | Counts as numbers, so its series is there before its first number. | |
| 3 | What are columns and rows called in the dropdowns without a header? | "Column C", "Row 2", as on the sheet. In the chart the generated names stay ("Series 1"), as recorded. | |
| 4 | The order of several value columns. | That of the table. An order of one's own can come later. | |
| 5 | The channels when the source, or series in columns or rows, changes. | Back to automatic: they point into the old source. Another kind keeps the channels it also has. | |
| 6 | Two rows with the same category (and split value), when a chart never adds up. | The rows are drawn as they are, so bars lie over each other, as today (read); the panel says so and names the pivot table. The alternative is to refuse. | |
| 7 | An empty cell in the split column. | A series "(empty)"; nothing is dropped. | |
| 8 | How many series may a split make? | 64, the number that look different (D1864). More is refused in words; a chart already there says it instead of drawing. | |
| 9 | Is a time of day (`hh:mm`, `[h]:mm`) a date? | No. `kind_of` calls both "time" (ran); only "date" counts, which includes a date with a time. | |
| 10 | A column of dates as an automatic value. | Left out, and said. | |
| 11 | Cells show dates in the reader's language; a figure is made by the server and is the same for everybody today. | The figure is asked for in the reader's language. Files use English month names; printing uses the language of who prints. | |
| 12 | A table is given other cells. Which column ids stay? | A column still on the same column of the same sheet keeps its id; the others get new ones; never matched by header. So a table moved elsewhere loses the chosen channels of its charts. | |
| 13 | Renaming a name empties its charts today (ran; D609 says so on purpose). | Format 3 stores the id of the name, so the chart survives. Supersedes D609 in part. The other side: deleting a name and making a new one of the same text no longer revives a chart. | |
| 14 | Deleting the header row of a table, or of cells with "First row is a header". | The next row becomes the header, as a table does today (ran). | |
| 15 | Two columns of one name in a `SQL()` result read `SUM(Amount)` and `SUM(Amount)_2` (ran). The `_2` is a position in disguise. | Neither can be chosen; the panel suggests `AS`. Automatic still draws both. Names match without regard to case, as SQLite's do. | |
| 16 | A pivot table with a column field has two header rows. A chart of it takes the upper one (ran): its series are "Quarter", "Series 2" and "Series 3", and "Region" and "Total" are categories. | The reader asks the pivot for its last header row, and leaves the total row and total column out; the total column can be chosen. Its columns go by header, as for `SQL()`. Leaving totals out is a matter of taste; the header row is a bug either way. | |
| 17 | Undoing a deletion after a colleague changed the chart. | The rows come back, the colleague's change stays, and the range takes the rows back in. A chart the colleague gave other cells keeps those. The alternative is to refuse the undo. | |
| 18 | Removing a sheet a chart reads is refused today (ran); a formula would become `#REF!`. | Stays refused, with the chart's name: today the message shows the internal id, "g2" (ran). A chart whose cells are all deleted no longer holds its sheet. | |
| 19 | How does one say "none", when clearing the field means automatic? | A tick before each axis title; off is none. | |
| 20 | The automatic Y title with several value columns. Today it is the header of the first (read). | None: the legend names them. X: the header of Category. With series in rows: the same after turning. | |
| 21 | Manager in "Sales" is left out between drawn columns, so the cells are not contiguous. By settled point 8 a chart of such a table, a chart in xlsx and ods today, becomes a loss. | As settled. But it costs something people have now. A file can name the cells of each series separately, so only reading such a chart back would be lost: you may prefer that. | |
| 22 | Channels chosen by hand that draw exactly what a contiguous range does. | A chart in the file, no loss. | |
| 23 | An automatic axis title in a file. | Its words at export, and a reported loss, like a chart that follows a name (D462). On import a title is typed, a missing one none. | |
| 24 | Truth values. | Count as numbers, 1 and 0, as bars have them today; also accepted by Split by. | |
| 25 | A number format belongs to the cell (D1410), but E1.16 is not built; the code takes it from the style of the cell's words (read). | One function asks for a cell's number format, so E1.16 changes one place. Slice A does not wait for it. | |
| 26 | `SQL()` gives a date as a number; a cell of a result shows a date only if its style does. | The same rule: the number format of the cells the result fills. | |
| 27 | What "the chart says" means on a sheet, a slide and paper. | A line in the empty frame of the chart, in the reader's language, printed too. A chart of which something can be drawn is drawn, and only the panel says what is missing. | |
| 28 | Who makes the ids of columns of a range without a header row? | Every named range has them, but only a table's are used (D1862). | |
