# Review of `stack-order.feature` (draft of 2026-12-01, E10.33)

How to answer: "ok" accepts my proposal; anything else replaces it. When all are answered the answers go into the feature
file and the decision log (D1740–D1759), `@draft` comes off, and this file is deleted.

**Suggested order of review:** the `@core` scenarios first (8 scenarios and outlines, 9 runs), then `@extended` (14).

## Questions, each with the default I propose

1. **The history entry** says the object and its places: "Bring to front: Back, 3 → 1 of 3". The mock-ups wrote
   "Stamp 1 · 3 → 1 of 4"; the exact words are written with the first test.
2. **The key of a command that is not shown** (Bring to front on the front object) gives a notice "Front is already in
   front" and adds nothing to the history (D1604: a key of a hidden entry says why).
3. **Keys:** the scenarios say "the key of Bring to front" and "the key of Group", because Ctrl+Shift+Alt+Home / End / 2 /
   3 / 4 are placeholders until the menus workbook has its rows and the key-clash check has run on them.
4. **The list's first content** is the spot under the pointer; a switch at its foot shows the whole slide (open point of
   E10.33, recommended: the spot).
5. **Tab** on the slide, when no words are being written, selects the next object, like Select next object. E10.33 says so;
   I have not checked what Tab does in creates today.
6. **What a screen reader hears** after Alt+↑ in the list: "Middle, 1 of 3 from the front".
7. **Search, the ai and screen readers read front first** (owner, 2026-12-01, second review). On a slide with several boxes
   of one list, the numbers then run from the front box to the back one. There is no scenario for that; one could be added.
8. **Computes' Select next object walks front first** too (E10.33); the one computes scenario is in this file with
   `@app:computes`.
9. **How they run:** the file scenarios as `@io` tests in `claudia-creates-io` on files written for the test (PowerPoint
   cannot be run here; the "program" files are fixtures written as PowerPoint and LibreOffice write them); the rest in the
   browser with pytest-bdd, as `tests/e2e/specs/test_stack_order.py`.
10. **The two contract changes** come with this feature, each as a decision: the object interaction contract's row *Right
    press on an object* (now: the list where more than one object lies), and D1222's "to reach what is under it, move the
    object" (now: the list, or Select next object).
