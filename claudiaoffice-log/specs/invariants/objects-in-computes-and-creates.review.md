# Questions on the computes and creates invariants (drafts, bug eater batch 4)

`objects-in-computes.feature` and `objects-in-creates.feature` are drafts (`@draft`): nothing runs them until the
owner approves them. They follow `objects-in-composes.feature` scenario by scenario, with what differs in each app.
Each question has a proposed default; cross it out or change it.

1. **Which kinds in the pilot?** Shapes, Textbox, Image and Containers across all three apps. 

2. **Where an object is, in computes.** The draft says "at B5" (its top left cell). To have a test for whether an object keeps its pixels when rows change size (UX-53, open),  insert rows above it.

3. **Typing around it.** Composes types before and after the object; computes types into the cells next to it; creates goes to another slide and back and inserts a textbox above the object and types into the textbox

4. **The kept-file scenario** (computes only, "added to an opened file is in that file when saved again") checks CODE-66
   and CODE-70 from the person's side. Creates has no such case yet: a creates patch refuses an added object
   (`UnsupportedEdit`) and writes the file anew. 
   
   Owner: Since this is a usability bug, the scenario should check for kept-file in all three apps. The goal is to save an imported file from another office format in every claudia file type and to use that kept file on export again to have fewer losses.
 
4. **Names in files.** Both drafts check that an object's name comes back from a file (D550; for creates CODE-25,
   batch 4). Whether a chart's name comes back from xlsx and ods has not been checked yet: the scenario will say so
   when it is bound. *Default:* as drafted.
   
5. **Browsers.** The same scenarios as composes get `@firefox`. *Default:* as drafted.

---

## Proposal: what the answers above mean for the three files (Dec 4 2026, `main` at `0144fed`)

The owner's answers to 1 to 4 are kept above as written; the owner's answers to this proposal are marked **Owner**.
Nothing is changed in the feature files until this is agreed; they stay `@draft` until the owner approves them. Work
goes on branch `invariants-test-lib`; it is test work, so no story in Taiga, and bugs it finds are logged as bugs.

### A. The kinds, per app (answer 1)

| Kind | composes | computes | creates |
|---|---|---|---|
| table | already bound (pilot) | — a sheet is the table | — a slide has no tables |
| text box | new | new, on a slide tab | in the draft |
| shape | new (a rectangle) | new, on a slide tab | in the draft |
| picture | new | in the draft, on a sheet | in the draft |
| container | new (LaTeX) | new, on a sheet | new |
| chart | — | **out** (Owner: tested separately) | — |

- **A1. Text boxes and shapes in computes.** A sheet has no text box and no shape; a slide tab in a workbook has
  both (its Text and Rectangle tools, E6.31). A slide tab is drawn by the same component as a creates slide
  (`SlideCanvas.vue`), so what these rows add over creates is the workbook around it: the computes server, the tab
  strip, reload of a workbook, and export to Excel and OpenDocument spreadsheets. **Owner:** include them, inserted on a
  slide tab. The scenarios that only make sense on a sheet (B, and typing in the cells around it) leave them out;
  for those they take the creates version (C2).
- **A2. The chart.** **Owner:** stays out; a chart is tested separately. The chart rows come out of the computes
  draft.
- **A3. One word for a shape.** *Default:* "shape" in the three invariants files, inserted as a rectangle; the
  Ctrl+End rows of composes keep "rectangle", since they test that rectangle.
- **A4. What "work in it" is for a picture.** *Default:* moving it and making it larger, with the mouse and with the
  keyboard alone; for a shape and a text box, typing text into it; for a container, changing its source.

### B. Rows above an object in computes (answer 2): agreed

**Owner:** UX-53 ok. A new scenario for picture and container on a sheet, tagged `@pending:UX-53`:

```gherkin
Scenario Outline: Inserting rows above a <kind> keeps it over the same cells
  Given I have inserted a <kind> at B5, covering B5 to D10
  When I insert two rows above row 5
  Then the <kind> covers B7 to D12
  And it is shown once
```

with two more examples: two columns left of B (it covers D5 to F10), and row 5 made twice as high (it still covers B5
to D10).

### C. Typing around it (answer 3)

- Composes and computes (sheet): as drafted.
- Creates: the scenario becomes "Going to another slide and back, and writing in a new text box above it, does not
  move or copy a <kind>".
- **C1. "Above."** **Owner:** on top of it, overlapping it: typing into a text box that covers the object leaves the
  object below as it was, shown once.
- **C2. Text boxes and shapes on a computes slide tab:** *Default:* the creates version (another tab and back, a text
  box above).

### D. Kept files in all three apps (answer 4)

| App | Formats | Today |
|---|---|---|
| computes | Excel, OpenDocument | CODE-66 and CODE-70 fixed: should pass |
| composes | Word, OpenDocument | not known: the step will tell when it is bound |
| creates | OpenDocument | the odp patch adds objects: should pass |
| creates | PowerPoint | fails: **CODE-161**, the rows get `@pending:CODE-161` |

- **CODE-161** is logged (P2, size 2). It was known, but only as a limit written into D460 ("A picture added or removed
  in a kept pptx still makes the server write a new file") and into the code; it was never in the tracker. It is
  pptx only: the odp patch adds and removes objects.
- **D2. What "in that file" means.** **Owner:** as proposed: the saved file is the kept file with the object added: what the file
  had beyond claudia's model (a custom XML part, the layouts and masters) is still there, and the new object is there
  once.
- Glossary: **Owner:** no new entry for "kept file" for now.

### E. Names in files and browsers (questions 4 and 5)

- The chart is out (A2), so the open check of a chart's name from xlsx and ods goes with the chart's own tests.
- **E2. Firefox.** *Default:* `@firefox` like composes. These runs are checked by CI's Firefox job, not in the cloud
  workspace.

### F. Copy and paste

Re-checked (`main` at `0144fed`): Cut and Copy are not hidden or greyed by the dynamic menus for lack of context.
Every object's menu lists them (the menu workbook, D1225), and in composes and computes the entry is greyed for
anything but a picture with the reason "Only a picture can be cut or copied." (`pictureOnly` in `TextObjectMenu.vue`
and `SheetGrid.vue`). That is the dynamic-menu mechanism showing a limit of the object clipboard: D1229 made one
clipboard for pictures only, and **UX-48** (P3, open) already tracks it ("no box or shape"). In creates, Cut and Copy
work on any selected objects (D1751).

- **F1.** **Owner:** as proposed: a new invariant in the three files, "Copy and paste gives a second <kind>, shown once, with a
  name of its own", a row for each pilot kind. The picture rows, and every creates row, run now; the composes and
  computes rows of the other kinds get `@pending:UX-48`. No new bug.
- **F2. Style…, Snap to grid and Wrap text** differ per app, so they are not invariants; each is tested in its own
  feature file.

### G. How it is built, once agreed

- The composes step code has one class per kind (`Table`). Before adding kinds, the kind interface moves to a module
  shared by the three step files (`tests/e2e/specs/objects_shared.py`), so composes, computes and creates use the
  same steps and only the kind classes and the "where is it" steps differ. This is the "test lib" of the branch name.
- `test_objects_in_computes.py` and `test_objects_in_creates.py` are new; the two drafts lose `@draft` in the same
  patch, and `test_specs_are_bound.py` then counts them as bound.
- Every new failing row is a bug with an ID (size and fix-or-log asked first), never a skip.
- Runs, counted from the examples above (each kind about 16: the scenarios, two export formats, two kept-file
  formats, copy and paste): composes about 80 (13 today), computes about 70 with the rows of B (30 in the draft,
  with the chart), creates about 65 (39 in the draft).

---

## The Gherkin (Dec 4 2026, step 5): what changed in the three files

The three files now follow A to G and the test-library architecture (`notes/invariants-test-lib-architecture.md`, L1 to
L4 agreed). Computes and creates stay `@draft` until the owner approves them. Composes is a running file, so it has no
`@draft`: its new rows and scenarios skip with "not automated yet" until their step code is written, as every step
without code does; its 13 table runs are unchanged.

- **Kinds.** composes: table, text box, shape, picture, container. computes: picture and container on a sheet, text
  box and shape on a slide tab. creates: text box, shape, picture, container. The chart is gone from computes (A2).
- **New in all three:** the kept-file scenario (D) and copy and paste (F1). pptx rows `@pending:CODE-161`; the
  copy-and-paste rows of composes and computes other than the picture `@pending:UX-48`.
- **computes:** rows and columns before an object (B, `@pending:UX-53`, picture and container); typing in the cells
  around it (sheet kinds); another tab and back with a text box laid over it (slide-tab kinds, C2).
- **creates:** another slide and back with a text box laid over it (C, C1).
- Runs, counted from the `Examples`: composes 80 (13 run today), computes 66, creates 64.

**Owner (2026-12-04):** approved, H1 to H5 as proposed. The two drafts keep `@draft` until the commit that binds
them to step code takes it off (`specs/README.md`).

Proposed defaults (cross out or change):

- **H1. One set of words for working in an object.** The drafts' "select, move, resize and turn … with the mouse",
  "reach it, move it and leave it with the keyboard alone", "I can still select and move" and "Cleo cannot move, resize,
  turn or remove" become the composes words ("I can work in the <kind> with the mouse", "… with the keyboard alone, and
  leave it again …", "I can still work in", "Cleo cannot change anything in"), so the three files share one step each.
  What "work in" is per kind is A4; moving, resizing and turning every kind in every app is checked by
  `web/e2e/objects.cjs`. Likewise "moved it" / "where I left it" become "worked in it" / "as I left it".
- **H2. One computes Background, `<where>` as a column.** The workbook has "Sheet1" with numbers and a slide tab
  "Board"; each row says where its kind goes (`at B5 on "Sheet1"` or `on "Board"`), so a scenario is written once for
  both places. The scenarios that belong to one place have only that place's rows.
- **H3. "download" in all three files.** The drafts said "export"; composes, already bound, says "download the document
  as …". The drafts now say "download the workbook / presentation as …", one step.
- **H4. Kept file in computes: sheet kinds only.** Whether a slide tab added to a kept xlsx or ods can be in that file
  at all is not known; the text box and shape rows are left out until that is checked. *Default:* as written.
- **H5. Copy and paste on a computes slide tab** is tagged `@pending:UX-48` with the other computes rows (F1). The slide
  tab is drawn by the creates component, which copies any object (D1751); if it copies there, the strict tag fails the
  run and comes off, and nothing else changes.
- **H6. "Between" for an object that floats, in composes** (asked while binding, 2026-12-04). **Owner:** a text box,
  shape, picture or container is "shown once, between "Before" and "After"" when it hangs from "Before" (as its anchor
  mark shows when it is selected), it is drawn exactly once, its top is not above the top of "Before", and the
  paragraphs still read "Before", "After".
