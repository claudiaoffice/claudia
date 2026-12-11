# E10.33 to E10.35: where the stack, the group and the turn rule go in the code

Written 2026-12-01, revised twice the same day after the owner's reviews. **Status: agreed in its shape (step 4), except
what is marked open. Nothing is coded, no decision ids are used yet.** The design (screens, rules, glossary) is in `e10-1-order-and-groups.md`; this
note answers *where in the code*. Everything below was found by reading the code at `6aa1e73`, not by running it.

## Settled in the first review (owner, 2026-12-01)

- **A group has its own turning angle;** its members follow it (P of the first draft). Members keep their own angle relative to it.
- **Refit:** when a member is moved or resized inside a group, the group's frame is refitted in the same command.
- **Commands:** RestackObject, GroupObjects, UngroupObject as proposed.
- **Old files need not be read** (before the first stable release). The architecture is to be as clean as possible and not add to
  the file structure.
- **The model is front first too**, so that everything is consistent. *The records said otherwise:* E10.33's acceptance and the
  design note's answers of 2026-12-01 both read "the model keeps its back-to-front order underneath" (commit `def7d2a`), while
  the approved glossary term *Object stack* already reads "front first". Both records are corrected in this patch.
- **The design holds for the object layer of all three apps, with no exceptions.** Questions about it are asked, not assumed
  (see below).
- **pptx and odp** read and write groups.
- **`ObjectModel` is refactored** (see *Deepening ObjectModel*).
- **Build order** as proposed; multiple selection to be checked (it does not exist yet, see the facts).

## Settled in the second review (owner, 2026-12-01)

- **A:** a member's anchor points at its group; the group is the member's holder. Glossary *Holder* now reads "The slide,
  layout, sheet, paragraph or object group that an object is at" (approved with A).
- **Search, the AI and screen readers go front first too** (flip). Consequence to know: creates' `reading_order` is also the
  order in which list items in several boxes of a slide are counted (`structure.py`, `slide-session.ts`), the order of a
  tagged PDF and of the reference picker, so on a slide with several boxes of one list the numbers run from the front box to
  the back one after this work.
- **The readers of old bodies and old `AddObject` forms are deleted** in step 1; an old file or log is refused cleanly.
- **No list of all things for creates and composes in this work;** the owner puts "one component for the objects of a
  document" in the backlog.
- **Creates first in this work.** The core (`ObjectStacks`, `GroupAnchor`, the commands, the checks) is app-neutral and is
  built that way; menu rows, gestures, the list and the office files of composes and computes are later stories.
- **CODE-136 is fixed in this work; CODE-137** (the names of things and the words of an object out of `ObjectModel`) is
  logged in `bugtracker-open.md`.
- **Composes' stack:** one stack for the whole text (owner, 2026-12-01, after the explanation below). It is built in step 1,
  because the fix of CODE-136 needs an order across paragraphs; the rest of composes waits for its story.

## Composes' stack (decided: one per text)

One stack for the whole text is an *order*, not what the objects list shows. The list shows what lies under the pointer, and
its whole-view switch what lies on the page shown, so a right press never lists the objects of the whole document. What one
stack gives is that any two objects have a front and a back, wherever their paragraphs are: when the text reflows and two
objects meet on a new page, which one is in front is already known, and Bring to front means "in front of everything it can
come to lie over". With one stack per paragraph, the order between paragraphs would have to be a fixed rule (for example the
later paragraph's objects in front), and Bring to front could only pass the objects of the same paragraph. The office files
lean the same way: docx keeps a document-wide `relativeHeight`; odt's `draw:z-index` is per page. In the file, one stack is
nothing more than the order in which the text's objects are written. Decided: one stack per text.

## What the code looks like today

| Fact | Where | Consequence |
|---|---|---|
| One list per holder, back to front: `ObjectModel._stack: holder -> ids`. No command moves an object within it. | `claudia_core/objects.py` | Becomes front first, and moves into its own module. |
| **The stack is read in about 40 places** across core, the three apps, the server and the readers and writers (`objects_on`, `stack_of`, `open_holder`, `close_holder`), and **written directly from outside the model** in composes (`model.py` `move_objects` and `carry_objects` change `self._stack`). | grep | The stack has no interface of its own. A deep module for it is the first step. |
| Composes' holder is a **paragraph**, so there is one stack per paragraph, not one per page. Objects of different paragraphs have no order between them. | `claudia_composes/model.py`, `anchors.py` | "Bring to front" over an object of another paragraph cannot be said in the model today. See *Composes' stack*. |
| Composes **draws objects in the order the client happened to learn them** (`Object.values(state.objects)`), not in the stack's order. | `web/app/components/TextObjectLayer.vue:216` | Bug CODE-136 below. |
| Computes' holders are sheets, and slides since D1470. | `claudia_computes/model.py`, `slides.py` | Its object layer is one per sheet or slide, as in creates. |
| `ObjectBody` has a fixed set of fields; `from_data` refuses any other set but the older ones it still reads (`_LEGACY_SETS`, `_LEGACY_POINTERS`). `AddObject` has a `schema` with six older forms and `legacy_names`. | `objects.py` | All of that exists only to read old files and logs. Deleted in step 1 (second review). |
| The anchor is the app's own (`SlideAnchor`, `CellAnchor`, `ParagraphAnchor`), read through `anchor_from_data`; `holder` comes from it. Locks are `ObjectSet(holder, ids)`. | `objects.py`, `slides.py` | A group can be a holder for its members without a new kind of list: see *The group in the model*. |
| **Multiple selection of objects does not exist** in any app. Creates (`slide-session.ts` `selected: string \| null`), composes (`text-session.ts`) and computes (`SheetGrid.vue` `selectedObject`) each select one object; `lockObject(id)` locks `ids: [id]`. **The server is ready:** a lock is an `ObjectSet` with up to `MAX_SELECTION` = 64 ids. E10.13 lists it as open, and it was moved into E10.34 on 2026-12-01. Computes selects ranges of cells, which is not this. | web, `objects.py` | Step 3 of the build is client work in the web only, done once for the three apps. |
| **Things and their names are one layer in all three apps**: the server's `rename_thing`, `free_name` (a "<kind> n" name in the person's language), `thing_details` and `name_and_describe` (`thing_names.py`); the model's `named_things`, `thing_name`, `set_thing_name`, `RenameThing` (creates adds slides, composes adds paragraphs); the web's `renameThing`, `nameOf`, `state.renamed` (`base-session.ts`) and the pure checks in `name-and-describe.ts`, used by the one Name & describe… dialog (D1317) and by the `#` of the chat. | as named | E10.35 needs no new server code and no new name logic: a group is a thing of kind `group` ("Group" in `_KIND_LABELS`), and the name field in the chip and the rows calls `renameThing` and checks with `name-and-describe.ts`. |
| **Tools ▸ Names… exists only in computes** (`NamesDialog.vue`, `tools.names` in the computes menu only): named ranges, tables and SQL results. Creates and composes have no list of their things; they reach them through the chat's `#` and the reference picker (`reference_targets`). | `menus.generated.ts`, `structure_methods.py` | Sheet 7's "Tools ▸ Names… in creates" would be a new component. Not in this work (second review). |
| Glossary: a **holder** is "the slide, layout, sheet or paragraph that an object is at"; **Placeholder** and **Layout** are terms, but there are no placeholders in the code (no `placeholder` in core or creates). | `glossary.md` | The placeholder rule of the design waits for E10.4. *Holder* now includes the object group (A, second review). |
| The desktop clients are thin shells around the one web frontend (`clients/linux/README.md`, D42–D44). | `clients/` | The list, the chip and multiple selection are built once. |
| pptx and odp readers drop a group and report the loss `group`. | `claudia_creates_io` | Real work in both directions, step 8. |

## The group in the model (decided: A)

You asked why the members should not be stored with the group, since a group is an object and the file has a part that stores
objects. With old files out of the picture my reason for a separate `stacks` section is gone; it is withdrawn. Both ways below
store a group as one more object in the file's list of objects and add no section. They differ in which way the reference points.

**A. A member points at its group (recommended).** A member's anchor is a core anchor `GroupAnchor(group, x, y)`: its place in
the group's upright frame. The group is the member's holder, exactly as a slide is the holder of what lies on it, and the
members' order is the group's stack, kept like any other stack. The group's own anchor is the app's (a slide place, a cell, a
character), so a group lies in all three apps the same way any object does.

- Nothing new in `ObjectBody`; one new anchor kind, read by core before the app's reader is asked.
- Every stack is kept in one way, so moving an object into or out of a group is the same operation as moving it between holders
  (D1351's `rehang`), and the history, locks and undo already know it.
- The web draws a member inside its group's box at `x, y`, which is what CSS does with a nested box: turn and hit-testing compose
  with no code of ours, in all three apps.
- *Holder* in the glossary gains "or object group". Needs your approval.

**B. A group lists its members.** `ObjectBody` gains `members` (ids, front first), empty for every other kind. Members still need
a place relative to the group, so their anchors change as in A, and membership is then said twice (in the list and in the
anchor) and has to be kept equal by a check. Or members keep app anchors and absolute places, which is Q of the first draft
that you turned down.

A matches the way the rest of the model works and states each fact once. B matches "a group references other objects" more
literally. The owner chose A.

## Deepening ObjectModel

Read with the codebase-design skill. `objects.py` has 1944 lines: the body, anchor, region and event types (≈290), the
`ObjectModel` mixin (≈710) and eleven commands (≈800). Inside the mixin are eleven sections: assets, the size of a new object,
the app's seam, the stack, reading, names (134 lines), list items, typing, redaction, tables and their words (≈160), the checks,
changing and serialization.

**Candidate 1, in this work: `ObjectStacks`** (`claudia_core/object_stacks.py`). Every stack of a document: one per object layer,
one per group, each front first.

```python
class ObjectStacks:
    def stack_of(self, key: str) -> tuple[str, ...]          # front first
    def walk(self, key: str) -> Iterator[str]                # every object, groups opened, front first
    def place_of(self, object_id: str) -> tuple[str, int]    # (key, index)
    def outermost(self, object_id: str) -> str               # its outermost group, or itself
    def depth_of(self, object_id: str) -> int
    def put(self, object_id: str, key: str, at: int = 0) -> None
    def take(self, object_id: str) -> tuple[str, int]        # where it was, for the inverse
    def move(self, object_id: str, key: str, at: int) -> tuple[str, int]
    def open(self, key: str) -> None
    def close(self, key: str) -> None
```

- *Deletion test:* today the stack's rules (insert at a place, delete and return the place, rehang, open and close a holder,
  restore from a file, composes' two repairs when a paragraph goes) are written in 13 places in `objects.py` and 6 in
  composes. Deleted, they come back in all of those; kept, they live in one place.
- *Dependencies:* in-process only, so it is tested directly through this interface. The stack tests that today go through a
  whole document are replaced, not layered.
- `ObjectModel` keeps `objects_on`, `stack_of` and `walk` for its callers and answers them from `ObjectStacks`; composes' direct
  writes to `_stack` become `move`.
- **Which key a top-level object's stack has** is the app's: `layer_of(holder)`. Creates and computes: the slide or sheet itself.
  Composes: the whole text, one key for all its paragraphs.

**Candidate 2, in this work: the commands out of `objects.py`** into `object_commands.py`. This adds no depth by itself; it
gives the three new commands and the changed ones a file of readable size. Imports from `claudia_core` stay as they are.

**Candidate 3, in this work: the checks** (`check_object` and the eleven `_check_*`, ≈130 lines) become one internal module
behind `check_object`, because the group's checks (two or more members, depth 8, the turn rule) go there. An internal seam, not
part of `ObjectModel`'s interface.

**Candidate 4, in this work (yes, second review): delete the readers of old forms**: `_LEGACY_SETS`, `_LEGACY_POINTERS`,
`_from_legacy`, `AddObject.schema` 1 to 6 and `legacy_names`, and the `shared_names` switch that only they need.

**Later, not in this work (to log on the architecture track if you agree):**
- *Thing names* (134 lines in the mixin, extended by creates for slides and by composes for paragraphs through `yield from
  super()`): one name space owned by the document, to which each app adds its kinds of thing. Deep and shared by all three apps,
  but no change of this work needs it.
- *The words of an object* (list items, typing, the words of a table's boxes, ≈250 lines): one module for "an object's text".

## Class diagram 1: the core (`claudia-core`), with A

```mermaid
classDiagram
    class ObjectModel {
        objects : dict id to VisualObject
        stacks : ObjectStacks
        layer_of(holder) the app's
        objects_on(key) front first
        walk(key) groups opened, front first
        selection_of(id) the hold of the outermost group
        stiff_kind(id)       what keeps it from turning (every member counts)
        group_command(ids) the one rule for Group and for a drop
        restack_command(id, place)
    }
    class ObjectStacks {
        <<new, object_stacks.py>>
        stack_of(key)
        walk(key)
        place_of(id)
        outermost(id)
        depth_of(id)
        put(id, key, at)
        take(id)
        move(id, key, at)
    }
    class ObjectChecks {
        <<internal, moved out>>
        check(obj)
        check_group(obj) members, depth, turn rule
    }
    class VisualObject {
        body : ObjectBody
        anchor : A or GroupAnchor
    }
    class ObjectBody {
        kind : text, shape, image, chart, container, table, group
        w, h, rotation
    }
    class GroupAnchor {
        <<new>>
        group : holder
        x, y in the group's upright frame
    }
    class ObjectTree {
        <<new value>>
        root : VisualObject
        members : tuple of ObjectTree
    }
    class Command {
        <<object_commands.py>>
        apply(ctx) returns inverse
    }
    class RestackObject { <<new>> }
    class GroupObjects { <<new>> }
    class UngroupObject { <<new>> }
    class AddObject { <<changed: optional members>> }
    class RemoveObject { <<changed: optional members>> }
    class ResizeObject { <<changed: refit and members>> }
    class ObjectsChanged { <<changed: front first>> }

    ObjectModel --> ObjectStacks : owns the order
    ObjectModel --> ObjectChecks : checks with
    ObjectModel --> VisualObject : objects
    VisualObject --> ObjectBody
    VisualObject --> GroupAnchor : a member's anchor
    ObjectTree --> VisualObject
    ObjectTree --> ObjectTree : members
    Command <|-- RestackObject
    Command <|-- GroupObjects
    Command <|-- UngroupObject
    GroupObjects ..> ObjectTree
    AddObject ..> ObjectTree
    RemoveObject ..> ObjectTree
    ObjectModel ..> ObjectsChanged : emits
```

`ObjectTree` ("an object and what it holds") is what Add, Remove, paste, copy and the office files pass around, so that a
group with its members is one undo, one paste, one import.

## Class diagram 2: the web (`web/app`), for all three apps

```mermaid
classDiagram
    class BaseSession {
        state.order : key to ids, front first
        state.selection : ids, was one id
        lockObjects(ids)
        renameThing(id, name) exists
        groupObjects(ids)
        restackObject(id, place)
        ungroupObject(id)
    }
    class ObjectTreeTs["object-tree.ts"] {
        <<new>>
        outermost(id)
        canTurn(id) mirrors the server rule
        frameOnLayer(id) only for a member being edited
    }
    class ObjectNode {
        <<new, extracted>>
        draws one object, a group draws its members inside itself
    }
    class SlideCanvas { creates }
    class TextObjectLayer { composes }
    class SheetGrid { computes }
    class SlideView { show, thumbnails, print }
    class ObjectsList {
        <<new>>
        rows front first, drag lines, forming group
    }
    class NameField {
        <<new>>
        renameThing, checks of name-and-describe.ts
    }

    BaseSession --> ObjectTreeTs
    SlideCanvas --> ObjectNode
    TextObjectLayer --> ObjectNode
    SheetGrid --> ObjectNode
    SlideView --> ObjectNode
    ObjectNode --> ObjectNode : members
    SlideCanvas --> ObjectsList : Objects here
    TextObjectLayer --> ObjectsList
    SheetGrid --> ObjectsList
    ObjectsList --> NameField : name in a row
    ObjectNode --> NameField : chip on the frame
```

With the model front first there is no reversal in the web: `cycleObject` gets the stack as it is, so computes' Ctrl+Alt+PgDn
walks front to back as E10.33 says. Selection moves from the three apps' own `selected` into `BaseSession`, where `lockObject`
already lives; that is what makes it one implementation.

## The turn rule (unchanged from the first draft)

- `ObjectModel.stiff_kind(id)`: a chart or a table cannot turn; a group only if every member, nested included, can (it was `can_turn_object`, dropped by the code review: only a test used it).
  `turn_command` refuses with the sentence for the kind found ("A group with a chart does not turn.").
- `check_group`: a group with an angle other than 0° holds no chart or table at any depth. This refuses "A turned group cannot
  hold a chart." for a drop, a paste and an import alike.
- The web mirrors `canTurn` only to hide the handle and the entry (D1600, D1604); the server decides.
- A refit of a turned group is rounded to whole units, so it can shift the whole group by at most one unit; members never shift
  against each other. Tested as a property.

## Where each rule lives

| Rule | Where |
|---|---|
| Front first in everything | the model (`ObjectStacks`), the file, the wire; the web shows what it gets |
| Search, the AI and screen readers read front first (second review) | `object_texts.py`, creates' `reading_order`, `slide_lens.py` and the snapshot read `walk(...)`: nothing reads against the stack |
| Group and drop: the group lies where its front-most member lay | `ObjectModel.group_command` (server); the list and Format ▸ Group call the same method |
| A hold on a member is a hold on its outermost group | `ObjectModel.selection_of` |
| Cut and copy for any object | `ObjectTree` |
| Delete a group removes its members | `RemoveObject` carries the tree; its inverse is `AddObject` with it |
| Nesting at most 8, a group has two or more members | `check_group` |
| "Group n" | `free_name` with the new label "Group"; generic, so not written to a file as a bookmark (D1311) |
| 500 objects per holder | counted per stack, members in their group's (assumption) |

## Commands and wire

| Command (log name) | Carries | Inverse |
|---|---|---|
| `core.RestackObject` | `id`, `place` in its stack (0 is the front) | the old place |
| `core.GroupObjects` | the group as an `ObjectTree`, its place, the members' former keys and places | `UngroupObject` |
| `core.UngroupObject` | `id`, the members' places to give back (a turned group's turn is added to its members' own) | `GroupObjects` |
| `core.ResizeObject` of a group | the members' former frames (scaling is eager) | `ResizeObject` |
| `core.MoveObject`, `core.ResizeObject` of a member | the refit of its group, carried as `RotateObject` carries its anchor | the same command with the old values |
| `core.AddObject` / `core.RemoveObject` | optional `members` (a tuple of `ObjectTree`) | each other |

Server methods `restack_object`, `group_objects` and `ungroup_object` go next to `rotate_object` in `object_methods.py`, so all
three apps have them. `ObjectsChanged` carries the order of the holder's stack as today; a group's stack travels in the event of
the group as a holder. One history line per command (D82).

## Build order

1. **Deepen** (no behaviour change except the order): `ObjectStacks`, front first (reading order included), the commands out of
   `objects.py`, the checks, the legacy readers deleted. Composes' writes to `_stack` go. Then **CODE-136**: composes draws its
   objects in the stack's order (a failing test first).
2. **Restack** (E10.33): `RestackObject`, Bring to front, Send to back, history line.
3. **Multiple selection** (E10.34): in `BaseSession`, for the three apps.
4. **Group and Ungroup**: `GroupAnchor`, nesting, hold, turn rule, name, copy and paste, `ObjectNode`.
5. **The objects list** (E10.33).
6. **The drop forms a group** (E10.34), Take out.
7. **Names** (E10.35): the chip and the field in rows.
8. **Office files**: pptx and odp groups.

## Questions

All questions are answered (see the two *Settled* sections). The scenarios (`specs/creates/stack-order.feature`,
`groups.feature`, `object-names.feature`, `specs/composes/objects-in-order.feature`) were approved on 2026-12-01 with every
proposal of their review files, and the decisions are written: D1740 to D1755 (D1743 replaces D1222).

## Bugs found while reading (size 1 huge to 3 small): fix or log?

| ID (proposed) | Size | What |
|---|---|---|
| CODE-135 (planned: fixed at the end of this work) | 3 | stale "groups come later (E10.4)" in `claudia_creates/__init__.py` and `model.py`; also in `claudia_creates_io/pptx.py:5` |
| CODE-136 (logged, fixed in this work, step 1) | 3 | composes draws its objects in the order the client learned them (`TextObjectLayer.vue:216`, `Object.values(state.objects)`), not in the stack's order, so two overlapping objects can lie the other way round after a reload or for a colleague |
| CODE-137 (logged, later) | 3 | `ObjectModel` holds the names of things and the words of an object, two modules of their own |

## Assumptions (for the patch notes)

- 500 objects per holder counts each stack (a group's members in the group's).
- A group has no style of its own; how the style slot check treats kind `group` is settled by the first test.
- The rule "a placeholder-bound object cannot be grouped" waits for E10.4.
- The file keeps the objects in stack order, front first, which is how `ObjectStacks` is restored.

## What could not be run

Nothing was run: no server, no browser, no tests. The class diagrams were rendered with mermaid-cli to check they parse. Not read:
how `claudia_creates_io` and `web/app/lib/print` draw a slide for print and export, how `creates/search.py` reaches the objects,
the drag code of `SlideCanvas.vue` and `TextObjectLayer.vue`, the readers and writers of docx, odt, xlsx and ods for groups,
whether composes has headers or footers with objects, and the menus workbook.
