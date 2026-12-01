# E10.1, the missing parts: stack order and groups of objects in creates

Written 2026-11-30, the day it was asked for. **Status: mock-ups for review. Nothing is decided, nothing is coded, no decision
ids are used.** The three sheets are in `notes/mockups/`:

| Sheet | Shows |
|---|---|
| `creates-order-1-arrange.svg` | Arrange in the object menu and in Format; one step of the stack; reaching a covered object by keyboard |
| `creates-group-1-select-group-inside.svg` | several objects at once, Group, working inside a group, groups in groups, Ungroup |
| `creates-group-2-held-refused-other-apps.svg` | a group held by someone else, what is refused, computes and composes, the workbook rows, files and the ai |
| `creates-list-1-right-press-drag.svg` | **second round, the owner's idea:** a right press where three or more objects lie opens a list of them; drag rows to restack; row menus; groups as rows |
| `creates-group-3-hover-suggestion.svg` | **fourth round (replaces the third):** in the objects list, drag a row: between rows a line shows a move; over the middle of a row the group forms in the list, and a drop makes it at once, with a notice and Undo; drag left out of a group to take it out; the cases and rules |
| `creates-names-1-edit-the-name.svg` | **third round:** every shown name (chip on the frame, list row, crumb, a group just made) is clickable and opens a field; rules and refusals as E1.13 |
| `creates-list-2-keyboard-held-names-other-apps.svg` | the same list by keyboard, with an object held by someone else, in Tools ▸ Names…, in computes and composes; the Arrange menu that remains; the contracts that change |

## Second round, 2026-11-30: the list replaces the stepping commands

> "What you've mocked is basically the same that libreoffice and powerpoint operate today (especially the send-one-back etc.).
> This sucks bad. If a user right-clicks on a spot where n > 2 objects or groups of objects are located under, a menu similar
> to the one shown on panel D opens instead of the usual context menu for the object at the top of the stack. It lists in
> z-order all objects and groups, and the user can move these items up and down the z order by dragging them in order within
> the dialog. If she clicks on one of them right, the usual context menu for that object or group opens."

**Where this leaves the first round:** Bring forward and Send backward, and sheet 1's panel C (one step passes the next
overlapping object) with its open point 1, fall away. Bring to front and Send to back stay as one-press commands; a new entry
**Objects here…** opens the list from the menu. The group sheets stay as drawn, except that Arrange in their menus now reads
Bring to front · Send to back · Objects here…. Everything below is a proposal; nothing is decided or coded.

What the two new sheets add (recommendations in the open points on the sheets):

| Topic | Proposal |
|---|---|
| Opens when | **more than one** object or group lies under the pointer (answered), a group counting once; one: that object's menu; none: the slide's menu |
| Background | no exception (answered): a picture that fills the slide counts like any object |
| Selection | the right press selects nothing; an earlier selection and its hold stay |
| Rows | front first, FRONT and BACK marked; grip, small picture, name, kind; a hovered or focused row is outlined on the slide, also when covered |
| Drag | reorders only (a drop on the middle of a row groups, fourth round); live preview on the slide, one command and one history line on release (D82), Esc puts back; reuses only the places of the rows shown, so an object that does not lie here keeps its place |
| Row menu | a right press on a row opens that object's usual menu (D1225); Ctrl+click or Shift+click chooses several rows, then the menu of several (Group…): the one way to group objects that lie over each other |
| Groups | a group is a row that opens; members move only within it; a drop between rows never changes who is a member (a drop on a row's middle, Group and Ungroup do) |
| Held | a row held by someone else can be passed, not moved: no grip, the holder's dot, a notice |
| Keyboard | Shift+F10 / menu key opens the list for the middle of the selected object; Format ▸ Arrange ▸ Objects here… always does (key Ctrl+Shift+Alt+4, a placeholder); ↑ ↓, Alt+↑ Alt+↓, Enter, Space, → ←, Home End, Esc |
| Names panel | the same list component shows the whole slide in Tools ▸ Names…; front first there too, which changes today's order if it is back first (not checked) |
| Other apps | computes and composes use the same list; only floating objects are rows, text and cells never are; in composes the info column shows the wrap, so an object behind the text can be taken without Ctrl |
| Contracts | the object interaction contract's row *Right press on an object* and D1222's *to reach what is under it, move the object* need a new decision each; D1063 stays for the old gesture |

**BITV:** every drag has a keyboard twin (Alt+↑ / Alt+↓), the new place is announced, focus ring, drop line and outlines are the iris
#5b4bc4 (5.9:1 on white); anna's dot is 4.2:1. WCAG 2.2's 2.5.7 (dragging needs a single-pointer alternative) is not part of the
standard BITV follows as far as I know; Bring to front / Send to back are the one-click alternative anyway. No divergence.

**Not checked:** how creates hit-tests today (the sheets assume as for a left press), whether the Names tree exists in the form drawn,
and the key-clash check for Ctrl+Shift+Alt+4. **Assumptions for the patch notes:** the 90 % rule; the right press keeps the earlier
selection; a held object may be passed; the keyboard list is for the middle of the selected object.

New decisions to write in the proposed range D1740–D1759 (still not reserved): the list and its count rule · background-sized
objects · what a drop may do and holds · front first · keyboard · the two contract changes · computes and composes.

## Third round, 2026-11-30: your answers, the hover offer, names you can click

Answers to the questions after round two: **(1)** the list opens for **more than one** object or group (n > 1), not three; **(2)** no
exception for background-sized objects; **(3)** a right press selects nothing; **(4)** Ctrl+click to choose rows is good, and groups should
also be formed and dissolved by a **hover**, which turned out to mean: in the objects list, drag a row over another row and hold; **(5)** front first or
back first: decided on 2026-12-01, front first; **(6)** keys: no worry. Sheets 4 and 5 are updated for 1 to 3 and 6.
New idea at the end: all objects have names, and a click on a name could open a field.

**Correction, same day:** I first drew the hover on the slide's objects. You meant the **objects list** (the popover of sheet 4): select a
row and drag it; between rows it reorders, held over another row it opens a grouping offer. The sheet is redrawn that way and my first
drawing is replaced; the slide itself keeps plain moves (nothing waits there).

*Superseded by the fourth round below.* `creates-group-3-hover-suggestion` (ring-and-offer version): rows do not shuffle during a drag; a line shows where a drop lands (top and bottom quarter of a row),
the middle half of a row is a target that lights up; the pointer resting there fills a ring (about 2 s, my number; 6 px tolerance), then
the offer opens beside the row with the name the group would get, while the slide outlines both objects and the group's dotted box. The
offer waits until answered (no time-out). **A drop alone never changes membership; only the offer's button does.** Cases: object on object
→ new group; object on a group's row (or a group on an object) → Add to it, or New group of both; group on group → group of both; an object
on a member's row → a group inside that group. Inside a group the drop line is indented (reorder only); a member dragged left, below its
group (as in an outline) and held → Take out, and a group of two dissolves (no group of one). Not offered: a row held by someone else, a
placeholder-bound object, nesting deeper than 8. Another way without a pointer (BITV 2.1.1): choose rows (Shift+↑↓, Space, Ctrl+click),
then Group; Alt+↑↓ reorders; Ungroup. Ctrl+click on rows is now only that fallback (open point 6). Can be switched off, place open.

`creates-names-1-edit-the-name`: names are the things of **E1.13** (one name space per document, cleaned and case-folded, 1 to 60 characters,
`RenameThing` with an exact inverse, a refusal that says who has the name; that the dialog then stays open with her entry is an open point of
E1.13 itself, which this sheet relies on). New: a **name chip** on the selected object's frame (top-left; today only my group mock draws one);
the name text is the click zone in the chip, in a list row, in the group's crumb and in the row of a group just made; a pencil and an underline show it. Enter
saves, Esc cancels, a click elsewhere saves if the name is fine; Tab goes to the next row's name in a list. **F2 renames in lists only: on a
selected object F2 stays Edit text (D561)**; its keyboard route is Ctrl+Alt+D (D1317). A held object cannot be renamed. # references follow a rename
(E5.20 stores the thing, not the text). Slide, sheet and chart tabs keep double-click and F2.

**Assumptions for the patch notes:** 2 s and 6 px; the zones of a row; the offer stays until answered; Group answers are one history line separate from the move;
the refusal wording; the name chip as a new element (kept by you); "Take out" dissolves a group of two. **Not checked:** the code of drag, hit testing and
the Names panel; the key clashes; what E1.13's field in the object's properties looks like today.

## Fourth round, 2026-11-30: no offer, the list shows the group forming

You asked why a drop alone should not group, and said the difference is what you *see*: a reorder shows a dashed line between two entries, a
grouping shows the group forming. I had no good reason against it: the ring, the 2 s wait and the offer were a consent step that Undo does
better. `creates-group-3-hover-suggestion` is redrawn:

- **A line is a move.** Between two rows (the top and bottom 8 px of a row) the line shows where the row lands; a drop reorders.
- **A forming group is a group.** With the pointer in the rest of a row, the list shows the result of a drop: a dashed frame around the target
  and the dragged row docked in, a new row "Group 1", a label at the pointer ("Group with Arrow 2"); the slide shows both objects outlined and
  the group's dotted box. A drop makes it at once.
- **The one wait is short:** the preview forms after the pointer rests about 0.3 s in the zone, so that passing over rows does not make the list
  jump (the frame would push the rows under the pointer). Once formed, the whole frame is the target; leaving it cancels. Lines answer at once.
- **After the drop:** one history line (D82) and a notice with Undo (Ctrl+Z): "Group 1 made from Circle 1 and Arrow 2". The new group is named
  "Group n", the first free number in the document's name space (E1.13); its name in the list row is clickable at once (sheet 7).
- **Who joins whom:** if exactly one of the two is a group, the other joins it ("Add to Group 1"; the notice also offers "New group of both");
  two objects or two groups make a new group; an object on a member's row makes a group inside that group. Dragged left, below its group, a
  member leaves ("Take out of Group 1"); a group of two dissolves (no group of one), and the notice says so.
- **One rule for the Group command and for a drop (decided 2026-12-01):** the group lies where its front-most member lay; an object that lay
  between the members ends up behind it; members keep their order (an object dropped from the back side becomes the last member). The slide
  preview is the safeguard (sheet 6, panel B4).
- **Not targets:** a row held by someone else, an object that follows a layout placeholder, groups 8 levels deep: all line zone.
- **Without a pointer (BITV 2.1.1):** choose rows (Shift+↑↓, Space, Ctrl+click), then Group (Ctrl+Shift+Alt+2) or Ungroup; Alt+↑↓ reorders.
  What is forming and what was made is announced (4.1.3). The notice is a status message, not a dialog; it leaves by itself after about 6 s.
- **Gone with the offer:** the 2 s ring, 6 px tolerance, "answer or Esc", the switch-off (nothing waits any more), the offer's name field.
  Sheets 4 and 7 are updated accordingly (sheet 7's panel C now shows the name field in the new group's row).

**Assumptions for the patch notes (fourth round):** 0.3 s settling time; 8 px line zones in a 38 px row; the 6 s notice; "Group n" naming;
one history line for a drop. **Not
checked:** the code of drag and hit testing; whether the list can re-lay-out its rows during a drag.

## Answers of 2026-12-01

- **Backlog:** E10.33 Stack order of objects, E10.34 Groups in creates and E10.35 Edit the names of objects are added (on `backlog` and on the
  feature branch); E10.1's, E10.6's, E10.13's and E1.13's "not done" lines point at them.
- **Range and branch approved:** D1740–D1759 and `e10-1-order-and-groups`, reserved in `ranges.md` (on `main` and on the branch).
- **CODE-129:** to be fixed at the end of this work, not logged. The ID was taken meanwhile by the rotation work (CODE-129 to CODE-134 on
  `backlog`); the next free one is **CODE-135** (checked on every branch). It is the stale "templates, layouts and groups come later (E10.4)" in
  `claudia_creates/__init__.py` and `model.py`; E10.34 names it.
- **Alignment is not part of this work:** only stack order and grouping. The alignment mock-ups of 2026-11-16 stay a separate request.
- **Cut and Copy work for any object,** shapes and text boxes included (settles the contradiction between the menus workbook's "images only"
  and E10.13): E10.34 changes the workbook's rows for one object, several and a group when it is built. The workbook is not changed now.
- **Front first in everything that shows or steps through the stack** (decided after the pros and cons: a click's object is row 1, up means toward the
  viewer, the layout's objects lie at the bottom, as in other design tools; and the owner does not want Tab and Select next on a different model from
  the list): the objects list, the Names panel, Tab, Select next / previous object (next = toward the back; the first press with nothing selected takes
  the front-most), the status line ("2 of 4 from the front") and the history's places ("3 → 1 of 4"). ~~The model keeps back to front underneath.~~ *Corrected in the first review of the architecture (2026-12-01): the model is front first too.* Mock-ups
  redrawn accordingly (sheets 1, 2, 4, 5, 7). Checked in the code: `cycleObject` (`web/app/lib/descriptions.ts`) steps through the ids it is given, so
  only its callers change; today it is called by `SheetGrid.stepObject` in computes, in model order, so computes' Ctrl+Alt+PgDn changes direction with
  this work (E10.33 says so); creates has no Select next yet. The contract row for Tab / Select next in `object-interaction-contract.md` and the
  menus workbook's description are updated when it is built. Not changed, proposed: the text order of search results and of what the AI reads
  (`search.py`, `object_texts.py`: objects back to front), which is reading order, not the stack (your call).
- ~~**No flip for search and the AI:** the text order of search results and of what the AI reads stays back to front.~~ *Changed in the first review of the architecture (2026-12-01): they go front first too, and so does what a screen reader reads.*
- **A group turns only if every member can turn** (approved 2026-12-01, after your point that charts cannot be rotated): a chart and a table do not turn
  (D1021, D1224), so a group that holds one, at any depth, has no turn handle; Rotate and Rotate by… are not offered (D1600); the turn key says
  "A group with a chart does not turn." (a table: "…with a table…"); the server refuses the same. A turned group cannot take a chart or a table: the
  drop is refused with the notice "A turned group cannot hold a chart." (my wording; turn it upright first). Grouping a chart with a turned object is
  allowed, the group starts upright; the handle returns when the chart leaves. Drawn in sheet 3, panel F. **Left open for the architecture step:** how
  the group's angle relates to its members' angles (a stored angle on the group that members follow, or a turn applied to each member's frame); the
  rule above holds either way.
- **Glossary, approved 2026-12-01 and written to `glossary.md`:** Object stack (new), Object group (new), Object (edited: now lists object group),
  Turning angle (edited: "…and neither has an object group that holds one"). "Member" is not a separate term; Holder, Thing and Object layer are
  unchanged; menu words stay Group and Ungroup.

## The ask and the owner's answers (first round)

> "I'd like to mock the missing parts of E10.1 - the z-order edits and grouping of objects in creates."

E10.1 (`e10.1-slide-model.md`) lists as not done: groups, z-order commands (only the order an object is added in exists) and
moving a slide. Three questions settled the shape of the mock-ups (2026-11-30):

1. **Apps:** creates in full, plus one adaptation panel for computes and composes (sheet 3, C).
2. **Where:** `Format ▸ Arrange ▸ …`, `Format ▸ Group`, `Format ▸ Ungroup`, repeated in the object context menu.
3. **Groups:** on one slide, nesting allowed, a group is a named object in the stack. Across slides and linking stay with the
   alignment work (`ObjectLink`, `text-structure-across-apps.md` §4).

## What exists today (found by reading the code, not by running it)

- `claudia_core.objects.ObjectModel` keeps `_stack: holder → ids, bottom first`; `insert_object(at=…)` and `delete_object`
  return and use a stacking place. **There is no command that moves an object within the stack.** Groups do not exist
  (`claudia_creates/model.py` says so).
- Creates selects **one** object (`state.selected` in `SlideCanvas.vue`). Multiple selection is open in E10.13 together with
  "a group lock" and "reordering in the stack"; E10.6 lists "groups" as not done; the turning mock-ups left "several objects
  at once" open because there were no groups. The same open item lives in four stories.
- `claudia-menus.xlsx` has no Arrange, Group, Ungroup or Select all rows. The object context menu is Name & describe… ·
  Reference in chat · Edit text · Style… · Rotate by… · Cut · Copy · Release from grid · Delete.
- The pptx and odp readers drop a group and report it as a loss (code `group`).
- D1222: text and cells are always at the bottom of the stack; D82: selecting holds an object; D1600–D1606: menus show what fits.

## The design in one table

| Topic | What the mock-ups propose |
|---|---|
| Stack | One list per slide, back to front; the layout's objects lie beneath it and are not part of it |
| Four commands | Bring to front · Bring forward · Send backward · Send to back; one step passes the next object that **overlaps** it, so a press always shows |
| Reaching a covered object | Select next / previous object walks the stack; the frame is drawn over what covers it; the status line says "n of total from the back" |
| Several objects | Marquee (wholly inside), Shift+click, Ctrl+A / Edit ▸ Select all objects; move, delete, arrange, group; no scale or turn handles |
| Group | An object: frame, handles, turn handle, generated renameable name, `#` in chat, one hold, one history line; takes the place of its topmost member |
| Inside a group | Enter or double click goes in; the rest is veiled; a bar names the way; Esc leaves one level |
| Nesting | Allowed to 8 levels; Ungroup lets one level go and the members keep names and places |
| Holds | A held group is held whole; members cannot be pressed; marquee and Ctrl+A leave a held group out and say so |
| Menus | Rows in Format and in the object menu; entries that do not fit are not shown (D1600); a key of a hidden entry says why (D1604) |
| Other apps | Same entries and keys; the anchor of a group is the anchor of one object (cell, or paragraph and character); composes: the wrap belongs to the group |

## Open points, with a recommendation each

Sheet 1: **1** one step = past the next *overlapping* object (recommended) or one place in the list; **2** stack order is not part
of a layout and never triggers the E10.5 strip (recommended); **3** no mouse gesture for a covered object now, D1222 stays;
**4** hidden, not greyed (D1606's trial default).
Sheet 2: **1** marquee takes what lies wholly inside; **2** several objects cannot be scaled or turned, group first (this also
answers "rotating several objects at once" of the turning mock-ups); **3** a click on a member selects the group, Enter or
double click goes in; **4** scaling a group scales frames and places, not text sizes or line weights; **5** nesting limit 8;
**6** Delete on a group removes its members, Ungroup first to keep them; **7** an object that follows a layout placeholder
cannot be grouped.
Sheet 3: **1** the menu rows go in for all three apps now, creates is built first; **2** Ctrl+A keeps its meaning in composes
and computes; **3** groups are allowed on a layout, except placeholders (a logo made of three shapes).

## Decisions to write (once the screens are agreed; ids from the range the owner hands out)

The proposals above become one decision each, in this order: stack and the four commands · what one step means · several objects
and their selection · the group as an object (name, place, hold, history) · inside a group and nesting · Delete, copy and paste
of a group · placeholders and layouts · the menu rows and keys · the other two apps · pptx and odp groups. Suggested range
**D1740–D1759** (free in `ranges.md` as of `backlog` 9e4241e; D1700–D1739 are the rotation work's), branch **`e10-1-order-and-groups`**. Neither is reserved yet: coding does not start until you say so.

## Glossary terms (approved by the owner 2026-12-01, written to `glossary.md`)

**Object stack**: The objects of an object layer, or of an object group, in the order in which they lie over one another, front first. The text of a page and the cells of a sheet lie beneath it. _avoid_: z-order, layers, depth

**Object group**: Two or more objects put together so that they move, scale, are held and are copied as one. It is itself an object, and so a thing, with a name of its own. Its objects are its members, which keep their own names and their own stack inside it; it can be a member of another group. _avoid_: container (an object kind of its own), bundle, set

**Object** (edited) now reads "A text box, shape, image, chart, container, table or object group …"; **Turning angle** (edited) adds "and neither has an object group that holds one". Where this note says "stack" or "group" it means these two terms.

## Keys and the menus workbook

Keys are proposals and are not in the workbook yet; its key-clash column has not been run on them. Page keys step, Home and End
go all the way (the family of Select next / previous object, Ctrl+Alt+PgDn / PgUp); brackets are avoided because they need AltGr on
German keyboards; Ctrl+Shift+Alt+2 and +3 for Group and Ungroup because the letters ran out (D1617). Three new "Fits when"
conditions: *an object with something above it*, *an object with something below it*, *two or more objects*, plus *a group*.
New rows: see sheet 3, D. The workbook is not changed.

## BITV

No divergence is built in. Everything a mouse does has a key and a menu entry (Select all objects, Add next object to selection,
Select next / previous object, Arrange, Group, Ungroup); where the person is inside a group is said in words (bar, status line), not
by the veil alone. Found in my own first draft and fixed: the dotted outline of members and the group boundary were drawn in the
palette's light iris (2.2:1 on white), under the 3:1 of 1.4.11; they now use `#7a6cd0` (4.3:1 on white, 3.5:1 on the picture's mist).
**Not checked:** the colour of anna's outline against every possible slide (D82's rose is 4.2:1 on white).

## Backlog

Added 2026-12-01: **E10.33 Stack order of objects** (Arrange, the objects list, history, files order), **E10.34 Groups in creates**
(multiple selection, group lock, Group/Ungroup, the drop in the list, inside a group, copy and paste for any object, pptx and odp
groups) and **E10.35 Edit the names of objects** (the name chip, names in the list), with E10.1's "Not done" line, E10.13's
multiple-selection / group-lock / reordering item and E10.6's "groups" pointing to them. The computes and composes parts would be two later stories once you say yes to sheet 3, open point 1.

## Bugs found while reading (size 1 huge – 3 small): fix or log?

| ID (proposed) | Size | What |
|---|---|---|
| CODE-135 (was CODE-129, taken by the rotation work; fix at the end of this work) | 3 | `claudia_creates/__init__.py:18` and `model.py:12` say "templates, layouts and groups come later (E10.4)"; E10.4 is templates and layouts, groups were E10.1's and are not in any story that names them |
| (no ID: not a bug) | – | The alignment mock-ups you asked for on 2026-11-16 (align, distribute, linked objects across slides) are not in the repo: no mock, no story; `ObjectLink` is only a line in `text-structure-across-apps.md`. Do you want them as the next round? |

The next ID is the highest of its category in both files **and on every branch**, plus one; I checked `backlog` (9e4241e, which already has CODE-128) and `main` only.

## Assumptions made in the mock-ups (for the patch notes)

Grid lines and the History panel look as in the turning mock-ups; a group has no Style… (it has no style of its own); Cut and Copy
stay "images only" as the menus workbook says (To decide 13) (so they are not in the menus of a group or of several objects, although E10.13 notes that copy and
cut of a selection are built: this contradiction is yours to settle); "place 2 → 4 of 4" in the history is my wording, not an
existing history format; a viewer gets "Only editors and owners can group or arrange objects." in the words of D1615.

## What could not be run

Nothing was run in a browser; the sheets are drawings. I did not check them in Firefox, did not run the menus test or the key-clash
check, did not read the object-menu code, and did not check how E10.5's strip and a placeholder's
bound copy would treat stack order (open point 2 is a recommendation, not a finding).

## Next steps in the process

Review the three sheets. When the screens are agreed: class diagrams for where the commands, the group and the selection go
(`claudia_core.objects`, the creates model, the web layer), Gherkin scenarios tagged `@core` and `@extended` in
`specs/objects/` and `specs/creates/`, the branch and the id range pushed to `ranges.md`. Then coding.
