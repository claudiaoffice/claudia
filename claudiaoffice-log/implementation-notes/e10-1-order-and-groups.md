# Stack order and groups of objects (E10.33 to E10.35, CODE-136; D1740–D1755)

Branch `e10-1-order-and-groups`. The design is in `notes/e10-1-order-and-groups.md`, the architecture in
`notes/e10-1-architecture.md`, the decisions are D1740 to D1755. This note says what was built, step by step, in the
order of the architecture's build plan.

## Step 1: one module keeps every object stack, front first (D1740, D1753, D1754), and CODE-136

```
claudia_core.object_stacks   ObjectStacks: open, close, stack_of, put, take, move, place_of     front first
claudia_core.objects         ObjectModel.stacks, layer_of, painting_order, layer_painting_order,
                             carry_object; ObjectsChanged.layer, its order the layer's
claudia_composes.model       TEXT_LAYER, layer_of: one stack for the whole text
claudia_server.composes      objects: the text's objects back to front (the one in front last)
web lib/objects.ts           stackOrder, paintingOrder, TEXT_LAYER; ObjectsEvent.layer
```

**The model.** `ObjectModel` no longer keeps a list per holder. `ObjectStacks` keeps one stack per object layer, front
first; `ObjectModel` keeps which objects are at which holder (`_on`) and asks `layer_of(holder)` which stack they lie
in. On a slide and a sheet that is the holder itself, so nothing changes there but the direction. A text answers
`TEXT_LAYER` for every paragraph: its objects lie in one stack, and a paragraph is only what an object hangs from. An
object that a text edit carries to another paragraph keeps its place in the stack (`carry_object`); so does one moved
there by a person (`rehang_object`). Composes' two direct writes to the old `_stack` are gone.

**The order at the edges.** The model, the file, events and snapshots are front first. What paints or writes an office
file wants the other direction, so it asks for it by name: `painting_order(holder)` and `layer_painting_order(layer)`
give the objects back to front. The pptx, odp, xlsx and ods writers and the composes `objects` method use them. The
readers needed no change: they read a file back to front and put each object in front, which ends front first.

**What is read follows the stack** (D1740): search, `object_texts`, the AI's slide view and creates' reading order are
front first, so the items of one list spread over several boxes of a slide are counted from the front box to the back
one.

**The event.** `ObjectsChanged` carries `layer`, the key of the stack, and `order` is that stack front first. On a slide
or a sheet nothing differs but the direction; in a text every event carries the whole text's order, which is what the
web needs to draw it.

**The web.** `stackOrder(order, objects)` is the stack as it is (front first), `paintingOrder` the same reversed. The
sessions' `slideObjects` and `sheetObjects` keep their promise "the one in front last" by painting order; the reading
order of creates, `objectsIn` of composes and computes' Select next object (Ctrl+Alt+PgDn) take the stack as it is, so
the next object is the one behind. The base session keeps `order` by layer.

**CODE-136.** Composes drew its objects in the order the client happened to learn them, so after a reload, or for a
colleague, an object of an earlier paragraph lay under one of a later paragraph whatever their order. The text session
now keeps the text's one stack (from the `objects` answer and from every event) and `TextObjectLayer` paints it back to
front. `specs/composes/objects-in-order.feature` is bound (`tests/e2e/specs/test_objects_in_order.py`); its two `@core`
scenarios fail on the code before this work (the picture is drawn over the text box put in after it) and pass with it.
Its two `@extended` scenarios (moving an object's anchor, joining paragraphs) are not automated in the browser; the model
tests `test_an_object_moved_to_another_paragraph_keeps_its_place_in_the_stack` and
`test_joining_two_paragraphs_keeps_the_order_of_their_objects` check the same.

### Old documents are refused, not misread (D1753)

A log written before this step counts the places in a stack from the back (`AddObject.at`, set by the undo of a
removal; `MoveObject.at`), and a snapshot lists the objects back to front. Read now, both would restack objects
silently. So `AddObject` is schema 7 and `MoveObject` schema 2, and the kernel's registry *retires* the older schemas
(`CommandRegistry.retire`): decoding one raises `RetiredSchema`, a `ValueError` whose message a person can read ("The
document was written by an earlier version of claudia, whose files are not read any more: …"). The file store passes it
on as the reason the document cannot be opened, and leaves the file as it is. The three apps' state schemas went up
(creates 19, composes 17, computes 20), so an old snapshot is not used either. With old forms out of reach, the readers
of old object bodies (`_LEGACY_SETS`, `_LEGACY_POINTERS`, `_from_legacy`), the `AddObject` upcasters, its
`legacy_names` and the `shared_names` switch of `insert_object` and `check_object` are gone, with the tests that read
old forms; `test_object_ref.py` now checks that they are refused. `RenameThing.legacy_names` stays: it is about names
shared with named ranges (D552), not about objects.

### The commands have a module of their own (D1753)

The object commands moved from `objects.py` to `claudia_core/object_commands.py` (`objects.py`: 1944 → 1175 lines; the
commands: 804). `claudia_core` exports the same names, so no import outside the package changed but two inside it
(`asset_commands`, `object_texts`). The model builds four commands itself (`turn_command`, `rename_command`,
`restyle_users`) and a selection checks for `RemoveObject`; those import from `object_commands` where they are used,
since the commands are built on the model. The checks of an object move into a module of their own in step 4, with the
checks of a group: moving them now, with nothing new to hold, would only be churn.

### Tests that changed and why

The behaviour changed by decision, so tests that stated the old direction were turned, never loosened:

- *Model order* (creates, computes, composes, server): expectations written back to front are now front first.
- *File order* (creates-io, computes-io, the catalogue's specs in `test-documents/`, `scripts/odf_libreoffice_check.py`):
  where a test means "as the file lists them" it now says `painting_order`; three bullet tests now list the file's own
  order. A pptx reader names shapes by file order, so one test now finds the box it changes by its words.
- *Fixtures* whose meaning was "read in this order" (the list deck of `test_creates_lists.py`, the deck of
  `test_server_structure_methods.py`) put their boxes in so that they still read in that order.
- *Web*: test events carry `layer`, and fake servers list objects front first, as the real one does.
- Two pptx tests that indexed the second object of a slide would have pointed at the title and passed by accident; they
  now say `painting_order`.

### Assumptions

- `TEXT_LAYER` is `"*text"`: an id starts with a letter, so it can never be a paragraph's.
- The reason `RetiredSchema` gives is English, as `SchemaTooNew`'s is: kernel errors carry fixed English prose (see
  `errors.py`), and the server shows it inside its translated "… cannot be opened: {reason}".
- A text keeps one stack for the whole document; headers and footers (not built) will need a decision of their own.

### What could not be run

The Python suites of every touched package, the root `tests/`, the web unit tests, the type check, ruff, mypy and eslint
were run. The browser: the CODE-136 scenarios in Chromium; the whole `@core` suite in Chromium (160 passed, 23 expected
failures of `@pending` scenarios, 94 skipped for steps not automated yet, none failed). Not run: Firefox, the desktop clients (they show the same web app), and the files in PowerPoint and
LibreOffice beyond what `scripts/odf_libreoffice_check.py` checks.

## Step 2: Bring to front and Send to back (E10.33, D1741)

**Core.** `RestackObject(id, place, was, of)` (in `object_commands.py`) puts an object at another place of its stack,
counted from the front. `ObjectModel.restack_command(id, place)` builds it: `None` when the object lies there already
(no step, nothing in the history), a `ValueError` for a place outside the stack. `restack_object` is the change itself,
through `ObjectStacks.move`; undo is the same command back. The event is the holder's `ObjectsChanged`, with its layer's
stack, front first.

**Server.** `restack_object(id, place, base)`: a write; a place the object already has answers with the current
revision and makes no step. Reviewed as sent by a person (`command_senders.json`) and as reading the content
(`method_reads.json`).

**Menus.** Format ▸ Arrange ▸ Bring to Front (Ctrl+Alt+Shift+Home) and Send to Back (Ctrl+Alt+Shift+End), in creates
only for now, repeated in the object's menu after Rotate By. Their rows are in `notes/claudia-menus.xlsx`, and the
workbook's key check passes, so the keys are no longer placeholders. Each fits "an object with something in front of
it" / "behind it" (two new conditions in `fits/conditions.ts`, fed by `front` / `back` of the selected thing). The key
of an entry that does not fit says why in the handler's own words (D1650): "Front is already in front", "… is already
at the back", and for a viewer "Only editors and owners can group or arrange objects." Objects here… (D1742) comes in
step 5.

**Spec.** `specs/creates/stack-order.feature` is bound: `tests/e2e/specs/test_stack_order.py` drives the six scenarios
of this step; the two file scenarios are `@io:` `packages/claudia-creates-io/tests/test_stack_order_files.py`
(pptx and odp, both ways). The others skip until their steps (5 and later) are built. Two changes to the approved text,
both confirmed by the owner on 2026-12-01:

- *The history entry* reads "Brought an object to the front: 3 → 1 of 3", not "Bring to front: Back, 3 → 1 of 3". A
  command's summary is made from the command alone; to name the object it would have to carry the name as it was, and
  a redaction would then have to take it out. D1741 left the exact words to the first test; it does ask that the
  entry names the object. The owner kept this wording for now (2026-12-01); UX-106 is the divergence.
- *A file from another program* has a triangle over a circle, not a star: a star is none of claudia's three shapes and
  is kept as beyond-claudia content, so it is no object in the stack.

### Assumptions

- Arrange is in creates only in this step; computes and composes get it with the objects list (step 5), where their
  layers are shown too.
- With nothing selected, Arrange's key says the condition's own sentence; the handler names the object only when there
  is one.
- A viewer can still select an object (to look at it, as before); only the key or the menu entry is refused.

### What could not be run

Run: every Python package, the root `tests/` (two failures that are not this step's: the eleven stories the owner's
Taiga sync marked done have no must-not-break test, and `npm audit` reports two new advisories in the web's
dependencies), the web unit tests, the type check, ruff, mypy, vulture and eslint; in Chromium the six scenarios of this
step and the whole `@core` suite (163 passed, 23 expected failures of `@pending` scenarios, 100 skipped for steps not
automated yet, none failed). Not run: Firefox (the `@firefox` tag of the first scenario), the desktop clients (they
show the same web app), PowerPoint and LibreOffice themselves.

The e2e helper `Person.notices()` misses a notice that comes while another is still shown, because the page reuses
the notice's box; the step reads the boxes shown as well (PROC-76). The two root failures are PROC-74 and SEC-32.

## Step 3: several objects at once (E10.34, D1745, D1756)

**Core.** `ObjectModel.arrange_command(ids, "front" | "back")` brings several objects to the front of their stacks or
sends them to the back in the order they lie in among themselves: one `RestackObject` for one, a `Batch` of them for
several ("Brought 2 objects to the front"), `None` where they lie already.

**Server.** Three methods next to their one-object kin, each one command and one history entry: `move_objects(moves)`
(each move checked as a request to `move_object` would be, through the new `MethodTable.bound`; all of them move or
none), `remove_objects(ids)` and `restack_objects(ids, to)`. At most `MAX_SELECTION` (64) objects, as a hold.

**Web.** The selection lives in `SlideActions` (`slide-host.ts`), which creates and computes share for a slide:
`selection: string[]`, and `selected` the one object when exactly one is chosen, both set in one place (`choose`).
`BaseSession.lockObjects` holds them as one hold, one region per holder. On the slide (`SlideCanvas.vue`): Shift and a
press adds an object or takes it out again; a press on an object of the selection drags them all (the box around their
outlines, `turning.ts`' `outlineBox` and `boxAround`, stays on the slide); a frame drawn on the empty slide selects what
lies wholly inside it (`liesWithin`); Delete and the arrows act on all; each selected object shows its frame without
handles. Edit ▸ Select All Objects (Ctrl+A, `edit.select-all-objects`, workbook row 101): while words are being written,
the words. Select all and a frame leave out what a colleague holds and say so. Arrange takes the selection as a block.
What acts on one object is not offered, or says "Select one object for this." (D1756).

**Spec.** `specs/creates/groups.feature` is bound by `tests/e2e/specs/test_groups.py`: five scenarios of several
objects run; "Several objects cannot be scaled or turned until they are a group" waits for Group (its second step), the
group scenarios for step 4 and later. The slide helpers both step files use moved into `tests/e2e/specs/slide_objects.py`.

### Assumptions

- A Shift and a press on a selected object takes it out of the selection (D1756).
- Several objects moved together leave the grid alone; each keeps its own offset from it (D1756).
- A slide in computes gets the same selection, since one canvas draws a slide in both apps (D1473); computes has no
  Select All Objects entry yet.
- Cut and Copy of several objects come with D1751 (step 4); until then they do what they did (pictures only).
- Ctrl+A in the words of a text box selects the words with the browser's own `selectAll`: tried by hand in Chromium
  (a throwaway step file), no scenario checks it.

### What could not be run

Run: every Python package and the root `tests/` (failing only PROC-74 and SEC-32, as before), the web unit tests, the
type check, ruff, mypy, vulture and eslint; in Chromium the five scenarios of this step with the seven of step 2, and
the whole `@core` suite (166 passed, 23 expected failures, 114 skipped, none failed). After merging `main` (E3.13):
181 passed, one failed, "Send to back, and undo": the right press 6 pixels from the corner of the selected "Front" met
its resize handle. The shapes are now pressed 18 pixels in (`slide_objects.INSET`); the two step files then ran three
times, 12 passed each time. Not run: Firefox (the `@firefox`
tag of the Shift-and-press scenario), the desktop clients, a slide in computes with several objects (same canvas, not
driven).

## Step 4, first part: Group and Ungroup (E10.34, D1746 to D1749)

**Core.** `object_groups.py` holds the member's anchor, `GroupAnchor(group, x, y)` (its corner in the group's upright
frame, `holder` the group), and the sums: `outline_box`, `box_around`, and `out_of_group`, which turns a member's
centre about its group's. A group is an object of kind `group` with no style, words or definition; it is the holder of
its members, its stack keyed by its own id (`ObjectModel.key_of`), so every stack is still kept by `ObjectStacks`.
`group_command(ids, group_id, name)` is the one rule (D1747): two or more objects of one holder, the box around their
outlines, the group at the front-most member's place, the members in their order. `ungroup_command(id)` works out where
each member comes to lie on the holder, a turned group's turn added to its own. Both commands carry the states they
set, so undo is exact and a replay does not do the sums again. A member is checked to lie in its group's frame, eight
groups deep at most, and nothing that does not turn may lie in a turned group (`_check_member`); a group with a chart or
a table at any depth does not turn (`stiff_kind`, "A group with a table does not turn."). `RemoveObject` of a group
takes its members (`delete_tree`) and its inverse `AddObject` brings them back (`members`). `selection_of` a member is
the hold of its outermost group (D1749). `all_on(holder)` is what is read and what a view is sent (a group, then its
members); `drawn_on(holder)` is every member as an object of the holder, back to front, which pptx and odp are written
from until groups go into the files (step 8).

**Server.** `group_objects(ids)` (the group gets the first free "Group n") and `ungroup_object(id)`; `slide` sends a
group with its members.

**Web.** A page draws no group: `groups.ts`' `drawnObjects` draws its members where they lie, at their angle there, so
print, thumbnails and the presenter's view need nothing new. A press on a member takes its outermost group
(`data-group`), whose frame is the selection's; a drag or a turn of the group is drawn on its members while it is
tried. Format ▸ Group (Ctrl+Shift+Alt+2) and Ungroup (Ctrl+Shift+Alt+3), also in the object's menu, with two new fit
conditions ("two or more objects", "an object group"). Style ▸ Apply… and Edit… say a group has no style of its own. A
press that does not move on an object of a selection of several now selects that one alone.

**Spec.** In `groups.feature` twelve more scenarios run: Group makes one object…, the group lies where its front-most
member lay, Ungroup, Group only for two or more, a group in a group, Delete on a group, a viewer cannot group, a group
turns as one and back exactly, a group a colleague holds is held whole, and Select all leaves out a held group. The
shapes of the step files now lie an inch lower, so that a group of them can turn without being moved onto the slide.

### Not yet (the rest of step 4)

See step 4, second part, below.

### Assumptions

- A new group does not hold to the grid (`snap` false): its members keep their own places.
- A group's members are drawn with no element for the group itself; a screen reader meets the members, and the
  selected group's frame carries its name. Whether a group should be announced as one is a question for the BITV
  review of step 5 (the objects list).
- Until step 8 an exported pptx or odp holds the members of a group at their places, not the group.

### What could not be run

Run: every Python package and the root `tests/`, the web unit tests, the type check, ruff, mypy, vulture and eslint (the
whole gate green); in Chromium the scenarios of `groups.feature` and `stack-order.feature` (21 passed) and the whole
`@core` suite (187 passed, 23 expected failures, 110 skipped, none failed). Not run: Firefox, the desktop clients,
`web/e2e/objects.cjs` (it gives groups a row that says why it makes none), the documentation build.

## Step 4, second part: inside a group, the refit, scaling, Cut, Copy and Paste (E10.34, D1746, D1751)

**Core.** A group always fits its members (D1746). A member is moved or resized in its group's upright plane
(`member_command`, `turn_member_command`); `_refit` then works out from the innermost group outward the frame each
group around it needs (`object_groups.refitted`: an upright group's corner moves by the box's, a turned one keeps the
centre of the box turned with it, so nothing on the page moves), and the members' places in a refitted group are
shifted with it. `MoveObject`, `ResizeObject` and `RotateObject` carry these `refit` frames, so undo and a replay set
exactly what was set. `ObjectModel.reframe` sets the object and every refitted frame at once, checks them all, and puts
everything back if a check fails. `scale_command(group, x, y, w, h)` scales the members' places and sizes with the
group's frame (`object_groups.scaled`), nested groups too; the words keep their size and the lines their width.
`remove_command(id)` is what Delete does: a member taken away refits its group; when one member would be left, the
group goes and the last member lies on the holder where it was (an Ungroup and the removal, one step).

**Server.** `move_object` and `resize_object` of a member go through `member_command`; `resize_object` of a group
scales it. `remove_object` and `remove_objects` use `remove_command`. `paste_objects(objects, holder)` (D1751) takes
the trees the web copied (`{object, members}`), gives every object a new id and the first free name of its kind
(`thing_names.default_names`, "Group 2", "Shape 3"), and puts them in front of everything in their order, as one step
"Paste".

**Web.** Enter (or a double press) on a selected group goes inside it: the member pressed, else its front one, is
selected, the rest of the slide is veiled, and a bar under the slide says the way in ("Opening ▸ Group 1"); Esc comes
out one group at a time, and a group that goes (ungrouped, undone) is left. A member drawn in its place on the page is
moved, resized and turned in its group's plane (`groups.ts`: `pagePlace`, `intoGroupPlane`, `childIn`). A selected
group shows its handles and is scaled by them. Cut and Copy are offered for every object (the object's menu and Edit),
also for several; the clipboard holds the trees (`ClippedObjects`), and Paste puts them on the slide shown and selects
them.

**Spec.** In `groups.feature` four more scenarios run: Enter goes inside a group (and Esc out), a copied group is
pasted whole with names of its own, and Cut and Copy for a shape, a text box, a picture and a group.

### Assumptions

- A pasted object lies where the copied one lay (on the same slide over it); it is not shifted. *Superseded:* the
  owner chose a shift of one grid step (D1757, step 5).
- Inside a group a press on another member selects it alone; several members inside a group cannot be selected yet
  (the objects list of step 5 is where that may come).
- Several members moved together (the arrow keys on a selection inside a group) are not refitted by the server; a
  selection inside a group is one member until then.

### What could not be run

Run: the whole gate (every Python package, the web unit tests, ruff, mypy, vulture, eslint, the catalogs and menus);
in Chromium the scenarios of `groups.feature` and `stack-order.feature`, and the whole `@core` suite after merging main
(247 passed, 23 expected failures, 109 skipped, none failed; two scenarios of `objects_in_order.feature` first failed
because a new text box now lets go of the keyboard on Esc (UX-104 on main), and their step now selects it by a press); a look at a pasted group and at the bar inside it (screenshots). Not run:
Firefox, the desktop clients, the documentation build.

- "Scaling a group scales the frames and places, not the words or the lines" stays unbound: its Given needs words of
  size 24 in a shape with a line 2 wide, which no step of the slide sets yet; the core tests check the scaling.
- The chart scenarios need a chart on a slide of creates.
- Found on the way: Esc that closes the Name & describe dialog opened on the slide also reaches the slide, which lets go
  of the selection or comes out of a group (UX-112, also on main; the paste scenario works round it).

## After step 4: the paste is shifted (D1757), the chart scenarios leave E10.1, UX-112

The owner's answers of 2026-12-01: a paste is shifted; the chart scenarios stay out of E10.1; UX-111 is logged (as
**UX-112**, since UX-111 was taken on `backlog` meanwhile). `paste_objects` now places what is pasted with
`ObjectModel.paste_anchors`: everything pasted together moves `paste_step` right and down (creates: 50 units, one step of
the grid) as often as one of its corners would lie on an object's corner there, each object kept on the slide
(`kept_in`, `nudge_into`); an app whose holders are not planes keeps the place (`paste_step` 0). The paste scenario checks
the shift. `groups.feature` says why its four chart scenarios stay unbound.

**Assumption:** one grid step (50 units) is the shift; the owner said "shift", not how far.

## Step 5: the Objects here list (E10.33, D1742, D1744)

**Core and server.** `ObjectModel.reorder_command(rows, fixed)` puts the rows of one stack in a new order using only
their own places, so an object not listed keeps its place, and so does one in `fixed`; the others fill the places left
in the order given. It is one `Batch` ("Changed the order of 2 objects") of `RestackObject`s that never moves a fixed
object: every object that changes place goes to the back first, so what stays lies in front in its own order, and each
then goes, front to back, to its place. An exhaustive test runs all 24 orders of four rows with none or one held. The
server's `reorder_objects(ids)` fixes what a colleague holds (`presence.conflicts` on `selection_of`).

**Web.** `lib/objects-list.ts` holds the sums the list shows before anything is sent: what lies at a spot
(`rowsHere`, a group counted once, inside a group its members), the rows with opened groups (`listRows`), a row moved
(`movedRow`) and the whole stack it gives (`reordered`, the server's rule). `ObjectsList.vue` knows nothing of slides:
rows front first between FRONT and BACK, a grip, a glyph of the kind, the name and the kind, a held row with its
holder's colour and no grip, a group row that opens (▸ ▾, → ←), a switch for the whole slide. A drag shows a line where
the row lands and asks the page to draw the order it gives (`preview`); letting go sends one `reorder_objects`, Esc puts
it back and the list stays (`Popover`'s new `keepOnEscape`). A left press on a row selects its object (a member inside
its groups) and closes the list; a right press opens that object's menu over it; Ctrl or Shift and a press, Space and
Shift+↑ ↓ choose rows, whose menu is the menu of several. ↑ ↓ Home End move the focus, which the slide outlines
(`listed-outline`, drawn over what covers it); Alt+↑ ↓ moves the focused row one place, one step each, and a status
message says "Middle, 1 of 3 from the front". In `SlideCanvas.vue` a right press where more than one object lies opens
the list and selects nothing; Shift+F10 or the menu key on a selected object does what a right press at its middle
does; Format ▸ Arrange ▸ Objects here… (Ctrl+Shift+Alt+4, new fit condition "selection: an object") and the object
menu's Arrange open it. The object interaction contract's right press row says so.

**Spec.** In `stack-order.feature` eleven more scenarios run: the list at a right press, a single object's menu, the
picture as large as the slide, dragging a row, Esc while dragging, only the listed objects change places, a row's
outline, a left and a right press on a row, a held row passed, and the list by keyboard. "A right press on a single
object opens its menu" pressed "Front", whose Arrange cannot hold Bring to front (an entry that changes nothing is not
shown, the scenario outline above it): it presses "Middle" now, **to be confirmed by the owner**. Steps that opened an
object's menu by a right press where more objects lie (Send to back in the object's menu, Cut and Copy for a kind) press
where the object lies alone, or the object's row in the list.

### Assumptions

- A row shows a glyph of its object's kind, not a small picture of it (the mock-up draws pictures).
- The list opened by Shift+F10 or Objects here… is for the middle of the selected object's frame as the window shows it.
- Objects here… is offered to editors for one selected object, as the rest of Arrange, so that a viewer's object menu
  stays empty ("You can only look at this document."); a viewer opens the list by a right press or Shift+F10, to look
  and select (rows without grips). **Confirmed by the owner, 2026-12-02.**
- A press on a row that does not move more than 4 px is a press, not a drag.
- Opening a group's row lists all its members, not only those at the spot (they are its stack).

### Not in this step

- The drop on the middle of a row that forms a group, and Take out (step 6); names in the rows (step 7).

### What could not be run

Run: the whole gate (every package, the web unit tests, ruff, mypy, vulture, eslint, the catalogs and menus); in
Chromium the scenarios of `stack-order.feature` (18 passed, 8 skipped: not yet bound or checked in `claudia-creates-io`)
and `groups.feature`; a look at the list with an opened group and a row moved by Alt+↓. Not run: Firefox, the desktop
clients, the documentation build, a screen reader (the tree's roles and the status message are read from the markup
only).

## Step 5, second part: Select next / previous object in all three apps (E10.33, D1740, D1743)

The owner, 2026-12-01: Edit ▸ Select Next / Previous Object goes in all three apps. The workbook had planned both rows
since D1614 (group 4 of Edit, Ctrl+Alt+PageDown / PageUp); they are built now and leave the test's "not built yet".
The manifest's `_edit_menu` holds them for every app, offered where objects are ("document: has objects here", now a
fact in composes and computes too). Next goes toward the back, from the front with nothing selected, and wraps round
(`cycleObject`). **Creates:** `SlideCanvas.stepObject` walks the stack I am in (the slide, or the group gone inside);
Tab and Shift+Tab walk the same way and leave the slide after the last object, so the keyboard is not trapped (BITV
2.1.2). **Composes:** the text's one stack, an object behind the text included, brought into view. **Computes:** the
two keys that had no entry (`view.nextObject`) are these entries now, for the sheet or the slide shown. The status line
of all three says where the selected object lies, "2 of 4 from the front" (`placeSaid`). The Windows menus now show
Home, End, PageUp and PageDown keys (they showed no key for Bring to front either).

**Spec.** In `stack-order.feature` three more scenarios run (Select next object, Tab, computes' Ctrl+Alt+Page Down);
`objects-in-order.feature` (composes) gets one **proposed** scenario, for the owner's review: Select next object walks
the text's objects from the front, and the status line says where.

### Assumptions

- Tab steps through the objects only in creates: in a text and on a sheet Tab is the words' and the cells' key.
- Tab after the back-most object (Shift+Tab before the front-most) lets the keys leave the slide; the object stays
  selected. The menu entries wrap round, as D1740 says.
- The status line shows the place of one selected object only, not of several.

### What could not be run

Run: the whole gate except `npm audit` (the `tar` advisory of 2026-12-01, proposed SEC-34, also on `main`); in Chromium
the stepping scenarios of `stack-order.feature` and the proposed one of `objects-in-order.feature`, and the whole `@core`
suite after merging `main` (251 passed, 23 expected failures, 105 skipped, none failed); a look at the status line of
composes. Not run: Firefox, the desktop clients (the Windows menu's key names are unit-tested), the documentation build.

## Step 6: a drop on a row forms a group, and Take out (E10.34, D1747, D1750)

SEC-34 (`tar`), which the owner asked to log, was logged on `main` meanwhile by the E3.17 session, with the same
finding; nothing was added.

**Core.** One new command, `core.ChangeGroup(id, anchor, rotation, at, refit)`: an object, with what it holds, goes
into another holder (a group, or out to the group's holder) at a place of its stack, and the groups around it get the
frames `refit`, so that every group fits its members; its inverse is another `ChangeGroup`. `ObjectModel.change_group`
does it all or nothing (the object first, then the refit, then the object's own check). On top of it:
`join_command(object, group)` puts an object of a group's holder into the group as its last member where it lies on the
page (`object_groups.into_turned_group`, the inverse of `out_of_group`, so a turned group takes it too, its angle less the
group's); a stiff object (a chart, a table) is refused by a turned group with D1748's words before anything is built.
`take_out_command(member)` lays a member right behind its group where it lies, the group refitted to the rest (`_fitted`,
which `remove_command` uses now too); a group left with one object goes: an Ungroup and a restack of the member behind
the one that stays, one step ("Took an object out of a group, which had one object left and is gone").
`drop_command(dragged, target)` is D1750's "who joins whom": exactly one of the two a group, the other joins it; two
objects or two groups, `group_command` (D1747); an object dropped on a member's row joins that member's group and the two
make a group inside it, one `Batch`. A row dropped on what it lies in, or on what lies in it, is refused.

**Server.** `drop_object(id, on)` answers with the group made (`group`, named "Group n") or the group joined (`joined`);
`take_out_object(id)` answers `gone` when the group went.

**Web.** `ObjectsList.vue`: the top and bottom 8 px of a row are a line, as before; the pointer resting 0.3 s in the rest
of a row that may take the drop forms the group: a row "Group n" (or "Add to Group 1") above the target, the dragged row
docked below it, a dashed frame round the three, and a status message ("Group 1: Head and Body"). The slide outlines both
objects and the group's dotted box (`forming-box`). Leaving the frame cancels; a drop makes it. A member dragged 24 px to
the left of where it was pressed is taken out, the line below its group's rows at the group's indent. Not targets (a line
only): a row a colleague holds, the row the dragged one lies in or that lies in it. With rows chosen, the key of Group
groups them in the list, and the key of Ungroup lets a group row go. `SlideCanvas.vue` sends the drop, says what was made
in the list's status and in a notice with Undo ("Group 1 made from Head and Body"); a join also offers "New group of
both" (an undo and a Group of the two). Notices may now offer actions (`Notice.actions`, buttons in the toast; the toast
is no longer hidden from screen readers as a whole, only its words, which the status line says).

**Spec.** In `groups.feature` seven more scenarios run: a drop on the middle of a row, passing over rows, an object
dropped on a group (and "New group of both"), on a member, a member dragged out (and the group of two that goes), a
row a colleague holds, a group made by keyboard.

### Found on the way

- The status line helper of step 5's second part had a type the web's type check refuses (`placeSaid`'s `t`), which
  the fast gate does not run; fixed here. I ran `nuxt typecheck` this time.

### Assumptions

- The rest is 0.3 s, the edge 8 px, and a member leaves its group when dragged 24 px to the left.
- "New group of both" is an undo of the join and a Group of the two: one entry in the history, as the join was.
- A member is not dropped on a row of another stack (outside its group): only the line answers there; Take out first.
- An object following a layout placeholder is not a target yet: creates has no such objects (D1750's third case).

### What could not be run

Run: the whole gate, green (`main` has fixed SEC-34 meanwhile, merged in); `nuxt typecheck`; in Chromium the whole
`@core` suite after merging `main` (257 passed, 23 expected failures, 102 skipped, 1 failed: "The list by keyboard" read
the list's status by a locator that found the second status message step 6 had added; the list has one status message
again, and `stack-order.feature` and `groups.feature` pass whole); a look at a group forming in the list and at the
notice after the drop. Not run: Firefox, the desktop clients, the documentation build.

## Step 7: the name chip and names in the rows (E10.35, D1752)

**Core and server.** No new name logic: `rename_thing` (D550) does the renaming and refusing. `RenameThing` gains `was`,
the name it had, for the history's words ("Rename Picture 1 → Logo", as the scenario says); written only when set,
not checked, and the undo carries the other name back.

**Web.** `NameField.vue` is the one click zone of D1752: the name as a button ("Rename Picture 1", underlined with a
drawn pencil where pointed at or focused); a click opens a field with the whole name selected; Enter saves, and a name
the server refuses keeps the field open with the entry (the server's sentence says who has the name); Esc cancels; a
click elsewhere saves a name that is fine and otherwise gives the old one back, saying so for an empty one; Tab saves
and asks for the next name; 60 characters at most, a counter from 50. Held by a colleague or for a viewer it is text
(with "Ben holds Picture 1" where pointed at). `SlideCanvas.vue` puts it on a chip above the top-left corner of the
selected object's outline (`name-chip`); `ObjectsList.vue` puts it in each row, where F2 opens it and Tab goes on to the
next row's name. A row is now dragged by its grip, its glyph or its kind, not by its name.

Found on the way and fixed: after a drop that made a group, the list of a spot showed nothing, as it kept the ids of
the rows that went into the group; it now shows the spot as its stack has it (`rowsHere`), and a member taken out stays
a row.

**Spec.** `object-names.feature` is bound, `@draft` taken off: all 13 scenarios pass. The reference scenario said
"selects the picture", while a reference marks what it points at and selects nothing (E5.20, D551): it says "points
at" now, **to be confirmed by the owner**. Its background file has a second slide "Agenda" for the scenario of a taken
name.

### Assumptions

- The chip is on one selected object only, not on several; it sits over the outline's corner of a turned object.
- The bar inside a group (way bar) shows names as text still; D1752 lists it as a click zone too: left for later, as
  it is a status message whose words a screen reader reads.
- Keyboard: Ctrl+Alt+D (Name & describe…) is the way to rename on the slide; Tab on the slide steps through objects
  (D1740), so the chip is reached by the pointer, and in the list by F2.

### What could not be run

Run: the gate, `nuxt typecheck`, and in Chromium the whole `@core` suite after merging `main` and `backlog`
(261 passed, 23 expected failures, 102 skipped, none failed).

Not run: Firefox, the desktop clients (they show the same web app), the documentation build, `@extended` scenarios.


## Step 8: groups and the order in pptx and odp (E10.34, D1755)

**Shared** (`claudia_creates_io/_groups.py`). A reader turns what a file holds into `Placed` trees: an object of the
file, its unturned frame in its holder's upright plane and its turn, a group with its members back to front.
`fitted` fits a group read from a file around its members (D1746; a file need not keep its frame there), and gives
`None` for what the model cannot hold as a group: fewer than two things, more than eight deep, or a member the model
does not show. Such a group stays whole in the file with the loss `group` (owner, 2026-12-02). `insert_placed` puts
a tree into the model through a `Maker` (the body of an object, the name of a group, the ids), the same for both
formats. `reordered` and `holder_now` put the things of a holder of a kept file into the new order: what the model
does not show keeps lying in front of the object it lay in front of, or of what holds that object now.

**pptx** (`_pptx_groups.py`). A group shape is read with the space its members are placed in (`a:chOff`, `a:chExt`),
so a group PowerPoint has resized shows its members resized; written, a group's frame and its members' space are
the same, as PowerPoint writes a group it has just made (python-pptx's own fitting is written over: it fits the
members' unturned frames, not their outlines). `apply_edits_to_pptx` pairs the file's shapes with the baseline's
objects as the reader found them, puts the shape tree into the current order and groups when they changed (a new
group shape, a group taken apart gone), writes where each object lies only when it or what it holds moved, and what it
says only when that changed: **moving an object no longer rewrites its words** (it did, and took the file's own
formatting of the words with it).

**odp.** `draw:g` has no frame and no turn of its own (checked with LibreOffice 24.2: a turned group is written as
its members turned). Read, a group is fitted around its members on the page and stands upright; written, its members
lie where they are drawn (`drawn_on`), and a turned group is the loss `group-turn` ("Turned groups" in the Export
dialog, translated). `apply_edits_to_odp` keeps its splicing (D401): a slide whose order or groups changed is patched
on a copy of its page (`_PagePart`, the page's bytes in an element that declares what `content.xml` declares), first
in place as any slide, then its drawn things are put in their new order and groups as the file writes them, and the
page goes in place of the old one; every other page is byte for byte the original's. `XmlPart` gains `markup` and
`tags` for that.

**Spec.** The office-file scenarios of `groups.feature` are bound to `test_groups_files.py` (`@io`) and changed by the
owner's answers of 2026-12-02, **to be confirmed**: the odp round trip says the turn is lost and the group comes back
upright; the group from another program holds a circle and a triangle (a star is no shape of the model's, so its
group would stay in the file); the scenario of a turned group with a chart became "a group with something the model
does not show stays whole in the file"; two new scenarios say that the order and the groups are written into an
imported file. D1755 says the same now. The catalogue document `odp-groups-notes-transitions` reads its group as a
group. CODE-135 is fixed: no line says groups come later any more.

### Assumptions

- A group's description is written to pptx (`descr`, as for any shape) and not to odp, as for a text box or a shape.
- A group in a file with only one thing in it stays whole in the file (the model's groups hold two or more).
- In a kept file, a new group shape is called what the group is called, with the next free shape id of the slide.
- A text box written to pptx and opened in LibreOffice is fitted to its words by LibreOffice (its height and width
  change): that is how LibreOffice reads every text box python-pptx writes, not a matter of groups.

### What could not be run

Run: the `@io` tests, and by hand through LibreOffice 24.2 here: a deck of claudia's with nested and turned groups
written as pptx and as odp and converted to the other format, and a kept pptx and a kept odp with a group made,
converted: LibreOffice reads every group as a group, and a turned group of shapes to the unit where claudia drew it.

After merging `main` (E10.31, E10.32: turned objects through the office files), the readers and the patches of this
step take main's turn and flip handling: a shape's turning angle is read once (D1721), a flip is not read (D1722), a
kept pptx or odp writes only what the person changed of an object's frame (D1720), and the group shapes a patch
rewrites keep their members' flips. The round trips through LibreOffice were run again after the merge.

Not run: PowerPoint (not here).

## Code review of steps 1 to 7 (2026-12-02)

Two reviews, one against the coding standards and one against the specs, at `c778231e`. The owner chose to fix the
three bugs and everything of the standards' review after step 8.

**Fixed.**
- UX-116 (a screen reader read a slide's objects back to front), CODE-152 (undoing a move in the stack after a
  colleague's change), CODE-153 (`move_objects` did not refit groups); UX-117, found on the way (a paste of copied
  objects needed the clipboard's permission). Each with a test that failed first; see `bugtracker-fixed.md`.
- The cycle between `objects.py` and `object_commands.py` (coding standards §3): the parts of the object layer are in
  `object_parts.py`, which both are built on; `objects.py` went from 1944 to about 1600 lines.
- No flag arguments: `member_command` and `member_resize_command`; `_move_command` and `_resize_command`; the menus
  take the entries an app arranges with (`ARRANGING`) instead of `arrange: bool`.
- Named tuples for the bare `(id, anchor, …)` tuples: `Refit`, `MemberPlace`.
- What existed twice exists once: the forget sequence of the model, the refit entries, the turn maths (core and
  `groups.ts`), the no-step answer of the server, `ARRANGE_TO`, the kind labels (`thingKindLabel`), the one-object words
  (`oneObjectOnly`), Arrange (always `restack_objects`), the name of a forming group (the server's `free_name`),
  `placeIn` and `placeSaid`, `nameable` and `movable`, Take out's notice.
- The depth limit is said from `MAX_GROUP_DEPTH`; `can_turn_object` (only a test used it) is gone; `object_groups`
  lists what it offers; no `as never` casts in `SlideCanvas.vue`; the menu facts use the cached count.

**Not changed, and why.**
- The six one-line methods of `session.ts` and `slide-session.ts` are the `SlideHost` seam: the canvas talks to one
  interface for the slides of creates and of computes, as it does for `select`, `move` and `resize`.
- `reordered` in `objects-list.ts` mirrors `reorder_command` to show the order while a row is dragged, before anything
  is sent; it is one copy, in the shared library every client uses (coding standards §3 asks for that).
- Plural forms: counts are said as "{count} objects"; the web app has no plural support at all, so this needs a
  decision on how plurals are written (proposed for the backlog, not built here).
- `SlideCanvas.vue` is still long (about 1300 lines): the Objects here list could become a composable of its own;
  proposed for the backlog.

### What could not be run (step 8 and the review, after merging `main` and `backlog`)

Run: the gate, `nuxt typecheck`, the whole `@core` suite in Chromium (290 passed, 23 expected failures, 106 skipped,
none failed), the LibreOffice round trips of step 8. Not run: Firefox (UX-117 is a browser that does not let a page read
the clipboard), PowerPoint, the desktop clients (they show the same web app), the documentation build, `@extended`.

## The owner's answers on the spec changes (2026-12-02)

- D1756 (Shift+press takes an object out of the selection; an entry that acts on one object says "Select one object
  for this." while several are selected): **yes**.
- `groups.feature`, a turned group through odp comes back upright and the export says so: **yes**.
- `groups.feature`, the group from another program holds a circle and a triangle (no star): **yes**, as long as tests
  prove that a star survives where it cannot be part of a group. `test_groups_files.py` now proves it for pptx and odp:
  a star on its own and a group of a circle and a star come back as the file wrote them, behind the others, after an
  edit is written onto the file, once in place (a move) and once with the page rebuilt (a group made).
- The other spec changes (a group with what the model does not show, the order and the groups written into a kept file,
  "points at", "Middle", the composes scenario) were not gone through before the owner accepted the branch
  (2026-12-03); they stay as written, to be gone through.

