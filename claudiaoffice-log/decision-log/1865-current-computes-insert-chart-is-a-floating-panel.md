---
id: D1865
title: "Insert ▸ Chart… opens a floating panel beside the sheet, with a live preview"
status: current
applies-to: computes
date: 2026-12-02
round: "Charts: the catalogue of chart kinds (E6.33, task #605, branch e6-33-charts)"
supersedes: []
superseded-by: []
---

# D1865 · Insert ▸ Chart… opens a floating panel beside the sheet, with a live preview

**The panel takes the place of the modal insert-chart dialog** and works like Search & Replace (D282): at the right of
the document, movable (D520), a bottom sheet in a narrow window, and the sheet stays editable. From the top: the
preview, then source, kind, channels, options, titles, "Show as" (D1475) and the name. Channel dropdowns show
"Automatic" only until #606. Kinds that do not exist yet are not shown (the "soon" marks of D609 go).

* The source is the selection at opening; "Use selection" replaces it, and selecting other cells does not.
* Insert closes the panel and shows the chart. Esc closes it and discards the draft.
* Opening Search & Replace closes the panel when nothing in it was changed; otherwise both are open.
* When the source is deleted the preview says so and Insert is disabled.

**Notes.** Settled by the owner on 2026-12-02 (grilling Q2, Q3, Q4, Q14). "Chart…" in a chart's context menu, which
opens the panel on an existing chart, is #606.

**Extended, 2026-12-03, by D1876:** the panel also changes a chart that exists.
