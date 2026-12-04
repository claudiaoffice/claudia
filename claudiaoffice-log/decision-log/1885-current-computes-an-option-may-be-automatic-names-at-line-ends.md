---
id: D1885
title: "An option may be automatic until a person sets it; names at the ends of lines take the legend's place"
status: current
applies-to: computes
date: 2026-12-04
round: "Charts: line, area and scatter (E6.33, task #606 slice B, branch e6-33-channels-build)"
supersedes: []
superseded-by: []
---

# D1885 · An option may be automatic until a person sets it; names at the ends of lines take the legend's place

**Options and their defaults** (Q21): Line: Gridlines on, Markers off, Names at the ends of lines. Area: Gridlines on,
Stacked on. Scatter: Gridlines on (both ways), Lines off.

**An option may be stored as automatic** (Q22), as an axis title is (D1875): "Names at the ends of lines" is `null`
until a person sets it, and is then on from two series. The panel shows it as the chart has it. Once set, it stays.

**While names are at the ends of lines, the legend goes** (Q23): a line chart has no legend then. In a file, too, there
is none; read back, such a chart has its legend on.

**How a name looks** (Q24): right of the last value, in the text colour (four of the eight colours are under 4.5 as
words, D1878); moved apart when two would lie on each other (at least 7 percent of what the values span); cut with "…"
after 16 characters, whole when pointed at.

**Notes.** Accepted by the owner on 2026-12-04. Built: `OptionDef.automatic`, `ChartKind.effective`; `preview_figure`
says what each option is for the chart.
