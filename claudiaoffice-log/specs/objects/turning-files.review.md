# Review of `turning-files.feature` (draft of 2026-11-30, E10.32)

How to answer: for each question, "ok" accepts my proposal; anything else replaces it. When all are answered I move the
answers into the feature file (and the decision log, D1720–D1739) and delete this file.

**Where it comes from:** a map of rotation in the six formats (`main` at `b49fe65`): every kind that turns reads and
writes its turning angle in every format; the gaps are CODE-119 to CODE-126. The scenarios marked with a bug fail on
`main` today. Out of scope (owner, 2026-11-30): the words of loss codes and the Open dialog's list (CODE-127), text
boxes and shapes on a sheet (CODE-68).

**Suggested order of review:** the `@core` scenarios first (7 scenarios and outlines, 21 runs).

## Questions, each with the default I propose

1. **What "changed in claudia" means for a kept file** (owner's rule, 2026-11-30): the object's turning angle, its
   place or its size was changed by a person (or the ai) in claudia. New words, a new name, a new description or a new
   style do not count: they leave the file's turn and place as they are.
2. **CODE-119, turning such an object:** when the person does turn an object that was read upright, claudia's turning
   angle is written, the file's is replaced.
3. **"The import reports that a turn was lost"** is checked by the loss code the converter returns (`turn`, `flip`);
   what a person reads is CODE-127's, outside this story.
4. **The new loss code for a flip is `flip`.** Only text boxes and shapes in pptx are concerned; a flipped picture is
   already refused as today.
5. **A flipped or turned object that is kept but then changed** (moved, resized, turned) is written as claudia holds
   it, upright and unflipped, and the export reports the loss (`flip`, or `turn` for a chart). Unchanged, the file's
   flip or turn stays.
6. **The same deck in pptx and odp** (CODE-124): both move a turned object that sticks out the least that brings it in
   (D1022), and read one that can never fit upright, with `turn`; odp no longer leaves out a turned object with
   `off-slide-object`.
7. **How a file is checked:** each scenario is an `@io` test in the package of its app (`claudia-creates-io`,
   `claudia-composes-io`, `claudia-computes-io`), on files written for the test. Where LibreOffice is on the machine,
   odt, ods and odp are also opened in it and compared (as `test_odp.py` does); without it, the run says so. Word,
   Excel and PowerPoint cannot be run here: "use it before delivery" says so, and the owner's files, when they come,
   become fixtures.
8. **"The same place"** in a file: the corner and size in the file's own units, rounded as the format rounds (EMU,
   1/100 mm), within one unit after rounding.
