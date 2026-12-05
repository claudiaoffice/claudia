---
id: D1922
title: "A section lands only where it keeps its level; dragging never promotes or demotes"
status: current
applies-to: composes
date: 2026-12-05
round: "E9.12 Outline view (branch claude/e9-12-composes-build-12a9ac)"
supersedes: []
superseded-by: []
---

# D1922 · A section lands only where it keeps its level; dragging never promotes or demotes

**A drag moves a section and keeps every heading's level. It may land only right before a heading of the same or a higher level, or at the end of the text, so it never ends up inside a section of a lower level and never takes in headings that belong to another. The text before the first heading stays first.** Promoting and demoting a heading are separate actions (Alt+Shift+← and → in the outline panel, E9.12 task S3). The server's `move_section` refuses any other place, so the corkboard follows the same rule. Numbers of headings (E9.22) follow from the new order.

**Notes.** The owner, 2026-12-05 (Q8): the level is kept. Where a section may land and the text before the first heading are questions 1 and 2 of `specs/composes/outline.review.md`, taken here with their defaults; the owner's review of the spec may still change them.
