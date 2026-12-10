# Moving and removing a slide (E10.1)

Branch `claude/e10-1-slide-move-remove-cc6fd6`, from `main` at `79d674b9`. Story in Taiga: user story 9743107 (#2),
tasks #611 (moving a slide) and #612 (remove slide). Decisions D2221 and D2222; spec `specs/creates/slide-order.feature`,
its steps in `tests/e2e/specs/test_slide_order.py`.

## Removing a slide

Already built by E10.5 (D1536): `remove_slide` on the server takes the slide with everything on it, its notes and its
planned time in one step (`layout_plans.remove_slide_command`); Edit ▸ Delete Slide and Delete on a slide tab call it;
the last slide stays. This branch adds only its scenarios to the spec.

## Moving a slide

| Layer | What |
|---|---|
| kernel of creates | `SlideModel.move_slide(slide, at)`, `MoveSlide(id, at)` with its inverse; `shifted_by` refuses the undo once a colleague moved or removed the same slide (D2221) |
| server | `move_slide` (`slide`, `at`), classified as reading `content` (`tests/method_reads.json`) |
| menus | Edit ▸ Move Slide Left / Right / to Start / to End on Ctrl+Alt+Shift+Left / Right / Home / End (D2222), in the manifest and the owner's workbook (`notes/claudia-menus.xlsx`, rows 25 to 28, numbered 120 to 123) |
| web | `SlideSession.moveSlide(slide, to)`; the conditions "the slide you are on is not the first / last" (`fits/conditions.ts`, the fact `slideHere`); dragging a tab with a mark at the gap it goes to (`lib/slide-order.ts`) |

The workbook rows were inserted after Delete slide rather than appended, so that the entries follow it in the menu;
the "Key clash" formulas of every row were rewritten for the new row numbers and the longer range.

## Assumptions

- A move to the place a slide already has is refused, not recorded as a step that changes nothing.
- The slide moved stays the one shown, whichever way it was moved.
- Dragging is for the mouse; the keys are the keyboard's way (BITV: everything operable by keyboard holds through them).

## What could not be run

- The scenario on numbered titles and an agenda is checked on the server, not in a browser
  (`test_numbered_titles_and_an_agenda_follow_a_moved_slide`): what follows a move is the server's numbering.
- The Linux and the macOS/Windows clients build their menus from the manifest; their own tests were not run here.
- No "use it before delivery" run in a browser on this branch yet.
