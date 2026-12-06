---
id: D1943
title: "A pie slice takes its category's colour; a heatmap is one colour from light to dark"
status: current
applies-to: computes
date: 2026-12-05
round: "Charts: pie, histogram, box and heatmap (E6.33, task #607, branch e6-33-pie-histogram-box-heatmap)"
supersedes: []
superseded-by: []
---

# D1943 · A pie slice takes its category's colour; a heatmap is one colour from light to dark

**A pie slice takes the colour of its category's name cell**, by the rules of slice C (D1878, D1879, D1926); the others
take the first free of the eight colours, by position. With more than eight categories the seven largest keep their
slices and the rest go into one grey slice "Other", whose tooltip names them and their sum; no patterns (Q5).

**A heatmap is sequential**: one colour from light to dark, with a colour bar of the values; the styles' colours do not
apply. When the values have both signs it is diverging: two colours meeting at a neutral grey at 0 (Q6).

**Notes.** Settled by the owner on 2026-12-05 (grilling of #607, Q5, Q6).
