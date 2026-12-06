# E9.12 Outline view, slice S1: sections and moving them

Branch `claude/e9-12-composes-build-12a9ac`, decisions D1980–D1983 (block D1980–D1999). Taiga: story #161, task #769.
Design talk with the owner on 2026-12-05; mock-up `notes/mockups/composes-outline-panel.svg`; spec draft
`specs/composes/outline.feature` with its questions in `outline.review.md` (waiting for the owner's review, so no
browser step code yet). The side-by-side versions of a paragraph were split off into story #768.

## What changed

- `claudia_core.structure`: `Section(heading, level, last, paragraphs)` and `TextStructure.sections()`, one pass over
  the main text with a stack of the open sections; `outline()` and `sections()` share `_heading_level`. The title
  (level 0) ends every open section and starts none.
- `claudia_composes`: `TextModel.move(first, last, before)` (returns the paragraph that followed, where an undo puts the
  section back), the command `MoveParagraphs` and its event `ParagraphsMoved` (`{"type": "move", first, last,
  before}`). Regions: only the drop point (D1981). `shifted_by`: a split of the section's last paragraph extends it, a
  join of its last paragraph shortens it, a join of its first paragraph or of its drop point refuses the undo.
  `redacted()` is the command itself: it holds ids only.
- `claudia_server.composes_sections`: the wire methods `sections` and `move_section(heading, before?)`; the second
  refuses a place where the section would not keep its level (D1982). Not on the AI's allow-list.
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
  (review questions 1 and 2, taken with their defaults; D1982 says so).
- The AI does not move sections in this round.

## Not done in this slice

The panel (S2), promote and demote (S3), the browser runs of the spec (S4). Import and export are untouched: a move
changes only the order of paragraphs, which every exporter already writes.

# Slice S2: the outline panel

Taiga task #770. The owner approved `outline.feature` with every default (D1982, D1984); the file is bound by
`tests/e2e/specs/test_outline.py`, whose steps come with S4, so its scenarios are skipped until then.

## What changed

- `web/app/lib/sections.ts`: the sections from the paragraphs the page holds (the same rule as the server's), the
  panel's rows (folding, the filter, how deep a row is, how many headings it holds), where a dragged section may land
  (`dropTargets`, D1982) and where Alt+Shift+↑/↓ moves it (`stepTarget`), and the section a paragraph is in. Plain data,
  no Vue, so the corkboard (E16.4) can use it.
- `TextSession.sections()` and `moveSection(heading, before)`; a move refused at a colleague's place says who
  (`writerAt`, from presence). The session now routes the `move` event to `applyEvent` (S1 had taught `applyEvent` only).
- `OutlinePanel.vue`: floating over the left of the text, moved by its header (`useDraggable`; Alt+arrows only on the
  header, since Alt+Shift+↑/↓ on a row move the section), its place kept per server and document in this browser
  (`claudia.outline.place.<host>.<user>.<doc>` since the code review). Rows are a `tree` of `treeitem`s with a roving tab stop; the section of the
  caret has a bar (not colour alone); colleagues' initials show on the section they write in.
- View ▸ **Document Outline** (Ctrl+Alt+O since 2026-12-06, Ctrl+Shift+Alt+O before) in the menu definition,
  generated into the web menus and the key table.
  Not "Outline": the catalogue has one translation per English text and "Outline" is a shape's (German "Kontur");
  D1983 and the spec say so.
- German for every new string.

## Tried in the browser (built-in pane, local server on 8799, data in the scratchpad)

A text with Introduction, Methods (Sites, Interviews), Results: the panel lists them by level and marks the caret's
section; dragging Methods below Results moves the heading and its four paragraphs (checked in the page's text), and one
undo puts them back; Alt+Shift+↓ on Methods moves it below Results and keeps it chosen; ← folds Methods ("2 inside")
and the text does not fold; the filter "view" leaves Methods ▸ Interviews; the panel moved by its header opens at the
same place after a reload; no errors in the console. Not tried: two people at once, a viewer, dark mode, Firefox.

## Not done in this slice

- (Done in S3.) The panel's context menu (mock-up D): every menu entry comes from the menu definition with a key of its own; the
  drag and the keys do what it would. To be decided with S3, whose promote and demote it would hold.
- While dragging, the drop line shows only at the rows that are shown: a place inside a folded heading is not offered.

# Slice S3: promote, demote and the Heading menu

Taiga task #771; the owner asked for the context menu with it (2026-12-05). Decision D1984.

## What changed

- `sections.ts`: `levelStyle(sections, heading, ±1, styleFor)`: the built-in heading style one level up or down, `null`
  above level 1 or past the deepest built-in style. `TextSession.changeHeadingLevel` and `levelStyleOf` send it as
  `set_style` (one step; the headings under it keep their styles).
- The menu definition: Move Section Up, Move Section Down, Promote, Demote in the Heading context menu (composes),
  without keys (D1614). The window's handlers act on the heading the caret is in (and say "Put the cursor into a
  heading first." elsewhere); a row of the Document Outline opens the same menu for its own heading, by a right press,
  Shift+F10 or the menu key. Alt+Shift+←/→ on a row promote and demote.
- The workbook: four rows in "Context menus" after Reference in chat (#65–#68: the merge with main, which numbered
  its rows anew, moved them from #60–#63), their Decision cell left to the owner; the sheet's conditional format and
  the Decision column's list moved with the rows. View ▸ Document outline is row #110 of "Menus" (#104 before the merge).
- The panel refits into the window when it opens: a place kept in a larger window could leave it half outside.

## Tried in the browser

Right press on Methods in the outline: the Heading menu, Move Section Down off (the last of its level), Promote off
(level 1); Move Section Up moved Methods before Results. Alt+Shift+← on Sites made it Heading 1 (Interviews then inside
it), Alt+Shift+→ put it back, the row stayed chosen. The menu of the heading Methods in the text has the same entries.
A fresh tab has no console errors (the first build logged "no handler for edit.move-section-…": the window's table of
handlers needs every action, now given). Screenshots of the pane were a zoomed crop at a device pixel ratio of 2, so
the clicks were made by element, not by place.

# Slice S4: the spec in the browser

Taiga task #772. `tests/e2e/specs/test_outline.py` has the steps of all 15 scenarios of `outline.feature`.

## How the steps work

- The text is typed into a new document: the title, then each heading and its paragraphs, which carry their heading's
  name ("Sites paragraph 2"), so `_owned` can tell that every heading kept its own paragraphs after a move. Each style
  comes from the style box and is waited for. Ann's caret is then put in the title: left in the last heading, her own
  zone covered it, and Ben's hold there fell back to looking, so the refused drop was never refused (found in the run).
- A paragraph's words leave out what the editor marks `data-skip`: on Ben's page Ann's caret flag says "ann" inside
  the heading.
- Moves are a pointer pressed on a row and dragged in steps; keys and the Heading menu as a person uses them.
  View ▸ Document Outline is a switch (`menuitemcheckbox`), so the step finds it by its words, not by the
  `menu_item` helper's start-of-label match.
- The notice names people as the app does, by their sign-in name ("ben is writing right here…").

## Runs

Chromium: 15 passed, twice in a row (about 70 s each, `CLAUDIA_E2E_BROWSER=chromium uv run pytest
tests/e2e/specs/test_outline.py`). Firefox: the 4 scenarios D2020 runs there (`@core`) passed. The runner
(`./run-e2e.sh extended --feature outline`) was used for the first run, which set up the browsers; it failed all 15 on
the menu step, since fixed.

# Bug found by the owner: a level change did not show in the outline

Reported 2026-12-05 after trying the panel. A heading promoted or demoted where its nesting stayed the same (Interviews,
the only heading inside Sites, from Heading 2 to Heading 3) changed in the text but not in the panel: rows were
indented by how deep they are nested, not by their level. Moving the section then followed the level (D1982) while
the panel showed the nesting. Size 2.

Why it escaped: test passed but wrong. `sections.test.ts` asserted the nesting indent on purpose ("a lower level
directly under a higher one is indented by one step"). The rows now carry `indent` (the heading level − 1) and the
panel indents by it; the tree's `aria-level` stays the nesting, and a row's label says its level ("Interviews, level
3"). Red first: the test now asserts that a level change moves the row even where the nesting stays. Checked in the
browser (36 px at level 3, 20 px at level 2); the 15 scenarios still pass in Chromium; the fast gate is clean.

# Bug found by the owner: Alt+Shift+arrows did nothing after a click on a row

Reported 2026-12-05. A click on a row went to the heading (D1983 as first written), which put the keyboard into the
text, where nobody listens for Alt+Shift+arrows; after a drag or with the keyboard they worked. Size 2. Why it escaped:
spec gap — no scenario changed a level after choosing a row with the pointer.

The owner chose: a click shows the heading (caret at its start, scrolled into view) and the row keeps the keyboard;
Enter or a double click goes into the text (D1983 updated). `TextEditor.showAt` does the first half of `goTo`. The
scenario "Choosing a heading in the outline shows it in the text and keeps the outline at hand" was changed first and
failed; it then still failed because `placeSelection` put the page's caret into the words while the row had the
keyboard, and Chromium hands the keyboard to the words with the selection. `placeSelection` now leaves the page's
caret alone while a control outside the words has the keyboard; `focus` places it when the words get it back.

# The code review after the merge

Branch `e9-12-review-fixes`. The review had two halves, one against the coding standards and one against the story,
`outline.feature` and D1980–D1984. Fixed here:

- **An undo could carry a colleague's section along.** Ann moved Introduction after Methods, and Ben then dropped
  Results between Introduction and its paragraph. Ann's undo moved Results back with Introduction: the inverse named
  only its first and last paragraph, and another person's move between them was not followed. The undo now carries
  the paragraphs it puts back (`MoveParagraphs.paragraphs`) and follows splits and joins of them. When the paragraphs
  from first to last are not those, the undo is refused. The same holds when a colleague took part of the section
  away. Red first: two tests in `test_text_sections.py`, one of them marked `must_not_break("E9.12")`. D1980 says so.
  Why it escaped: spec gap, since no case had two people moving sections.
- **Initials showed a resting caret.** The panel showed an initial for any colleague with a caret in a section, but
  D1983 says writing. `TextSession.sectionWriters()` now counts held zones only, as `writerAt` does, and both read
  them from one place. Red first in `text-session-sections.test.ts`. Why it escaped: test gap, since the panel's
  initials had no test.
- **The panel's place was kept per browser.** It is now kept per person too (the key holds the user). It stays in
  this browser, as every view setting is; D1983 says so.
- **A misleading reason for a disabled Move Up or Down.** A disabled Move Section Up or Down said "No section of its
  level comes before/after it". The real reason is that the section is as far up or down as it can go.
- **Smaller fixes:**
  - the unused `filterField` is gone;
  - the four section actions are named once (`SECTION_ACTIONS`);
  - the D1611 comment is back above View ▸ Page;
  - the spec lost a dated history comment, which is in Taiga #771.

Not changed:
- The mock-up's "Levels 1–3" control is not built: the owner dropped it (2026-12-06), and it is gone from the mock-up.
- The copied test helpers (`_quoted`, `_equal`, the text of the tests) were left, because merging them touches the
  other specs.
- `Section.paragraphs` keeps its name, as a public name.
- `by: 1 | -1` stays as it is.
- The click fix's commit message is pushed and stays as it is; its escape reason is in this note.
