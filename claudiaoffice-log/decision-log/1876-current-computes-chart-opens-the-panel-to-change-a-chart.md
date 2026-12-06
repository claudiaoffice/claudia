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

**Notes.** Settled by the owner on 2026-12-03; the rest accepted 2026-12-04. The server refuses an update of a definition that is
no longer the one the panel knows; before, the later of two updates won. The panel is called "Change chart" and has the name
too, in the same step; Update is greyed while nothing differs. A change while I changed nothing is taken over without asking;
my own undo and the ai count as changes. Inserted and deleted rows and columns do not: the draft and what it is compared with
follow. "Keep mine" keeps the whole definition. There is one panel: with a change in it, it stays and says so. After "Keep
mine" undo brings back theirs. A deleted chart that comes back can be updated again. "Chart…" has no key yet, as "Move to
Slide".
