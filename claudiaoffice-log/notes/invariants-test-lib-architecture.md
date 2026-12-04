# The object invariants' test library: architecture proposal (draft of 2026-12-04)

Branch `invariants-test-lib`, process step 4 of `invariants-test-lib-handoff.md`. Decisions behind it:
`specs/invariants/objects-in-computes-and-creates.review.md` (A to G). Nothing here is built; the owner agrees before
any code is written (step 6, with `/tdd`).

## What there is today

- `tests/e2e/specs/test_objects_in_composes.py` (1206 lines) binds `objects-in-composes.feature`. Its first 700 lines
  are the invariants: one class per kind (`Table`, in `KINDS`), a `Scene`, and steps that call the kind. The rest are
  the UX-104 rows (the end of the text), which have kinds of their own (`EndKind`) and stay where they are.
- Most of what those steps read is not composes-only: the history panel (`SidePanel.vue`), the `#` list of the chat
  (`DocumentFrame.vue`), Name & Describe…, the print preview (`PrintPreview.vue`), the Export dialog
  (`ExportFormatDialog.vue`), opening a file as a new document, sharing, the pulled `Cable`. All three apps draw them
  with the same components.
- `things.py` already inserts a text box, a shape, a picture and a container in any app, and `OBJECTS[app]` finds the
  objects on the page of each (the object layer, the sheet's viewport, the slide). `web/e2e/objects.cjs` runs the
  interaction battery on every kind in every app, so the floating kinds behave alike.
- Precedent for steps shared by several test files: `fonts_get_steps.py`, imported with `from … import *` (pytest-bdd
  finds steps as fixtures of the test module).

## The proposal

Three ideas, each a seam the three test files share:

1. **`Kind`**: what is particular to a kind of object: how it is inserted, worked in, removed, named, how the history,
   the `#` list and the printed page speak of it. `Table` is one already; the four pilot kinds are four more. A
   floating kind is the same in every app (the same object layer); it finds itself with `OBJECTS[person.app]`.
2. **`Place`**: where the object is in the document, and what is around it that must stay as it was: between two
   paragraphs (composes), at a cell (a computes sheet), on a slide (creates, and a computes slide tab). The steps that
   say *where* ("between "Before" and "After"", "on "Sheet1", at B5", "on "Opening"") are the app's own words, but each
   only calls its `Place`.
3. **Common steps written once**: every step whose words are the same in the three feature files, with the one word that
   differs (`document | workbook | presentation`) as a group, as `test_the_same_in_all_three_apps.py` does.

```mermaid
classDiagram
  direction TB

  class Kind {
    <<Protocol · objects_shared.py>>
    +ADDED: str  «what the history calls adding one»
    +KIND: str  «what the # list calls it»
    +CHANGES: dict  «menu bar entries that change it, by menu»
    +count(person) int
    +insert(person)
    +contents(person) list  «what it shows: words, or size and place»
    +work_in(person) list  «A4; returns what it shows then»
    +work_with_mouse(person) tuple
    +enter_with_keyboard(person)
    +work_with_keyboard(person) tuple
    +leave_with_keyboard(person)
    +inside(person) bool  «new: was person.focused_box() in the step»
    +select(person)
    +remove(person)
    +try_to_change(person)
    +change_target(person) Locator  «new: where Cleo looks for entries; was box(2, 1) in the step»
    +accessible(person) Locator  «new: what a screen reader reads; was get_by_role of table in the step»
    +copy_and_paste(person)  «new: F1»
    +times_on_paper(drawn) int
  }

  class Table {
    <<composes only · stays in test_objects_in_composes.py>>
    as today, plus the four «new» one-liners
  }
  class Floating {
    <<objects_shared.py · any app, OBJECTS[person.app]>>
    +count, select, remove, try_to_change
    +work_with_mouse: move and make larger
    +enter/work/leave_with_keyboard: Tab to it, nudge, Esc
    +copy_and_paste: Edit ▸ Copy, Edit ▸ Paste
  }
  class TextBox {
    insert: things.insert_text_box
    work_in: type words
  }
  class Shape {
    insert: things.insert_shape
    work_in: type words
  }
  class Picture {
    insert: things.insert_picture
    work_in: move and make larger
  }
  class Container {
    insert: things.insert_container
    work_in: change its source
  }

  Kind <|.. Table
  Kind <|.. Floating
  Floating <|-- TextBox
  Floating <|-- Shape
  Floating <|-- Picture
  Floating <|-- Container

  class Place {
    <<Protocol · objects_shared.py>>
    +prepare(world)  «the Background past the new document»
    +shown_once(person, kind)  «once, here, and still once when the page is settled»
    +around_is_as_it_was(person)
    +type_around(person)  «C: typing around it»
    +once_on_paper(printed, kind)
    +reload_name: str
  }
  class BetweenParagraphs {
    <<composes>>
    Before, the object, After
  }
  class AtCell {
    <<computes sheet>>
    covers B5 to D10
    A1 to A3 as they were
    rows above, B and UX-53
  }
  class OnSlide {
    <<creates>>
    on the slide Opening, and its thumbnail
    another slide and back, a text box on top, C1
  }
  class OnSlideTab {
    <<computes slide tab>>
    the tab strip
    another tab and back, C2
  }
  Place <|.. BetweenParagraphs
  Place <|.. AtCell
  Place <|.. OnSlide
  OnSlide <|-- OnSlideTab

  class App {
    <<dataclass · objects_shared.py>>
    +name: composes, computes or creates
    +word: document, workbook or presentation
    +formats: dict  «export round trip»
    +kept_formats: dict  «D, kept file»
    +place_of(kind) Place  «computes: picture, container → AtCell; text box, shape → OnSlideTab»
  }

  class Scene {
    <<dataclass · objects_shared.py>>
    kind, place, left, worked, name, description, copy, printed, cable
  }
  class ComposesScene {
    <<test_objects_in_composes.py>>
    end, where, entries, made  «UX-104»
  }
  Scene <|-- ComposesScene

  class Readers {
    <<objects_shared.py · lifted unchanged from the composes file>>
    history() · hash_list() · name_in_dialog() · Printed, print_preview() · share_and_open() · Cable · wait_for_entries()
    export_and_open(format)  «was the composes step; the file name per App»
  }
  class KeptFile {
    <<kept_files.py · new>>
    +make(format) bytes  «a file with something claudia's model lacks: a custom XML part, its own layouts»
    +check(bytes, kind)  «the object once, the extra still there (D2)»
  }

  class CommonSteps {
    <<objects_shared.py · pytest-bdd steps>>
    insert · undo/redo · one history entry · remove · reload · connection lost
    Ben / Cleo · has a name · description · screen reader · # list once · copy and paste
  }
  CommonSteps ..> Kind
  CommonSteps ..> Place
  CommonSteps ..> Readers
  CommonSteps ..> Scene

  class test_objects_in_composes {
    KINDS, app, the views, UX-104 rows
  }
  class test_objects_in_computes {
    <<new>>
    KINDS, app, AtCell steps, rows above UX-53
  }
  class test_objects_in_creates {
    <<new>>
    KINDS, app, the show, thumbnails
  }
  test_objects_in_composes ..> CommonSteps : imports all
  test_objects_in_computes ..> CommonSteps : imports all
  test_objects_in_creates ..> CommonSteps : imports all
  test_objects_in_composes ..> Table
  App ..> Place
  CommonSteps ..> KeptFile
```

### How a step finds its kind, place and app

Each test file defines two module-level names the common steps read through fixtures:

- `KINDS: dict[str, Kind]`: the rows of its `Examples`. composes `{table, text box, shape, picture, container}`,
  computes `{text box, shape, picture, container}`, creates the same four.
- an `app` fixture returning its `App`; the step `I insert a <kind>` stores `scene.kind = KINDS[kind]` and
  `scene.place = app.place_of(kind)`, and every later step uses `scene.place`. That is how computes puts a picture on a
  sheet and a text box on a slide tab with the same step.

The step regexes are built from `KINDS` at import (today's `KIND` group). Since the common steps live in the shared
module, the group there matches any pilot kind (`table|text box|shape|picture|container`), and a kind a file does not
have is a `KeyError` at the first step, not a silent skip. A missing kind in one app is a missing `Examples` row, as
today.

### What moves, what stays

| From `test_objects_in_composes.py` | Goes to | Changed? |
|---|---|---|
| `_equal`, `disabled`, `assert_visible`, `history`, `hash_list`, `name_in_dialog`, `Printed`, `print_preview`, `close_print_preview`, `share_and_open`, `Cable`, `wait_for_entries`, `WORDS` | `objects_shared.py` | no |
| `Scene` | `objects_shared.py`, UX-104 fields into `ComposesScene` | split |
| the steps of undo, redo, remove, reload, connection, Ben, Cleo, names, description, `#` list | `objects_shared.py` | `kind_of(kind)` → `scene.kind`; "document" → `(document\|workbook\|presentation)` |
| the steps that say where (`between "…" and "…"`), the views, the paragraphs, the UX-104 rows | stay | call `scene.place` |
| `Table` | stays | four one-line methods (`inside`, `change_target`, `accessible`, `copy_and_paste`) that the steps had inlined |
| download and open a file | `Readers.export_and_open`, used by each app's own wording | the composes step becomes a call |

The 13 bound composes scenarios must pass unchanged before any kind is added: the first patch is the lift alone.

## The order of work (once agreed)

1. Lift: `objects_shared.py` with the readers, `Scene`, the `Kind` and `Place` protocols, `BetweenParagraphs`, the
   common steps; composes imports them. The 13 composes runs pass, nothing else changes.
2. `Floating` and the four kinds; their composes rows.
3. `test_objects_in_creates.py` with `OnSlide`; the creates file loses `@draft`.
4. `test_objects_in_computes.py` with `AtCell` and `OnSlideTab`; the computes file loses `@draft`.
5. `kept_files.py` and the kept-file rows of the three apps (pptx `@pending:CODE-161`).

Every new failing row is a bug with an ID (size and fix-or-log asked first), never a skip (G).

## For the owner

**Owner (2026-12-04):** L1 to L4 agreed as proposed.

- **L1. Stance.** Lift only what the three apps need now; `Table` stays in the composes file as it is, plus four
  one-line methods. No base class for "an object" in general, no kinds beyond the pilot. *Proposed.*
- **L2. Common steps in one module, imported with `*`.** As `fonts_get_steps.py` does. The other way, one step module
  per app with the shared helpers only, writes each common step three times. *Proposed:* the `*` import.
- **L3. Kinds of composes outside the pilot.** The UX-104 rows keep their own `EndKind` (every kind a person can insert,
  including the table of contents); they are not made `Kind`s. *Proposed:* leave them.
- **L4. Computes slide tab as a subclass of the creates slide.** Same component (`SlideCanvas.vue`), different
  workspace around it; if the tab strip turns out to differ more than "another tab and back", it becomes its own
  `Place`. *Proposed.*
