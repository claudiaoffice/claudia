# Review of `groups.feature` (draft of 2026-12-01, E10.34)

How to answer: "ok" accepts my proposal; anything else replaces it. When all are answered the answers go into the feature
file and the decision log (D1740–D1759), `@draft` comes off, and this file is deleted.

**Suggested order of review:** the `@core` scenarios first (14 scenarios and outlines, 16 runs), then `@extended` (22).

## Questions, each with the default I propose

1. **Names of a pasted group and its members:** each gets the first free generic name of its kind ("Group 2", "Shape 4"),
   not "Head (2)". The "(2)" rule of E1.13 is for names that come from a file. *Alternative:* "Head (2)", which keeps the
   person's word.
2. **Select all objects** has the key Ctrl+A when the slide has the focus and no words are being written; inside words it
   stays Select all of the words.
3. **Several objects** show their frames and no handles; they move, delete, copy and arrange together (Bring to front keeps
   their order among themselves), and Group is the way to scale or turn them.
4. **Delete on a group** takes its members away too; Ungroup first to keep them.
5. **A group of one is no group:** when the second-last member leaves, the group goes and the notice says so. Wording:
   "Group 1 had one object left and is gone."
6. **"Groups go eight deep at most"** is the notice when a ninth level would come about.
7. **Wording proposed** in the design and used here: "A group with a chart does not turn." (table: "…with a table…") and "A
   turned group cannot hold a chart." (table: "…a table.").
8. **Not in a scenario, on purpose:** the 0.3 s rest before a group forms in the list and the 8 px line zones (timing and
   pixels belong in the step code, not in the words), and the at most one unit by which a refit can shift a turned group
   (a property test in `claudia-core`, not a person's check).
9. **The placeholder scenario** is `@pending:e10.4`: there are no layout placeholders in the code yet.
10. **How they run:** the file scenarios as `@io` tests in `claudia-creates-io` (PowerPoint cannot be run here; the
    "program" files are fixtures written as PowerPoint and LibreOffice write them); the rest in the browser with
    pytest-bdd, as `tests/e2e/specs/test_groups.py`.
11. **The notice after a drop** leaves by itself after about 6 s and is a status message, not a dialog (design note, 4.1.3).
