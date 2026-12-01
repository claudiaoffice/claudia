# Review of `object-names.feature` (draft of 2026-12-01, E10.35)

How to answer: "ok" accepts my proposal; anything else replaces it. When all are answered the answers go into the feature
file and the decision log (D1740–D1759), `@draft` comes off, and this file is deleted.

**Suggested order of review:** the three `@core` scenarios first, then `@extended` (8).

## Questions, each with the default I propose

1. **A click elsewhere with a name that is not fine** (empty, or taken) puts the old name back with a notice; only Enter
   keeps the field open with the entry. E10.35 has this as an open point.
2. **The click zone** is the name's own text, in the chip and in a row, shown by an underline and a pencil when pointed at.
3. **F2** opens the name field in a list only; on a selected object it stays Edit text (D561), and Name & describe…
   (Ctrl+Alt+D, D1317) is the keyboard way to rename it.
4. **A taken name keeps the field open with the entry.** E10.35 relies on E1.13's open point; if E1.13 is not closed
   first, it is done here for the field (Name & describe… is not changed by this story).
5. **The chip in computes and composes** comes with their later stories; this file is creates only.
6. **How they run:** in the browser with pytest-bdd, as `tests/e2e/specs/test_object_names.py`; the server's rules are
   already E1.13's and keep their unit tests.
