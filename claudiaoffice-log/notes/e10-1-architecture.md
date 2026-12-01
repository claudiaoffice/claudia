# E10.33 to E10.35: where the stack, the group and the turn rule go in the code

Written 2026-12-01. **Status: proposal for the owner (step 4). Nothing is decided, nothing is coded, no decision ids are used.**
The design (screens, rules, glossary) is in `e10-1-order-and-groups.md`; this note only answers *where in the code*.
Everything below was found by reading the code at `ca1be9e0`, not by running it.

## What the code looks like today (facts the proposal rests on)

| Fact | Where | Consequence |
|---|---|---|
| One flat list per holder, back to front: `ObjectModel._stack: holder -> ids`. No command moves an object within it. | `claudia_core/objects.py` | Order commands and a second kind of list (the members of a group) both go here. |
| `ObjectBody` has a fixed set of fields (`_BODY_FIELDS`); every stored body must have exactly these, older sets are read through `_LEGACY_SETS`. The comment says: a new kind uses `ref`, no new field. | `objects.py` | A member list in the body would be a format change for every stored object. |
| `ref` points at a *shared definition* (`AssetStore`, with users and "forget", D1431). | `objects.py`, assets | A group is not shared; it is structure. `ref` does not fit. |
| The anchor is the app's own type (`ObjectModel[A]`; creates: `SlideAnchor(slide, x, y)`), and `holder` is read from it. Locks, names and the on-slide check all go through it. | `slides.py`, `objects.py` | A member cannot get a different anchor type (a `GroupAnchor`) without breaking `ObjectModel[SlideAnchor]`. |
| Commands carry final values and return their exact inverse. `RotateObject` already carries an optional `anchor` ("one undo takes back both"); `AddObject` has a `schema` number and `at`. | `objects.py` | The same pattern carries what a group needs (members, refits). |
| A hold is an `ObjectSet(holder, ids)`; a command's `regions()` asks `selection_of(id)`. `MAX_SELECTION = 64` is enforced when a client sends one. | `objects.py` | The server already takes several ids in one selection. One place decides what a hold on a member means. |
| Turning is integer arithmetic from a sine table (D910): `turned_extent`, `nudge_into`; whole degrees about the frame's centre. | `turning.py` | A group's turn can be checked on every server with the same verdict. |
| `ObjectsChanged` carries the changed objects, the removed ids and `order` of the whole holder, "so a view needs no query". | `objects.py` | The tree of a group must travel in the same event, or views need a query. |
| The web draws every object as an absolutely placed `div` in slide units, flat, in `order`, with CSS `rotate()` about the centre. Hit-testing is the browser's (`@pointerdown` per object). The selection is one id (`state.selected`). | `SlideCanvas.vue`, `SlideView.vue`, `slide-session.ts` | Nested `div`s compose turns and hit-testing for free; `elementsFromPoint` answers "what lies here" **front first**, the order you decided. Multiple selection is a real change in the web layer. |
| The desktop clients are thin shells around the one web frontend ("everything inside the document is the web app", `clients/linux/README.md`, D42–D44). | `clients/` | One implementation of the list, the chip and the gestures serves all three clients. |
| **`NamesDialog.vue` is computes only**: named ranges, tables, SQL results. There is no list of a slide's objects. | `web/app/components/NamesDialog.vue` | Sheet 7's "Tools > Names…" for creates is a **new** component, not a re-sort of an existing one. This answers the "not checked" of round 2. |
| `objects_on(holder)` is the top level only, and it is what these read: creates' `reading_order` (`model.py`), `claudia_core/object_texts.py`, the slide snapshot the server sends (`claudia_server/creates.py:205`) and the AI's view of a slide (`slide_lens.py:68`). | those four | A member's words would be skipped by screen readers and by the AI, and a client would get no members, unless they read a walk that goes into groups. Direction stays back to front (your decision). `creates/search.py` does not call `objects_on`; how it reaches the objects is not read yet. |
| pptx and odp readers drop a group and report it as a loss (`group`). | `claudia_creates_io` | E10.34's import/export part is real work in both directions. |
| There are **no layout placeholders in the code yet** (no `placeholder` in creates or core). | grep | "A placeholder-bound object cannot be grouped" cannot be built or tested now. It becomes one check when E10.4 lands. |

## The proposal in one paragraph

A group is an object of the kind `group`. Its **members and their order are not in the object's body** but in a new small
module, `claudia_core/stacking.py` (class `Stacking`), which takes over `_stack` from the 1944-line `ObjectModel` and knows both
kinds of stack: the top-level stack of a holder and the stack of a group. A group has its **own frame and its own turning angle**
(stored); its members sit in the group's own upright coordinates and **follow** the group. One new value, `ObjectTree` ("an
object and whatever it holds"), is what Add, Remove, paste, copy and the office-file import and export pass around.
Order, grouping and ungrouping are three new core commands. The web draws groups as nested `div`s, and the list, the chip and
the multiple selection are web components built once for all three clients.

## Class diagram 1: the core (`claudia-core`)

```mermaid
classDiagram
    class ObjectModel {
        objects : dict id to VisualObject
        stacking : Stacking
        stack_of(holder) top level, back to front
        members_of(group)
        walk(holder) every object, groups open, back to front
        selection_of(id) the hold of the outermost group
        can_turn_object(id) every member can turn
        group_command(ids) the one rule for Group and for a drop
        restack_command(id, place)
        check_group(obj) members, depth, turn rule
    }
    class Stacking {
        <<new, claudia_core/stacking.py>>
        stack_of(holder)
        members_of(group)
        parent_of(id)
        top_of(id) outermost group, or the id itself
        depth_of(id)
        walk(holder)
        place_of(id)
        put(id, parent, at)
        take(id)
        to_data() and restore()
    }
    class ObjectTree {
        <<new value>>
        root : VisualObject
        members : tuple of ObjectTree
    }
    class VisualObject {
        body : ObjectBody
        anchor : A
    }
    class ObjectBody {
        kind : text, shape, image, chart, container, table, group
        w, h, rotation
    }
    class Command {
        <<existing base>>
        apply(ctx) returns inverse
    }
    class RestackObject { <<new>> }
    class GroupObjects { <<new>> }
    class UngroupObject { <<new>> }
    class ResizeObject { <<changed: optional members>> }
    class AddObject { <<changed: optional members, schema 7>> }
    class RemoveObject { <<changed: optional members>> }
    class ObjectsChanged { <<changed: adds groups map>> }

    ObjectModel --> Stacking : owns the order
    ObjectModel --> VisualObject : objects
    VisualObject --> ObjectBody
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

**Why `Stacking` is its own module (placement reasoning).** `ObjectModel` already mixes assets, names, text, checks and the
stack. Order and membership are one idea ("who lies where, and in what"), they need a handful of operations, and they have to be
tested without a document around them. A small interface (`put`, `take`, `parent_of`, `top_of`, `walk`) hiding the two kinds of
list is a deep module in the sense of §5 of the coding standards. It is also what keeps the places that read the order
honest: `walk` is the one way to read "every object", so the screen reader's reading order, `object_texts`, the AI's slide view
and the snapshot sent to clients change one line each and cannot disagree.

**Why membership is not in the body.** Three ways were considered and rejected:

1. *Members in `ref`* (a group definition, as for a container): a definition is shared and has users and "forget" (D1431); a group
   is used by exactly one object and is not a thing you can reuse.
2. *A `members` field in `ObjectBody`*: every stored body, in every file and log, gains a key; `from_data` requires the exact set
   of fields, so an extra `_LEGACY_SETS` generation is needed, for a kind that most objects are not.
3. *A group as a holder of its own* (members hold `holder = group`): the holder comes from the anchor, the anchor type is the
   app's, and locks, names and the on-slide check all key on the slide. A member would need an anchor of another type.

The way chosen stores the order next to the objects, as `restore_objects` already does for assets ("a kind of asset the stored form
does not have is empty"): `serialize` gets one more section, `stacks`, and a document without it reads as it always did.
Because an older server would show members as loose objects at the wrong places, this is a change of the file format. Before the
first stable release that is allowed if it is recorded in the decision log and the changelog (coding standards §4); it will be.

## Class diagram 2: the web (`web/app`)

```mermaid
classDiagram
    class SlideSession {
        state.order : holder to ids, back to front
        state.groups : group to member ids
        state.selection : ids, was one id
        groupObjects(ids)
        restackObject(id, place)
        ungroupObject(id)
    }
    class StackOrder["stack-order.ts"] {
        <<new>>
        frontFirst(order) the one reversal
    }
    class ObjectTreeTs["object-tree.ts"] {
        <<new lib/object-tree.ts>>
        topOf(id)
        canTurn(id) mirrors the server rule
        effectiveFrame(id) only for a member being edited
    }
    class SlideCanvas { selection, elementsFromPoint for Objects here }
    class ObjectNode {
        <<new, extracted>>
        draws one object, a group draws its members inside itself
    }
    class SlideView { show, thumbnails, print }
    class ObjectsList {
        <<new>>
        rows front first, drag lines, forming group
        used in the popover and in Tools Names for creates
    }
    class NameChip {
        <<new>>
        click opens the name field
    }
    class NamesDialog { <<computes only, unchanged>> }
    class SheetGrid { stepObject }

    SlideSession --> StackOrder
    SlideSession --> ObjectTreeTs
    SlideCanvas --> ObjectNode
    SlideView --> ObjectNode
    ObjectNode --> ObjectNode : members
    SlideCanvas --> ObjectsList : Objects here
    ObjectsList --> NameChip : name in a row
    SlideCanvas --> NameChip : on the frame
    SheetGrid ..> StackOrder : ids front first
```

`ObjectNode` is the one structural change in the web: today `SlideCanvas.vue` and `SlideView.vue` each draw the flat list with the
same style helpers. A recursive node serves both, and because a member `div` sits inside its group's `div`, CSS composes the group's
turn with the member's own and the browser's hit-testing keeps working with no code of ours. Only a member that is being edited
(handles, status line) needs `effectiveFrame`.

## The turn rule and the group's angle (the question the design note left open)

Two ways to relate a group's angle to its members' angles:

| | **P: the group has a stored angle; members follow** (proposed) | **Q: a turn is applied to each member's frame** |
|---|---|---|
| Stored | group: frame and `rotation`; members: place and size in the group's upright coordinates, own `rotation` relative to it | group: no angle (always 0); members: absolute place and angle |
| Turn the group | one number changes | every member gets a new centre (rounded to whole units) and a new angle |
| Turn by 30° then −30° | exactly back | up to a unit of drift per member per round |
| "Rotate by…" and "Turned to 30°" | work as for any object (the mock-up says "at the angle the group has (0°)") | the group has no angle to show; the dialog could only say "by" |
| Scale a turned group (decided: frames and places scale, text and lines do not) | scale in the upright coordinates, then turn: rectangles stay rectangles | the group's frame is an axis-aligned hull of turned members; stretching it shears them, so it needs a new refusal |
| pptx / odp | a group has `rot` there (`grpSp`, `draw:g` transform): one to one | import has to bake the turn into the members, export writes angle 0 |
| Cost | everything that needs a member's place on the slide needs `effectiveFrame` (the web does not, see above; the server only for the checks below) | nothing downstream changes |
| Turn rule | one check, `check_group`: a group with a turn other than 0° at any level holds nothing that cannot turn | members' own angles must stay 0: same effect, but a turn would have to give a chart an angle, which it refuses, so the group's turn fails half way unless it is checked first |

**Proposal: P.** The rules you approved hold in both; P is the only one that keeps "Rotate by…", the turn notice and scaling
working as for every other object, and the only one that maps to the office formats.

How the rules are enforced, in one place each:

- `ObjectModel.can_turn_object(id)`: a chart or a table cannot turn; a group can turn only if every member, nested included, can.
  `turn_command` uses it and refuses with the sentence for the kind found ("A group with a chart does not turn.").
- `ObjectModel.check_group(obj)`: a group has two or more members, no paragraph, nesting at most 8 deep, and **if its angle is not
  0°, no descendant is a chart or a table**. This is what refuses "A turned group cannot hold a chart." for a drop *and* for a
  paste *and* for an import, so no path can skip it.
- The web mirrors `canTurn` only to hide the handle and the menu entry (D1600, D1604); the server decides.
- The server checks that a turned group's outline is on the slide with the existing sine-table arithmetic, on the hull of the
  members' own turned outlines (the same conservative rounding as `turned_extent`).

**The one thing P costs: the group's frame must hug its members** (selection frame, handles, "on the slide"). When a member is
moved or resized inside the group, the group is **refitted** in the same command: the frame grows or shrinks to the hull, the
siblings' places are re-based, and the group's place on the slide is corrected so no member moves. It is the pattern
`RotateObject.anchor` already uses (the command carries the extra change; one undo takes back both). For an upright group it is exact.
For a turned group the correction is rounded to whole units, so a refit can shift the *whole group* by at most one unit; the
members never shift against each other. I would test this as a property ("turn by a then −a restores every member exactly; a
refit moves no member by more than one unit and no two members against each other").

## Where each of your rules lives

| Rule | Where | Notes |
|---|---|---|
| Front first in everything that shows or steps through the stack | **web only**: `lib/stack-order.ts` (`frontFirst`). The model stays back to front. | One reversal for the list, Tab / Select next, the status line and the history's places. `cycleObject` is unchanged; `SheetGrid.stepObject` hands it ids front first, which flips Ctrl+Alt+PgDn as E10.33 says. |
| Search and the AI read back to front | `object_texts.py`, `reading_order`, `slide_lens.py`: `objects_on` becomes `walk` (search: after reading how it gets its objects). The snapshot in `server/creates.py` sends the members and the `groups` map. | A group's members are read at the group's place, back to front. Without this a member's words would vanish from screen readers and the AI. |
| Group and a drop are one rule: the group lies where its front-most member lay, objects between end up behind it, members keep their order | `ObjectModel.group_command(ids)` (server) | The list's drop and Format > Group call the same server method (`group_objects`). Behaviour exists once (coding standards §3). |
| A hold is on the whole group; members cannot be pressed | `ObjectModel.selection_of(id)` returns the hold of `top_of(id)` | One place. Every member command's `regions()` already goes through it. |
| Cut / Copy work for any object | `ObjectTree` | Copy takes the tree, paste is `AddObject` with the tree. The same value is what the workbook rows are about. |
| Delete on a group removes its members | `RemoveObject` carries the tree of what it removed | Its inverse is `AddObject` with that tree, so one undo brings back everything. |
| Nesting at most 8 | `check_group` | |
| Names: "Group n" is the first free number in the document's name space (E1.13) | `ObjectModel.names_in_use` / `check_thing_name` exist and are generic | The group is a thing like any other; no new name code. |
| `MAX_OBJECTS_PER_HOLDER` (500) | counted over `walk(holder)`, members included | Assumption, see below. |
| No flip for the text order of search and the AI | unchanged | |
| Alignment | out of scope | |

## Commands and wire

| Command (log name) | Carries | Inverse |
|---|---|---|
| `core.RestackObject` | `id`, `place` (an index in its own stack; Bring to front / Send to back send the first / last place) | `RestackObject` with the old place |
| `core.GroupObjects` | the group as an `ObjectTree`, its place in the stack, and the members' former places | `UngroupObject` |
| `core.UngroupObject` | `id`, and the members' places to give back (a turned group's members get the turn added to their own and new absolute places) | `GroupObjects` with the same data |
| `core.ResizeObject` | adds optional `members`: the members' former frames when the object is a group (eager scaling) | `ResizeObject` carrying them |
| `core.AddObject` (schema 7) / `core.RemoveObject` | optional `members` (a tuple of `ObjectTree`), written only when set | each other |
| `core.MoveObject`, `core.RotateObject` | unchanged for a group: only the group's own anchor or angle changes | unchanged |

Server methods (next to `rotate_object` in `object_methods.py`): `restack_object(id, place)`, `group_objects(ids)`,
`ungroup_object(id)`; each answers with the usual `done(...)`. `ObjectsChanged` gains `groups`: for each group of the holder
that exists after the change, its member ids back to front, so a view rebuilds the tree from the event alone. The history gets one
line per command (D82), which is what the mock-ups assume ("3 → 1 of 4"). **Open for the build:** a command's `summary` is read
without the model, so the old place must be carried or read from the inverse; the wording is decided when the first test for it
is written.

Composes and computes get nothing yet: `group` is added to `object_kinds` of creates only. The core code is app-neutral, so their
stories are the menu rows, the anchor and the object list, not a second implementation.

## Import and export

- **Read** a pptx `grpSp` or odp `draw:g` into an `ObjectTree`. Child coordinates are scaled into the group's frame when read
  (the group's own scale is eager, as decided), so what is stored never has a child coordinate system of its own. A group's `rot`
  is read as the group's angle; a group that holds a chart or table and has a turn is read upright with the loss reported (the
  existing loss list keeps its code `group` for what still cannot be read, e.g. a flipped group).
- **Write** a group as `grpSp` / `draw:g` with child coordinates equal to its frame.
- Both readers' "group" loss disappears for the cases above; `export-losses` and the docs text change with them.
- The code under `claudia_creates_io` and `web/app/lib/print` that draws a slide for print and export has not been read; it needs
  the same nesting as `ObjectNode`.

## Order of building (tracer bullets, each shippable)

Each step ends with its scenarios green and the "use it before delivery" run.

1. **Restack** (E10.33 core): `Stacking` extracted from `ObjectModel` with no behaviour change; `RestackObject`; Bring to front /
   Send to back; the history line; `stack-order.ts`. No groups yet.
2. **Multiple selection** (E10.34): `state.selected` becomes a set; marquee, Shift+click, Select all objects; move and delete a
   selection; the hold of several.
3. **Group and Ungroup** with nesting, hold, turn rule, name, copy and paste (`ObjectTree`), `ObjectNode`.
4. **The objects list**: Objects here, drag lines to reorder, row menus, keyboard (E10.33).
5. **The drop forms a group** in the list (E10.34), Take out.
6. **Names**: the chip, the field in rows (E10.35), Tools > Names for creates.
7. **Office files**: read and write groups.
8. Computes and composes (two later stories).

Steps 1 and 2 do not depend on each other and can be two patches in either order.

## Questions for you

1. **P or Q** for the group's angle (recommended: P, above).
2. **Membership outside the body, in a new `stacks` section of the file** (recommended), with the format change recorded in the
   decision log and the changelog.
3. **A refit** when a member changes inside a group (recommended), accepting a one-unit rigid shift of a *turned* group.
4. **Tools > Names… for creates** is new work (6 in the list above), not a re-sort. Keep it in E10.35 as drawn, or take it
   out of this work and ship the list only as the popover?
5. The order of building above, or another.

## Bugs found while reading (size 1 huge to 3 small): fix or log?

| ID (proposed) | Size | What |
|---|---|---|
| CODE-135 (already planned: fixed at the end of this work, not logged) | 3 | the stale docstrings in `claudia_creates/__init__.py` and `model.py`; `claudia_creates_io/pptx.py:5` has the same "templates, layouts and groups (E10.4, E10.8) are not here yet" and should be fixed with it |
| (finding, not a bug) | – | `creates` `reading_order` reads `objects_on`, so once groups exist it would skip their members' words; it is part of step 3, not a bug now |

## Assumptions (for the patch notes)

- The group's frame hugs its members at all times; the file stores the stacks in a new section; format change before first stable.
- 500 objects per holder counts members.
- A group has no style of its own, so the style slot check (`_check_slot`) must treat kind `group` as "no style"; how exactly is
  settled by the first test.
- The Names panel for creates is new.
- The rule "a placeholder-bound object cannot be grouped" waits for E10.4 (no placeholders in the code today).

## What could not be run

Nothing was run: no server, no browser, no test suite. The two class diagrams were rendered with mermaid-cli to check that they parse; nothing else was checked by running. Not read: `claudia_creates_io` and `web/app/lib/print` (how a slide is drawn
for print and export), the drag code of `SlideCanvas.vue` beyond its hooks, `object_methods.py` beyond the `rotate_object`
registration, the key-clash check and the menus workbook, how `creates/search.py` reaches the objects, and whether the AI's slide view reports places.
