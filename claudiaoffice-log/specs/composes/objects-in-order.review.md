# Review of `objects-in-order.feature` (draft of 2026-12-01, CODE-136)

How to answer: "ok" accepts my proposal; anything else replaces it. When all are answered the answers go into the feature
file and the decision log (D1740–D1759), `@draft` comes off, and this file is deleted.

## Questions, each with the default I propose

1. **One stack for the whole text is built in this work** (step 1 of `notes/e10-1-architecture.md`), because CODE-136
   needs an order across paragraphs to draw by. Nothing else of composes comes with it: no Arrange, no list, no groups;
   those are the composes story's.
2. **A new object lies in front of all the text's objects**, as in creates.
3. **Moving an object to another paragraph, or joining paragraphs, does not change its place in the stack.** Today it is
   put on top of the new paragraph's objects.
4. **Reading a docx** puts the objects in the order of Word's `relativeHeight`; an odt's `draw:z-index` counts per page, so
   objects of different pages keep the order in which the file lists them. Written the other way round on export. (No
   scenario yet: the docx and odt readers have not been read for this.)
5. **How they run:** in the browser with pytest-bdd, as `tests/e2e/specs/test_objects_in_order.py`. The first two
   scenarios fail on today's code (read, not run); that is the failing scenario the fix starts with.
