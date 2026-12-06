# E10.27 Edit this layout… and New layout…: implementation notes

Branch `e10-27-edit-this-layout`, from `e10-4-templates-and-layouts`. Design: `notes/creates-layout-editor-architecture.md`;
decisions D1542–D1547; scenarios `specs/creates/layout-editor.feature` (draft, for the owner's review).

## Slice 1: the model

* **Commands** (`claudia_creates/layout_commands.py`): `SetPlaceholder(id, purpose)` sets, changes or clears the purpose of an
  object of a layout (`SlideModel.set_purpose`, checked by `check_anchor`: only on a layout, each purpose once);
  `DescribeLayout(id, purpose)` says what a layout is for. Both "person" in `command_senders.json`.
* **Plans** (`claudia_creates/layout_plans.py`), each one `Batch`, one undo:
  * `add_placeholder` adds a placeholder and an empty box bound to it on every slide that follows the layout (D1544).
  * `mark_placeholder` makes a free text box or picture of a layout a placeholder. A text box keeps its words as the hint
    (D1542); a picture is taken out and put back at its place in the stack without a picture (D1543). Then the boxes.
  * `unmark_placeholder` frees the boxes (filled: unbound by `SetSlideLayout` to the same layout; empty: removed) and clears
    the purpose. A picture placeholder is refused: it has no picture to stand as a free object with.
  * `remove_from_layout` frees the boxes and removes the object; `update_layout` (E10.5) uses it for a removal now, which
    is what it did before (empty boxes removed), except that a filled box is unbound rather than left with a binding to a
    placeholder that is gone.
  * `copy_layout` (New layout…) checks the name, defines the layout with what it is for and copies the objects; the
    copying is shared with `deviate_layout` (`_copied`).
* **Built in**: `check_anchor` refuses anything put on or changed on a built-in layout (Basic), `describe_layout` too.
* **Empty pictures** (D1543): the kernel's `check_object` lets an image without a picture and import record stand when the
  app's new hook `holds_a_place_for_a_picture(obj)` says so; creates says so for a placeholder and a box bound to one.
  `is_empty` is true for an image without a picture, so `is_place_only` keeps such boxes out of drawing and the exports.

## Slice 2: the server

* **`claudia_server/layout_methods.py`**, a sibling of `template_methods.py`: `layouts`, `layout`, `new_layout`
  (`copy_of`, since `from` is no Python name), `describe_layout`, `add_placeholder` (`text` or `picture`; "List" waits for
  a list style to exist, see below), `mark_placeholder` (also gives a placeholder another purpose, without a second box),
  `unmark_placeholder` and `set_slide_layout`. The last is E10.4's plan on the wire: without it a layout made with New
  layout… could never be followed until E10.5's chip.
* **Object methods on a layout** (D1545) needed no change on the wire: the anchor builder already takes the `slide` the
  client names, and a layout is a holder. Deleting goes through `SlideModel.remove_command`, which for an object of a
  layout is `remove_from_layout`, so the slides' boxes are freed whichever way an object is deleted.
* **`under`** (D1546) and `layout` in the `slide` read; `under` is `layout_objects_of`, back to front.
* **Presence** (D1547) needed nothing: a region is an object set whose `holder` may be a layout id.

## Slice 3: the page draws what lies under a slide

* **The session** (`web/app/lib/slide-session.ts`) keeps the layout each slide follows (`layoutOf`) and the objects of the
  layouts in `objects` and `order` under the layout's id, as it keeps a slide's. They come from the `slide` read's
  `layout` and `under` (back to front, turned front first for `order`), and stay current through the ordinary `objects`
  events of the layout. A `slide_layout` event moves a slide to another layout; one not known yet is asked for with
  the `slide` read of that slide. `underOf(slide)` leaves the placeholders out; `paintedObjects(slide)` is what lies
  under, then the slide's own objects. The objects of a layout are no things of the presentation (`things`).
* **The slide show** (`frozen.ts`) and **print** (`print/source.ts`) draw `paintedObjects`, so both draw the layout
  under the slide with no drawing path of their own.
* **The canvas** (`SlideCanvas.vue`) draws `underOf` with `SlideView` beneath the slide's objects, at the canvas's
  scale and without the white page (`scale`, `bare`), so the grid shows through; it is not pressed, selected or listed
  (`pointer-events: none`, `aria-hidden`). A workbook's slides have no layout (`underOf` is optional on `SlideHost`).
* Looked at by hand on a local server: a footer on a layout is drawn under both slides on the canvas, in the show and in
  the print preview, and a click on it selects nothing.

## Slice 4: the layout editor in the page

* **The canvas edits the layout itself** (D1545): while a layout is open, `activeSlide` is the layout's id, so the
  canvas, the tools, selecting, moving, Undo and the object methods work on it unchanged. `state.editing` holds the
  layout and the slide it was opened from; Done or Escape (with nothing selected and no field being written) go back.
  A reload of the slides keeps the editor open, and a layout that went closes it.
* **The session** (`slide-session.ts`) loads the `layouts` read and every layout a slide follows whole, with its
  placeholders (an empty box on a slide shows its placeholder's words as the hint), and follows the `layouts` and
  `slide_layout` events (the band's count of slides moves with them). `editLayout`, `leaveLayout`, `othersOnLayout`
  (presence on the layout, D1547: the resting region while editing is the layout), `describeLayout`, `addPlaceholder`,
  `makePlaceholder`, `setPurpose` (a taken purpose is refused before anything is sent) and `unmarkPlaceholder`.
* **The rules without a page** are `lib/layout-editor.ts`: the band's words, the strip's label ("Basic · built in"),
  a placeholder's label ("Left list · Body text") and what a screen reader hears, the purpose of a new placeholder
  ("Text", "Text 2", as proposed to the owner in task 726), the refusal and what Make placeholder did.
* **Components**: `LayoutBand.vue` (the band, Done, "What is it for?"), `LayoutPanel.vue` (purpose label, the two
  styles, hint text, Make free object, Add placeholder Text/List/Picture, Make placeholder). The strip is the tabs along
  the bottom, which list the layouts instead of the slides while one is open: the page has no strip on the left, as the
  mock drew it. A placeholder is drawn with a dashed frame and its label above it (inside, top right, where the slide's
  edge would cut it); a picture placeholder and an empty picture box show the word "Picture".
* **Menus**: Format ▸ Layout ▸ Edit This Layout… (Ctrl+Shift+Alt+O, provisional: the mock's L and N are taken) and Make
  Placeholder, also in the object's context menu with the new condition "selection: a free text box or picture of a
  layout". The rows are in the owner's workbook, the desktop menus are regenerated.
* **The server** gives a new text placeholder the words "Click to add text" in the person's language (D1542), so that
  adding one stays one step.
* **List** adds a text placeholder with the purpose "List": its words take no list style until there is one.
* **A built-in layout** is said to be built in, in a notice; the dialog with New layout… comes with slice 5.
* Looked at by hand on a local server: opening with the key, the band and strip, a picture placeholder added, a free
  text box made a placeholder with its sentence, a taken purpose refused in the field and Escape putting it back,
  Done and Escape going back, the slide's empty boxes showing their hints and nothing in the show, Basic refused,
  Make Placeholder in the context menu.

## Slice 5: New layout… and a built-in layout

* **New layout…** (Format ▸ Layout, Ctrl+Shift+Alt+5, provisional) opens `NewLayoutDialog.vue`: a name, what it is for
  (the copied layout's words to start with), and "Starts as a copy of “…”". It copies the layout being edited, else the
  one the slide shown follows (`SlideSession.layoutToCopy`, `newLayout`), and opens the copy in the editor; the slide
  keeps its own layout. A name another layout has, whatever the case, is refused in the server's words as it is
  typed (`nameRefused`), and Make and edit is off; Cancel makes nothing.
* **A built-in layout** (Edit This Layout… on a slide that follows one, or choosing it in the strip) opens
  `BuiltInLayoutDialog.vue` (mock D): it is built in and cannot be changed, and New layout… makes a layout of one's own
  from that very layout.
* The band says "No slide follows it yet." for a layout nobody follows, without "0 slides follow it".
* Looked at by hand on a local server: Basic chosen in the strip gives the dialog, its New layout… starts from Basic, a
  taken name is refused and the button is off, "My basic" is made and opened; the key on a slide opens the dialog
  from that slide's layout, and Cancel makes nothing.

## Slice 6: the browser specs, the desktop clients, the translations

* **The browser specs** (`tests/e2e/specs/test_layout_editor.py`) bind `layout-editor.feature`: 21 scenarios pass in
  Chromium, among them the must-not-break outline (Text, List, Picture), and 15 skip with the step that has no code
  yet (a slide number object, a picture put into a box, the keyboard and screen reader walks, the @extended ones) or
  the test that checks it elsewhere (the desktop clients). The setup goes over the wire as Ann's
  second connection, since only E10.5 lets a slide choose its layout in the page. The owner approved the scenarios;
  `@draft` came off in the commit that binds them (`test_specs_are_bound`, D1451).
* **Asked for by the owner after the approval**:
  * *A colleague typing while the layout moves* (@core @two-users): Ben types in a slide's left list and still holds the
    box while Ann moves the "Left list" placeholder; neither is refused, the box and its words go to the new place on
    the server and in both pages.
  * *The export check*: the two @core scenarios of what an empty box shows ("The hint shows…", "An empty picture
    placeholder draws nothing…") look at the canvas, the show, the print preview's pages and a PowerPoint file
    exported from the page (read with python-pptx: no shape where the box is, no hint, no picture). It found that
    **print drew the place of a picture as a dashed "picture is missing" frame** and noted it as missing:
    `layout/src/apps/creates.ts` now leaves an image without a picture out of a printed slide (D1543), with a test.
    The scenarios with a slide number (layout objects under the slide, layout objects in an export) wait: creates has
    no slide number object yet.
  * *The desktop clients*: `clients/linux/tests/test_e2e_layout_editor.py` runs the real Linux client with its own
    server and the built page, as `test_e2e.py` does (CI's linux-client job runs it under Xvfb): Format ▸ Layout shows
    the web's words and keys, Edit This Layout… on Basic gives the built-in dialog, New layout… makes and opens a
    layout, Insert ▸ Text Box and the native Make Placeholder make a placeholder, Done goes back. Make Placeholder is
    left out of the native menu while it does not fit (D1645). The scenario carries `@unit:` that file.
  * *The Windows client*, on GitHub's Windows runners (`windows.yml`, the test job of the installed app, on Windows
    Server 2022 and 2025): `clients/neutralino/tools/windows-layout-editor-run.mjs` opens a window of Creates with
    WebView2's remote debugging on and attaches Playwright to it over CDP. It records the menu the shell hands to
    `Neutralino.window.setMainMenu` (the web's words, Windows' keys), fires the native menu's `mainMenuItemClicked`
    for Edit This Layout…, Insert ▸ Text Box and Make Placeholder, and reads the band, the dialogs and the canvas in
    the framed page. Passed on both runners (run 47552213934). Windows Server 2025 does not hand the environment
    variable to WebView2, so the step also sets the switch as WebView2's `AdditionalBrowserArguments` policy for
    `neutralino-win_x64.exe` and removes it afterwards. The macOS client was not run.
* **The desktop clients**: the macOS and Windows client's menus are regenerated and its 628 tests pass; the Linux
  client's tests (run with the distribution's Python) found that Make Placeholder had no key, which every menu entry
  needs (D1614): it has Ctrl+Shift+Alt+6, provisional, in the definition and the workbook.
* **The translations**: every new string has its German, the pseudo-locale is made again.

## BITV

Target BITV 2.0 (coding standards). Checked on the built page: contrast measured from the colour tokens, the keyboard
walked in the browser, names read from the accessibility properties. Three faults of my own were found and fixed;
what diverges or was not checked is listed after them.

**Fixed in the check**
* 1.4.3: a placeholder's words (its hint) were drawn at 55 % of the ink, 3.8:1 on white; now 65 %, 5.3:1.
* 1.4.11: the dashed frame of the place of a picture used the light line colour, 1.3:1; now `--line-field`, 3.1:1.
* 4.1.3: the band's "1 other here" changed without being said; its sentence is now a polite live region.

**Holds** (each checked)
* 1.4.1 / 1.3.1: a placeholder is known by its label in words ("Left list · Body text"), not only by its dashes or
  colour; a screen reader hears its kind, purpose and hint ("Text placeholder “Left list”, hint “Click to add text”").
  The dashed outline is 7.7:1 on white, the label 14:1, the band 5.7:1, a refusal 6.1:1.
* 2.1.1: Edit This Layout… (Ctrl+Shift+Alt+O), New Layout… (Ctrl+Shift+Alt+5) and Make Placeholder (Ctrl+Shift+Alt+6,
  also in the context menu, Shift+F10) have keys; Insert ▸ Text Box, the arrows and Make Placeholder made and moved a
  placeholder without a mouse; Escape and Done leave the editor; Escape in a field of the band or the panel only puts
  the field back.
* 2.4.3: from the canvas Tab reaches the panel's fields and buttons in their visual order, then the side panel, then
  the layouts of the strip; Shift+Tab reaches "What is it for?" and Done.
* 3.3.1 / 3.3.3: a taken purpose or layout name is refused in words in the field (`role=alert`, `aria-invalid`,
  `aria-describedby`), with what to change; nothing is sent.
* 4.1.2: the band is a labelled region, the strip a tablist with the chosen layout `aria-selected`, the panel a
  labelled `aside`, every field has a label; the dialogs are the app's `Modal`. The layout drawn under a slide is
  `aria-hidden` and takes no pointer: it is not part of the slide being edited.

**Diverges**
* 2.1.1 / 4.1.2: the strip's tabs are reached with Tab, one by one, not with the arrow keys of the ARIA tab pattern;
  the slide tabs of the page are the same (not changed in this story).
* 1.4.11: an empty text box on a slide is still outlined in the light line colour (1.3:1), as before this story; its
  hint is said in words, which is what identifies it. Changing it belongs to the canvas, not the editor.
* 1.4.4 / 1.4.10: the label of a placeholder is 11 px, as the canvas's other chips; it grows with the browser's zoom,
  not with a larger default font. The editor, like the canvas, does not reflow to 320 px: the panel keeps its width.

**Not checked**
* A real screen reader (NVDA, Orca, VoiceOver): the names were read from the page, not heard.
* Contrast of a placeholder's words on a slide whose background is not white (templates may colour slides).
* Windows High Contrast and forced colours.

## Found on the way

* **Nothing gives a slide its boxes when it starts to follow a layout.** `SetSlideLayout`, `set_layout_command` and a new
  slide (`AddSlide`) bind what is there; none adds an empty box for a placeholder nothing is bound to. Only
  `add_placeholder` and `mark_placeholder` make boxes. `layouts.feature` expects "a title and two list boxes to fill in"
  after choosing a layout. Not fixed in this slice; the tests add the boxes they need.
* **There is no list style for a List placeholder.** The story says a List placeholder is "a text placeholder whose
  paragraphs take the list style", but creates has no built-in list paragraph style; lists in text boxes are list items
  (E10.21). To be settled with the panel slice.

* **No check catches two entries of one app with the same key.** Ctrl+Shift+Alt+Y, which looked free in the
  manifest's `key=` arguments, is Insert ▸ Typst (given through a helper); only trying it in the app showed it. New
  Layout… took 5 instead. Every Ctrl+Shift+Alt letter is taken in creates now. `tests/test_menu_keys.py` now holds
  every app to one entry per key, on every platform (computes' Delete and Clear share theirs on purpose).

## Not yet run

E2E and the desktop clients by hand follow with the last slice. The
"n others here" count was tested in the session, not with two browsers.

# After acceptance — putting a picture into a picture box (the owner, 2026-12-06)

The owner found that a picture placeholder could not be used: nothing put a picture into a slide's picture box.

* **Model**: `ObjectModel.fills_its_frame` (core, default no) lets a picture's frame differ from its proportions;
  creates says yes for a picture in a box bound to a placeholder. `layout_plans.put_picture` puts a picture into the
  box in one step (the empty box out and back with the picture: same id, same place in the stack, the placeholder's
  frame), with the picture's asset when the document lacks it.
* **Server**: `put_picture(id, data, alt, source_name, source_path?, decorative?)`.
* **Drawing, cut to fill and never stretched** (the scenario "A picture placeholder fills its frame and keeps the
  picture's proportions", now bound): the canvas and the show with `object-fit: cover`; print draws the picture as
  large as it must be, centred, cut at the box (the layout library's `covering`, with each picture's size); a pptx
  crops it, an odp clips it (`fo:clip`, the picture at 96 dpi). An SVG picture in a picture box is still drawn into
  the frame as it is.
* **Page**: a double click on a picture box, or Enter on a selected one, opens Insert ▸ Image for that box; the
  same dialog, its picture then goes into the box (`SlideSession.fillPictureBox`). It also replaces the picture of a
  box that has one.
