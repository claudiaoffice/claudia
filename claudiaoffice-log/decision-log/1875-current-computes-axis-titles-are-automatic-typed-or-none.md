---
id: D1875
title: "An axis title is automatic, typed, or none (chart format 3)"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: editing and channels (E6.33, task #606 slice A, branch e6-33-channels)"
supersedes: []
superseded-by: []
---

# D1875 · An axis title is automatic, typed, or none (chart format 3)

**An automatic axis title is the header, always the current one**, shown in the panel as a grey placeholder. A typed one
stays as typed; clearing it returns to automatic. The third state is none (UX-118).

**This is chart format 3, replacing 2.** It also holds the channels (D1873).

**Supersedes D1861 in part:** the format number, the channels that are always empty, and axis titles that are only words.
That a chart is a title, a legend and a list of subplots stands.

**Notes.** Settled by the owner on 2026-12-03. Documents of format 2 are not upgraded (pre-release). Accepted 2026-12-04: a tick
before each axis title says whether there is one; several value columns have no automatic title, the legend names them. In a
file an automatic title is its words, and that is a reported loss. A redacted chart has no axis titles: an automatic one
would bring the headers back.
