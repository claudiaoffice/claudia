# E9.12 Outline view, slice S1: sections and moving them

Branch `claude/e9-12-composes-build-12a9ac`, decisions D1920–D1923 (block D1920–D1939). Taiga: story #161, task #769.
Design talk with the owner on 2026-12-05; mock-up `notes/mockups/composes-outline-panel.svg`; spec draft
`specs/composes/outline.feature` with its questions in `outline.review.md` (waiting for the owner's review, so no
browser step code yet). The side-by-side versions of a paragraph were split off into story #768.

## What changed

- `claudia_core.structure`: `Section(heading, level, last, paragraphs)` and `TextStructure.sections()`, one pass over
  the main text with a stack of the open sections; `outline()` and `sections()` share `_heading_level`. The title
  (level 0) ends every open section and starts none.
- `claudia_composes`: `TextModel.move(first, last, before)` (returns the paragraph that followed, where an undo puts the
  section back), the command `MoveParagraphs` and its event `ParagraphsMoved` (`{"type": "move", first, last,
  before}`). Regions: only the drop point (D1921). `shifted_by`: a split of the section's last paragraph extends it, a
  join of its last paragraph shortens it, a join of its first paragraph or of its drop point refuses the undo.
  `redacted()` is the command itself: it holds ids only.
- `claudia_server.composes_sections`: the wire methods `sections` and `move_section(heading, before?)`; the second
  refuses a place where the section would not keep its level (D1922). Not on the AI's allow-list.
- `web/app/lib/paragraphs.ts`: the `move` event in `applyEvent` (refused when it does not fit, so the session reloads),
  `followSpan` and `eventInUnits` (nothing to follow, nothing to convert).
- Glossary: **Section**; "section" is no longer an avoid-word of **Part**.
- API: claudia-core 0.39.0, claudia-composes 0.20.0, changelogs and `tests/api/` snapshots.

## Tests

- `packages/claudia-composes/tests/test_text_sections.py` (19; red first: `MoveParagraphs` did not exist). The key risk
  of E9.12 is marked `must_not_break("E9.12")`: a move that loses, doubles or splits the paragraphs of a section.
- `packages/claudia-server/tests/test_server_composes_sections.py` (14; red first: no such methods).
- `web/tests/paragraphs.test.ts`: three cases for the `move` event (red first).

## Assumptions

- The text before the first heading stays first, and a section lands only before a heading of its level or higher
  (review questions 1 and 2, taken with their defaults; D1922 says so).
- The AI does not move sections in this round.

## Not done in this slice

The panel (S2), promote and demote (S3), the browser runs of the spec (S4). Import and export are untouched: a move
changes only the order of paragraphs, which every exporter already writes.
