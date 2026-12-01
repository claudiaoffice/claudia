# Writing on after whatever ends a composes text (UX-104, D1780–D1785, branch `ux-104-end-of-text`)

The owner met it on 2026-12-01: a container at the very end of a composes text left no way to put the caret after it.
D1331 had settled that for tables only. Specs: the two Rules marked UX-104 in
`specs/invariants/objects-in-composes.feature` (every kind a person can insert in composes) and the Rule D1785 in
`specs/composes/tables.feature`. The architecture is in `notes/ux-104-architecture.md`. Escaped because of a **spec
gap**: the invariants had the table only.

## What was wrong (measured in Chromium before the fix)

- **A new object from a menu had no keyboard.** After Insert ▸ Text Box, Shape or Container, `document.activeElement`
  was `<body>`: Esc, Ctrl+End and the arrows reached nothing, so the caret seemed impossible to move.
- **An empty last paragraph with an object.** The paragraph's line, a `<br>` 0 px wide, fitted beside the float as wide
  as the paragraph (D1068) and the caret was put before the float: drawn at the object's top-left corner, under it.
- **Nothing to click below.** The floats hang out of the text, so the text ended above the object's bottom; the strip
  to click in existed only after a table (D1331).
- **A table of contents at the end.** Ctrl+End and the arrows stopped in its title; nothing was ever made after it.
- **A table in an empty last paragraph** hung from it, so the empty paragraph stayed after the table (D1785).

## What changed

**Web.**
- `lib/text-path.ts` (was `table-path.ts`): a table of contents is `contents` on the path; `endOfText` (replaces
  `endsWithTable`), `pastContents` (the down and right arrows before a table of
  contents that ends the text, when no table hangs from that paragraph) and `backPastContents` (Backspace after one
  joins nothing). Unit-tested in `web/tests/text-path.test.ts`.
- `TextEditor.vue`: `leadsPastObjects` (was `leadsThroughTable`) sends Ctrl+End to `endOfText` for every text a person
  may write in, at once (no waiting for the server), so that the next key is typed at the end; `land` puts the page's
  caret there before any redraw, which would otherwise take it back to where the page had it (seen after Insert ▸
  Table of Contents, which leaves the caret in the table of contents). `landingFor` holds the arrow and Backspace
  rules. The strip below the text
  (`data-testid=after-end`, was `after-tables`) is there for every text a person may write in, and `measureEnd`
  pushes it below the lowest object of the layer. An empty paragraph with a float gets a 1 px `line-holder`, and
  `domPoint` puts its caret before its `<br>`, after the floats (D1783).
- `TextObjectLayer.vue`: an object the session selected by itself (one just inserted) takes the keyboard from the words
  or from nobody; a dialog, the chat or a field keeps it. `focusObject` is the one place that gives an object the
  keyboard.
- `TextSession.newline()`: Enter at the end of a paragraph where something floats and no table hangs sends
  `add_paragraph_after` (D1331's split with `keep`), so the object stays where it is (D1781). `addParagraphAfter` now
  runs as a job like every change, and `paragraphAfter` is the same inside a running job.

**Server.** `add_table_methods` takes `make_room`: steps that go before a new table in its one history entry, and the
anchor it then takes. Composes' `_table_takes_empty_paragraph` joins an empty paragraph into the one before (not the
first paragraph, not after a table of contents, not one something hangs from) and hangs the table from that one's end
(D1785). `JoinParagraphs` already undoes to a split that keeps, so undo gives the empty paragraph back. A paragraph
after a table of contents needed no change (`add_paragraph_after` already makes an ordinary one; tested).

**Not changed.** Import and export, the menus (no new entry, so no new words to translate), the Linux, Windows and
macOS clients (thin shells around the same web app, D1042).

## Tests

- E2E: the UX-104 scenarios of `test_objects_in_composes.py` (the kinds in `END_KINDS`, inserted with the helpers of
  `things.py`) and the D1785 Rule of `test_tables.py`; the steps for an empty last paragraph are shared, in
  `conftest.py`. The two container rows of the office-file round trip are `@pending:UX-107`. Run against `main`'s code
  before the fix (2026-12-01): 31 failed, 22 passed; those that passed are the table rows D1331 already did, the
  picture (inserted through a dialog, so the words keep the keyboard), the round trips and the reader: they stay as
  guards.
- Server: `test_server_tables.py` (D1785: takes the place, one step and undo, the first paragraph stays),
  `test_server_structure_methods.py` (a paragraph after a table of contents).
- Unit: `web/tests/text-path.test.ts`, with the "must not break" test of UX-104.

## Assumptions

- An object "floats" when it is not a table: Enter keeps every kind but a table at the end of its paragraph, whatever
  its wrap.
- A reader's Ctrl+End and arrows stay the browser's (nothing is made for her, D1780).
- A click below the end of a text that ends with words puts the caret at the end of the last paragraph (D1782).
- A reader has no caret in the words (the text does not take her keyboard), so her Ctrl+End is the browser's.

## What could not be run

- Firefox: not installed in this workspace; the new scenarios are tagged `@firefox`, so CI's Firefox job runs them
  (UX-91 is a known Firefox difference of the caret's place at the end of a line).
- The Linux (GTK), Windows and macOS clients were not started; their unit tests and generated menus pass, and they
  load the same web app (D1042).
- No LaTeX drawing was needed: the scenarios use an empty container.
