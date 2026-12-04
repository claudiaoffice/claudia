---
id: D1870
title: "One reader gives typed columns, one binder fills the channels; a chart kind is declarations and a draw"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: editing and channels (E6.33, task #606 slice A, branch e6-33-channels)"
supersedes: []
superseded-by: []
---

# D1870 · One reader gives typed columns, one binder fills the channels; a chart kind is declarations and a draw

**One reader turns any source into typed columns** and transposes once when series are in rows. `read_series` and the
`read` of each kind go.

**A channel declares** the types it accepts (number, date, category, any), whether it takes one column or many, and what
a missing value does: 0 or a gap. Bar's empty, text and error cells stay 0.

**One binder** fills the channels left unset from those declarations and reports the columns it left out. A chart kind is
then its declarations and a `draw`. A chart never adds up or averages; each subplot has one source. The recordings of
D1866 guard the switch.

**Notes.** Settled by the owner on 2026-12-03. Why: Plotly 4.2.0 has 47 trace types; without WebGL (11), maps (5) and table, 30 remain, and all can
be fed from a list of columns.

**Automatic channels, accepted 2026-12-04:** the first column gives the categories whatever it holds (D207); Value takes the
others that hold numbers, in the order of the table. A column with a number or a truth value in it is numbers, and so is an
empty one or one of errors only; a column of texts and one of dates are left out, and the panel says "Not in the chart: …".
In the dropdowns a column goes by its header or its letter, a row by its number. Choosing another source or direction
returns the channels to automatic; another kind keeps those it also has. Rows that share a category are drawn as they are,
and the panel names the pivot table. A chart of a pivot table reads its last header row and leaves its totals out; the total
column can be chosen. With nothing to draw a chart says why in its frame, in the reader's language, also on paper; what only
misses a part is said in the panel. A chart with nothing to draw is not inserted, unless it waits for a result.
