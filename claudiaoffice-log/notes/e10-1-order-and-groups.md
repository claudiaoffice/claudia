# E10.1, the missing parts: stack order and groups of objects in creates

Written 2026-11-30, the day it was asked for. **Status: mock-ups for review. Nothing is decided, nothing is coded, no decision
ids are used.** The three sheets are in `notes/mockups/`:

| Sheet | Shows |
|---|---|
| `creates-order-1-arrange.svg` | Arrange in the object menu and in Format; one step of the stack; reaching a covered object by keyboard |
| `creates-group-1-select-group-inside.svg` | several objects at once, Group, working inside a group, groups in groups, Ungroup |
| `creates-group-2-held-refused-other-apps.svg` | a group held by someone else, what is refused, computes and composes, the workbook rows, files and the ai |

## The ask and the owner's answers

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

## Proposed glossary terms (not written; each needs your approval)

**Stack**: The order in which the objects of a slide lie over one another, from back to front; text and cells always lie beneath it. _avoid_: z-order, layers, depth

**Group**: An object that holds other objects, its members, so that they move, turn, scale and are held as one; it has a name like any object and can itself be a member of a group. _avoid_: container (a container is already a LaTeX, Mermaid or Typst object), bundle

**Member**: An object that belongs to a group. _avoid_: child, item

"Selection" is not proposed: the glossary has no entry for it today and a person already says "selected".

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

Proposed, not added: **E10.33 Stack order: Arrange** (commands, menu rows, history, Select next, files order) and **E10.34 Several
objects and groups in creates** (multiple selection, group lock, Group/Ungroup, inside a group, copy and paste, pptx and odp
groups), with E10.1's "Not done" line, E10.13's multiple-selection / group-lock / reordering item and E10.6's "groups" pointing
to them. The computes and composes parts would be two later stories once you say yes to sheet 3, open point 1.

## Bugs found while reading (size 1 huge – 3 small): fix or log?

| ID (proposed) | Size | What |
|---|---|---|
| CODE-129 | 3 | `claudia_creates/__init__.py:18` and `model.py:12` say "templates, layouts and groups come later (E10.4)"; E10.4 is templates and layouts, groups were E10.1's and are not in any story that names them |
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
