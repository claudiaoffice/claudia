---
id: D46
title: "Undo is per author and never overwrites a colleague"
status: current
applies-to: all
date: 2026-11-02
round: "Kernel and server (sixth round)"
supersedes: []
superseded-by: []
---

# D46 · Undo is per author and never overwrites a colleague

**Undo is per author and never overwrites a colleague.** If a colleague wrote the same region after my step, my undo is refused (`UndoConflict`) and nothing is consumed.

**Notes.** The stored inverse is moved through everything that ran since (`Command.through`); whether a colleague's step was changed by the undo is decided by footprints (D2261). Until D2261 each command's `shifted_by` listed the kinds that could disturb it.
