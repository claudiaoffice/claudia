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

**Notes.** Settled by the owner on 2026-12-03. **Not a loss, 2026-12-04:** a chart whose automatic channels leave out a column
between others. Each of its series names its own cells in xlsx and ods, so that only reading it back into claudia is lost.
Channels chosen by hand that are contiguous cells are a chart in the file; it is the cells that count.
