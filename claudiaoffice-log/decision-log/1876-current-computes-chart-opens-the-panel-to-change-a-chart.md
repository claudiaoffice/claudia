---
id: D1876
title: "Chart… in a chart's context menu opens the panel to change it; Update is one undo step"
status: current
applies-to: computes
date: 2026-12-03
round: "Charts: editing and channels (E6.33, task #606 slice A, branch e6-33-channels)"
supersedes: []
superseded-by: []
---

# D1876 · Chart… in a chart's context menu opens the panel to change it; Update is one undo step

**"Chart…" opens the panel of D1865, filled in**, with Update in the place of Insert and without "Show as". Nothing in the
document changes until Update, which is one undo step.

**Nobody's change is overwritten unasked.** When someone else changed the chart meanwhile, the panel says so and offers
"Load theirs" or "Keep mine". When it was deleted meanwhile, Update is disabled.

**Notes.** Settled by the owner on 2026-12-03. It follows that the server has to refuse an update of a definition that is no longer the one the panel
knows: today the later of two updates wins.
