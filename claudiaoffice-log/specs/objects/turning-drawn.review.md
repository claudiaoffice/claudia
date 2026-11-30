# Review of `turning-drawn.feature` (draft of 2026-11-30, E10.31)

How to answer: for each question, "ok" accepts my proposal; anything else replaces it. When all are answered I move the
answers into the feature file (and the decision log, D1700–D1719) and delete this file.

**Where it comes from:** the survey of 2026-11-30 (`main` at `b49fe65`, Chromium): creates right, composes and computes
wrong in print (UX-51, CODE-115 to CODE-118). The scenarios marked with a bug fail on `main` today.

**Suggested order of review:** the `@core` scenarios first (7 scenarios and outlines, 28 runs); the `@extended` ones can wait.

## Questions, each with the default I propose

1. **"The same place" is measured by the four corners of the turned frame, within 2 pt (0.7 mm)** on the page, screen
   coordinates scaled to the page. The test compares the preview's drawing and the PDF's; the screen is compared with
   the Page view in composes, the slide in creates and the grid at 100 % in computes.
2. **Angles.** `@core` runs at 30° (and 45°/90° for the wrap); `@extended` adds 90°, 180°, 315°, 345°. 0° is the
   upright case the other specs already cover.
3. **Writing in a turned box** (owner, 2026-11-30): in place and turned, caret and selection along the turned line,
   in creates and composes; computes has no text boxes or shapes (CODE-68). A container's source stays in its own
   upright editor. *Not checked yet whether this already works; if it does, the scenario passes at once.*
4. **Wrap above the paragraph** (owner, 2026-11-30): the box that holds a turned object may reach above its paragraph,
   and the words there give way, as for an object dropped there (D1228). No clamping.
5. **Over and behind** stay as they are: the words neither give way to a turned object nor to an upright one.
6. **The note for a container never drawn:** "An object cannot be printed: its container has not been drawn yet."
   Same note in all three apps, translated with the others; a drawn container gets no note.
7. **Computes' printed part and page cuts** count the box that holds a turned object, as they count an upright
   object of that size today; across a page cut each page shows its part, turned. The last scenario's numbers (rows
   reached) are worked out in the step code from the picture's size, not hard-coded.
8. **Two people and undo** are not repeated here: a turn and its undo are already in `turning.feature` and
   `objects.cjs`; printing reads the document as it is, so they add nothing new.
9. **Browsers and desktop.** `@core` scenarios with the editor run in Chromium and Firefox; the print scenarios in
   Chromium only (Firefox's print path is the same PDF). The GTK and Neutralino clients show the same web page; their
   print hands the same PDF to the system viewer (D502), so no desktop scenario is added; "use it before delivery"
   says the desktop print was not run.
10. **Test tags.** The step code goes into `tests/e2e/specs/test_turning_drawn.py` (pytest-bdd, as the README says);
    the print comparisons read the PDF with the layout library's own reader where it can, else rasterise with
    `pdftoppm` and compare pixel positions. Until it is bound, the file stays `@draft`.
