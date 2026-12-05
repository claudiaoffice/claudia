---
id: D1921
title: "A moved section claims only its drop point: zones inside it go along"
status: current
applies-to: composes
date: 2026-12-05
round: "E9.12 Outline view (branch claude/e9-12-composes-build-12a9ac)"
supersedes: []
superseded-by: []
---

# D1921 · A moved section claims only its drop point: zones inside it go along

**A move changes no character, so a colleague's zone (D11) inside the moved section does not refuse it: the zone, the caret and what the colleague types next travel with the paragraph. Only the drop point is claimed: the first character of the heading the section lands before, or the last character of the text when it goes to the end.** Somebody writing exactly there refuses the move with `locked`, and the panel says that person is writing right there.

**Notes.** The owner, 2026-12-05 (Q6). The same rule holds for the AI (D47), which is not given `move_section` in this round.
