# Handoff: branch `invariants-test-lib` (2026-12-04)

Test work, not a story: no Taiga story on purpose (owner). Bugs it finds are logged as bugs.

## Goal

Bind the shared object invariants (`specs/invariants/`) for every pilot kind in all three apps, so that each kind of
object passes the same lifecycle checks the composes table passes today: shown once, reload, reconnect, views and
print preview, work in it, typing around it, undo/redo with one history entry, delete, a second user, a reader,
name and description, export round trip, kept file, copy and paste.

## Read first

- `specs/invariants/objects-in-computes-and-creates.review.md`: every decision, with the owner's answers marked
  **Owner**. It is the source of truth for this work; this note only says where things stand.
- `specs/invariants/objects-in-composes.feature` and `tests/e2e/specs/test_objects_in_composes.py`: the bound pilot
  (kind `table`, class `Table`, `KINDS`).
- `specs/invariants/objects-in-computes.feature` and `objects-in-creates.feature`: drafts (`@draft`), not yet
  changed to match the review note.
- `web/e2e/objects.cjs`: the interaction battery that already runs every kind in every app (select, move, scale,
  turn, menu, nudge, delete/undo, second user).

## Decided

- Pilot kinds: text box, shape (a rectangle), picture, container, in all three apps where they exist; composes keeps
  its table. Computes: text box and shape on a slide tab, picture and container on a sheet. The chart is out (tested
  separately).
- Computes: rows inserted above / columns left / a row made higher keep an object over its cells, `@pending:UX-53`.
- Creates "typing around it": another slide and back, then a new text box on top of the object (overlapping), typed
  into; the object below stays as it was, shown once. Computes slide-tab kinds take the same scenario.
- Kept file in all three apps (owner: a usability goal, fewer losses on export). The object is in the exported file
  once, no `not-patched`, and what the file had beyond the model is still there. pptx rows `@pending:CODE-161`
  (logged in this branch, P2, size 2; odp already patches added objects).
- Copy and paste invariant for every kind; composes and computes rows of non-pictures `@pending:UX-48` (the object
  clipboard copies pictures only, D1229). Creates copies any object (D1751).
- No glossary entry for "kept file".
- Defaults not vetoed so far: A3 "shape" in all invariants files, A4 what "working with" a picture is, E2 `@firefox`.

## Open, in this order

1. **Architecture of the test library** (process step 4): a class diagram of a shared module
   (`tests/e2e/specs/objects_shared.py`): one `Kind` interface (what `Table` has today), one place-in-the-document per
   app (between paragraphs / at a cell / on a slide), common steps written once. Proposed stance: lift only what the
   three apps need now; reuse `Table` as is. Owner to agree.
   **Proposed** in `invariants-test-lib-architecture.md` (class diagram, what moves, order of work, L1 to L4 for the
   owner). **Agreed** by the owner, L1 to L4 as proposed.
2. **The Gherkin** (step 5): edit the three feature files to match the review note and send them for review; they
   stay `@draft` until approved.
   **Written** (2026-12-04); what changed and the defaults H1 to H5 are at the end of the review note. **Approved** by the
   owner, H1 to H5 as proposed; `@draft` comes off when each file is bound.
3. **Decision ids** (step 6): next free per `decision-log/ranges.md` is D1880–D1899; check every branch, then
   reserve it with a commit to `main` and this branch (`ranges.md` only).
   **Done**, but with **D1900–D1919**: D1880–D1899 is `e3-15-crash-isolation`'s (D1880–D1890 used there, not yet on
   `main`). Reserved on `main` (`3bc46736`, local) and here (`fc87a106`).
4. **CODE-161 in Taiga** as an Issue (the session that logged it had no `taiga` server).
   **Done**: issue #724, pushed with `sync.sh push --item CODE-161`.
5. **`backlog` into `main`**: this branch has `origin/backlog` merged (8 commits `main` lacked, up to PROC-83);
   `main` itself does not yet. Ask the owner whether to merge it, since Taiga is now the master.
   **Settled** (2026-12-04): `main` has it all now (`backlog` at `dc0b4285` is an ancestor of `main`, brought in by
   the merge of batch 9); nothing to merge.
6. Coding starts only on the owner's word, with `/tdd`.

## Running things (cloud workspace)

- `cd web && npm ci && npm run build` (`nuxt generate`) must finish before any spec runs; a spec without the built
  app skips every scenario.
- Chromium: `export CLAUDIA_CHROMIUM=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome
  PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`. No Firefox there: `@firefox` runs only in CI's Firefox job.
- `uv run pytest tests/e2e/specs/test_objects_in_composes.py` (13 pass on `0144fed`);
  `./run-e2e.sh regression --only objects --no-setup` (passes, about 50 s).
- Guards: `uv run pytest tests/test_bugtracker.py tests/test_specs_are_bound.py` (the Open table is sorted by priority).
