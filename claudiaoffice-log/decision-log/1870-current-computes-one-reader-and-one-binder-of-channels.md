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
be fed from a list of columns. Which columns automatic channels leave out is open (review of `chart-channels.feature`, Q1).
