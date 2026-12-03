---
id: D1877
title: "A chart that cannot be native over contiguous cells is a reported loss for now"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: editing and channels (E6.33, task #606 slice A, branch e6-33-channels)"
supersedes: []
superseded-by: []
---

# D1877 · A chart that cannot be native over contiguous cells is a reported loss for now

**A chart that a file cannot hold as a chart of its own format over contiguous cells**, because it is split or its
channels were overridden, **is a reported loss** in xlsx and ods. Pictures of charts are a later decision.

**Notes.** Settled by the owner on 2026-12-03. A text column that automatic channels leave out makes the same case (Q21).
