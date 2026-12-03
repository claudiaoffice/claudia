---
id: D1863
title: "The preview of a chart is the figure of a draft, made on demand and kept nowhere"
status: current
applies-to: computes
date: 2026-12-02
round: "Charts: the catalogue of chart kinds (E6.33, task #605, branch e6-33-charts)"
supersedes: []
superseded-by: []
---

# D1863 · The preview of a chart is the figure of a draft, made on demand and kept nowhere

**`preview_figure(draft)` answers with the figure of a definition that is not in the document.** It reads the live cells
through the same code as `chart_figure`, so a preview and the inserted chart cannot differ; it writes nothing to the
history and keeps nothing on the server. It needs the right to insert a chart. The client asks about 200 ms after a
change, asks again when the source's cells change, and drops an answer that a later one has overtaken. An incomplete
draft shows the kind's sample data, labelled as such; a refused one shows the reason in words.

**Notes.** Settled by the owner on 2026-12-02 (grilling Q8). Extends D205, whose pull-based figures stay as they are;
the pattern is that of `sql_preview` and `random_preview`.
