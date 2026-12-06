# Aligning and linking objects in creates — handover

Discussion and mock-ups of 2026-11-16, filed here on 2026-12-06 on branch `slide-alignment`.

**Status: mock-ups for review. Nothing is decided, nothing is coded, no decision ids are used.** The owner has not yet
answered the questions at the end, and no backlog story exists yet. Whoever picks this up next should start with the
process step "grill" (goals and context), then a story in the backlog, then architecture.

## Read this first: what main has gained since 2026-11-16

These mock-ups were drawn before `e10-1-order-and-groups.md` (2026-11-30), which mocks **multi-selection, groups, stack
order and Format ▸ Arrange** for creates in more depth and with the owner's own ideas (the objects list on a right press,
grouping by dragging in that list). Where the two overlap, **that note wins** and this one should be fitted to it:

* **Groups**: panel C of sheet 2 and "Group (Ctrl+G)" in sheet 1's menu are superseded by the E10.1 group sheets.
* **Selecting several objects** (question 3 below) is covered there: marquee, Shift+click, Ctrl+A.
* **Format ▸ Arrange** exists there as a menu for stack order (Bring to front, Send to back, Objects here…). The
  align, distribute, size and link entries proposed here would join that same menu, not make a second one.
* **Keys** are now kept centrally in `notes/claudia-menus.xlsx`. The keys proposed below were checked on 2026-11-16
  against `notes/keyboard-shortcuts.md` and must be checked again there.
* **Decision range**: D640–D659, suggested in the chat, has since been handed out to another branch. A new block has
  to be agreed (`decision-log/ranges.md`).

What is new here and not in E10.1: the arrange bar with its anchor and preview, gaps as numbers, guides from other
slides, **links** (across slides and on one slide), the ghost of the previous slide, Line Up Across Slides…, and the
import's offer of links.

## The ask

> We need a well designed way for users to align objects on a slide in creates, both within a slide as well as across
> slides. One idea I have is linked objects across slides: e.g. page number textboxes are linked across slides and
> their boxes move together. […] Users should be able to link any set of objects, grouping on a slide as well as
> across slides. We also need the classic alignment options of PowerPoint. Please also have a look at Efficient
> Elements for PowerPoint, how they do alignment.

## What Claude proposed in the chat, in short

Classic PowerPoint alignment, made visible and previewable (sheet 1); links as named sets of objects that share chosen
properties, so the page number moved on one slide moves on all (sheet 2); and tools to see and fix alignment across
slides (sheet 3). The owner's reply was to file it here; no feedback on the content yet.

## What Efficient Elements does (from its handbook)

* **A master object**: the object selected *last* is the reference for most position and size tools; with one object
  selected, Align uses the slide edge.
* **Position**: Align (to the master's edges), Distribute horizontally/vertically (outer objects stay), **Swap** two
  objects (by a chosen corner or edge, optionally swapping the stacking order too), **Dock** (move until touching the
  master), **Stack** (touching, in selection order), Golden Canon (bottom margin twice the top).
* **Size**: same width/height/both as the master, **Stretch** to the master's far edge, **Fill** the gap up to the
  master, Magic Resizer (absolute or relative sizes).
* Everything sits in one task pane with personal shortcuts. Not in the handbook: alignment to slide margins or
  guides, a fixed-gap distribute, arranging in rows and columns.

What we take: the reference object, Swap, Dock/Stack, Fill, same size. What we add: the reference is *shown* (a pin,
not a hidden rule); results are previewed before anything moves; gaps are numbers on the slide; alignment can be kept
(a link); and everything works across slides.

## The screens

| File | Panels |
|---|---|
| `mockups/creates-arrange-on-a-slide.svg` (`.png`) | **A** the arrange bar above a selection, with the anchor pin and a hover preview. **B** relative to what: anchor, selection, slide, content area (layout margins), grid. **C** gaps as numbers to drag or type. **D** guides while dragging, including the same thing on other slides. **E** Format ▸ Arrange with keys. |
| `mockups/creates-linked-objects.svg` (`.png`) | **A** a linked page number moved on slide 4 moves on slides 2–7, the strip shows it live. **B** Link… with what is shared, on which slides, partners and a "what will happen" list. **C** group versus link on one slide. **D** the linked object's context menu. |
| `mockups/creates-line-up-across-slides.svg` (`.png`) | **A** the previous slide as a ghost to align against. **B** Line Up Across Slides…: all titles overlaid, dot plots of their edges, the outlier named. **C** what the pptx/odp import offers. The open questions. |

## The model behind them (proposal)

* **Group**: one thing made of parts, on one slide. Selected, moved, turned and sized as one; double-click goes
  inside. Nested groups allowed, since pptx (`p:grpSp`) and odp (`draw:g`) have them. A group has a name (D550).
* **Link**: a named thing (D550, so `#Page number` works in the chat) holding a set of objects on one or more slides
  and **what they share**: place (all of it, or one edge or centre: left, centre, right, top, middle, bottom), size,
  turn, style, words. Members stay their own objects with their own names and history.
* **A change to a member reaches every member** for the shared properties, as **one command** with its inverse (one
  line in History & Chat, "Move linked · Page number · 6 slides", one undo). Commands: `CreateLink`, `ChangeLink`,
  `LeaveLink` (one member), `RemoveLink`; moves and resizes of members are expanded by the server.
* **Keep** in the arrange bar turns a one-off alignment into a link sharing that edge.
* **Links and templates**: a running item of a template (D373, undecided) is the right home for a page number in a
  new presentation; a link is for what the template does not know (an imported deck, a logo someone placed by hand,
  three columns on one slide). *Make It Part of the Layout…* turns a cross-slide link into a slot.

## Alignment, exactly

* **Relative to**: anchor (the object picked last, shown with a pin; A moves the pin), selection, slide, content
  area (the layout's margins), grid (50 units, D214). One object alone aligns to the slide.
* **Commands**: align left, centre, right, top, middle, bottom; distribute horizontally and vertically, evenly or with
  a fixed gap; same width, height, size; stack in a row or column, dock to the anchor, rows and columns…; fill and
  stretch to the anchor; swap two.
* **Preview**: hover or keyboard focus shows ghosts of the result; nothing changes until click or Enter.
* **Gaps**: with objects in a row or column, the gaps are pills with numbers in slide units; drag sideways or type;
  all equal gaps follow, Shift changes one. A gap unlike the others is apricot; *Make even* offers itself.
* **Guides**: edges and centres of other objects, the slide, and the same object (or its kind) on other slides.
  Ctrl while dragging turns guides and the grid off. Arrows nudge by 10 units or to the next grid line when the object
  snaps; Shift+arrows by 1 unit.
* **Across slides**: *View ▸ Ghost of Previous Slide* (previous, next, both, off; a client view setting like the grid)
  and *Line Up Across Slides…*, which finds the object's kind on every slide (slot first, then name, then kind near
  the same place), shows the spread and lines them up — optionally keeping them in line as a link.

## Menus and keys (proposal)

Format ▸ Arrange: Show Arrange Bar (Ctrl+Alt+M), Align ▸, Distribute ▸, Same Size ▸, Stack, Fill, Swap ▸, Line Up
Across Slides… — Group (Ctrl+G), Ungroup (Ctrl+Shift+G) — Link… (Ctrl+Shift+Alt+B). View ▸ Ghost of Previous Slide
(Ctrl+Shift+Alt+H).

The arrange family uses one chord and a letter, because no single chord is left: of Ctrl+Alt+letter only E, L, M, Q,
T are free in all three apps (E and L are proposed for D376, T opens a terminal on Ubuntu), and Ctrl+Alt+arrows and
Ctrl+Shift+Alt+arrows move between GNOME workspaces. Ctrl+Alt+M, then: L C R T M B align, H V distribute, W E S same
size, K stack, F fill, X swap, G rows and columns, A move the anchor, O relative to, P keep, N select all linked,
J next linked, U unlink this one, Y make it part of the layout, D remove the link, Q line up across slides. The same
letters work while the bar has the focus. `lib/shortcuts.ts` knows single chords only today, so the key table and the
generated desktop menus need a two-step entry.

## Import and export

* **Groups** map to `p:grpSp` and `draw:g` both ways.
* **Links** have no counterpart: export writes every member as itself (the claudia format keeps the link). Import
  offers what looks linked — the same words or a slide number, or the same picture, at the same place and size on
  many slides — after the templates step (D375), which goes first.

## Languages, access, the other apps

* Every label goes through gettext (D31); link and group names are made by the server in the maker's language (D550).
* **BITV**: the arrange bar is a toolbar with arrow-key navigation and named buttons whose tooltips show the key; the
  preview appears on focus as on hover; the result is announced ("3 objects aligned at top 220"); gap pills are spin
  buttons; ghosts and outliers are dashed or marked by words, not by colour alone; a linked object's description says
  "linked: Page number, on 6 slides".
* The arrange bar works on any objects of the shared object layer (D177), so composes' floating objects and computes'
  objects get the same bar; links across slides are creates only.

## Questions for the owner

1. What a link shares: place (all of it, or one edge or centre), size, turn, style, words — or only place and size to
   start with?
2. A linked move reaches an object somebody else holds (D82): refuse the whole move and name who holds it (proposal),
   or move the others and leave that one out of line?
3. Multi-selection first (now mocked in `e10-1-order-and-groups.md`): several selected objects hold them all; when this was written a slide
   has one selected object only (`SlideCanvas.vue`, `state.selected`).
4. Keys: Ctrl+Alt+M then a letter for the arrange family, Ctrl+G / Ctrl+Shift+G for groups — or another scheme?
5. The anchor is the object picked last (Efficient Elements, PowerPoint add-ins) — or the first picked?
6. The ghost of the previous slide and the gap numbers are one person's view, kept in the client like the grid.

## A proposed order of work once agreed

1. Multi-selection and holding a set (Q3), arrow-key nudging.
2. The arrange bar with align, distribute, same size and the preview; Format ▸ Arrange; keys.
3. Groups, with pptx and odp both ways.
4. Gaps and guides (including other slides), the ghost of the previous slide.
5. Links: model, commands, the Link… dialog, the chip and strip, Keep.
6. Line Up Across Slides…, and the import offer.
