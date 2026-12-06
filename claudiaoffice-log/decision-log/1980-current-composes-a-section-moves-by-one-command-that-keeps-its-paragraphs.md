---
id: D1980
title: "A section moves by one command that keeps its paragraphs, shared by the outline and the corkboard"
status: current
applies-to: composes
date: 2026-12-05
round: "E9.12 Outline view (branch claude/e9-12-composes-build-12a9ac)"
supersedes: []
superseded-by: []
---

# D1980 · A section moves by one command that keeps its paragraphs, shared by the outline and the corkboard

**Moving a section is one command, `composes.MoveParagraphs(first, last, before)`: the paragraphs from `first` to `last` go right before `before`, or to the end of the text without one. Its inverse is a move back; it is one step and one undo.** The paragraphs keep their ids, so their names, the objects hanging from them, proposals, references and colleagues' zones go along without being followed. It is D1105's `move_section`: the outline panel (E9.12) and the corkboard (E16.4) move sections with it, and the server's `move_section` finds the section of a heading (`TextStructure.sections()`) and makes the command. A **section** is a heading with everything after it up to the next heading of the same or a higher level (glossary); the title starts none.

**Notes.** The owner, 2026-12-05, in the design talk for E9.12 (Q7). Rejected: a delete and an insert in one step, which gives the paragraphs new ids and so breaks references, names, the history of each paragraph and the corkboard's cards. An undo after a colleague split the section's last paragraph takes the split-off part along; after the section's first paragraph or its drop point was joined into another paragraph it is refused. Added on 2026-12-06 after the code review of E9.12: an undo is refused, too, when a colleague moved a section in among the paragraphs it puts back or some of them elsewhere, since it would carry their section along or leave a part behind.
