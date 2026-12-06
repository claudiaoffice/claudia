---
id: D1984
title: "Promoting and demoting in the outline change only the heading's own style"
status: current
applies-to: composes
date: 2026-12-05
round: "E9.12 Outline view (branch claude/e9-12-composes-build-12a9ac)"
supersedes: []
superseded-by: []
---

# D1984 · Promoting and demoting in the outline change only the heading's own style

**In the outline panel, Alt+Shift+← promotes the chosen heading one level (Heading 2 becomes Heading 1) and Alt+Shift+→ demotes it one level, by giving it the built-in heading style of the new level; a heading in a person's own style gets that built-in style too. Only the heading changes: its lower headings keep their styles, so after a promotion they may sit inside it. Level 1 cannot be promoted, and a heading cannot be demoted below the deepest built-in heading style (Heading 6 today).** The same entries, Move Section Up and Down, Promote and Demote, are in the Heading menu, in the text and on a row of the Document Outline; they are context-only and so have no key (D1614), and only the panel listens for Alt+Shift+arrows. One step, the same command as choosing the style by hand (`composes.SetStyle`).

**Notes.** Question 3 of the spec review of `specs/composes/outline.feature`, answered with this default by the owner on 2026-12-05 ("Defaults are fine"). Built in task S3 of E9.12. The owner asked for the context menu with S3 (2026-12-05); its four rows are in `notes/claudia-menus.xlsx` (Context menus, #60 to #63).
