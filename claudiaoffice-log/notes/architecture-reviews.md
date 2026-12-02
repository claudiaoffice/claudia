# Architecture reviews: one overview

Written 2026-12-02 from the reviews of 2026-11-21, 2026-11-24 (the bug eater's architecture track A1–A9,
`notes/bug-eater-queue.md` §4), 2026-11-25, 2026-12-01 and 2026-12-02. Every finding has an **AR** number of its own,
so a review, a story or a commit can point at it. Update this file whenever a review runs or a finding moves on; the
reports themselves were `/tmp` pages and are gone.

Status: **open**, **partly** (some of it built, the rest still open), **done**, **dropped** (turned down, with
the reason).

## Proposed order (2026-12-02)

Two branches in flight overlap the strongest findings:
- **`rotation-files`** (being merged) changes `odf-io/transform.py`, `opc-io/drawingml.py`, pptx, odp, the xlsx
  charts and a new `claudia_core/turning.py`. That is the ground of AR-21.
- **`e10-1-order-and-groups`** changes the three workspaces, `use-menus.ts`, all web sessions, `slide-host.ts`,
  `protocol.py`, `object_texts.py` and the object methods of composes and creates. That is the ground of AR-20,
  AR-22, AR-23 and AR-16.

| Wave | When | AR | What | Why then |
|---|---|---|---|---|
| 0 | now | AR-21 | Grill the frame module against `rotation-files` as it stands; no code | Design doesn't conflict; code would |
| 0 | now | AR-09 | Settle the execution model (DocumentExecutor) | Open since 2026-11-20, blocks PERF-02/06/10, SEC-19; neither branch touches it |
| 1 | after `rotation-files` is in `main` | AR-21 | Build the frame module per file family | Eight open bugs are one rule in many copies |
| 2 | after `e10-1-order-and-groups` is in `main` | AR-20 | One module for what a shared menu entry does | 33 commits touched all three workspaces |
| 2 | same | AR-22 | The method description says which requests are changes | Small; closes a possible bug |
| 2 | same | AR-16 | Names of things and words of an object out of `ObjectModel` | Logged as CODE-137; re-check after e10-1 |
| 3 | then | AR-10 + AR-24 | One `AppSpec` per app on the server | Same ground, done once |
| 3 | then | AR-23 | One slide host and one list module for the web sessions | Re-measure after e10-1 grows `slide-host.ts` |
| later | | AR-06, AR-07, AR-11–AR-15, AR-25, AR-26 | See the table below | Smaller, or need a decision first |

## Every finding

| AR | Found | Finding | Strength | Status | Where it went |
|---|---|---|---|---|---|
| AR-01 | 11-21 | Names in the code follow the glossary | strong | **partly** | D1430, D1433, D1439, E1.18 in progress (tag→keyword, line→branch left) |
| AR-02 | 11-21 | One asset store for images, shapes, diagrams, renderings, tables | strong | **done** | D1431, `architecture-improvements` |
| AR-03 | 11-21 | One web document session (`write` the one door for changes) | strong | **done** | D1432, CODE-75 |
| AR-04 | 11-21 | One fake server for the web tests, checked against the protocol | strong | **done** | E11.7; the leftovers are AR-22 and AR-25 |
| AR-05 | 11-25 #1, 12-01 #1 | One interface for an office format | strong | **done** | D1820–D1824, E3.17; CODE-107, CODE-109, PERF-15, PERF-16 fixed |
| AR-06 | 11-25 #2 | Losses measured by a round trip (export, read back, compare) instead of hand-kept lists | strong | **partly** | D1821 gives one rule for what a file says it does not hold; the lists are still kept by hand. Changes part of D450 |
| AR-07 | 11-25 #5 | Who may call a method, declared with the method | worth exploring | **partly** | `write` and `reads` are declared on `Method`; owner-only and similar refusals are still raised inside method bodies (21 in `protocol.py` alone) |
| AR-08 | 11-25 #3, #4 | One reader's view; who may send a command | strong | **done** | D2008, D2007, batch 5 |
| AR-09 | 11-24 A1, 11-25 #6 | Execution model: slow work leaves the one event loop (DocumentExecutor per document) | strong | **partly** | Exports run in the worker pool (D1822); `perf-02-journal-writer` is in `main`, but PERF-02, PERF-06, PERF-10, SEC-19, CODE-19 are still open in the tracker. The DocumentExecutor itself is not decided |
| AR-10 | 11-24 A2 | Server structure: one `apps/<app>/` package per app declaring one `AppSpec` | agreed | **open** | CODE-21, CODE-28, CODE-29, CODE-30, CODE-38; to be done with AR-24 |
| AR-11 | 11-24 A3 | One source for menus | agreed | **done** | D1643, branch `menus`; the handlers are AR-20 |
| AR-12 | 11-24 A4 | Web structure: component folders by app and purpose, `OpenDialog.vue` split | agreed | **open** | CODE-39 |
| AR-13 | 11-24 A5 | Kernel import cycles (49 function-level imports) | agreed | **open** | CODE-41 |
| AR-14 | 11-24 A6 | Document identity | decided | **partly** | D536; story E5.21 in progress |
| AR-15 | 11-24 A7–A9 | Copying every object kind; recalculating only formulas that refer to the edited sheet; a smaller Plotly bundle | agreed | **open** | UX-48, PERF-07, PERF-08 (Plotly: more trace types to come) |
| AR-16 | 12-01 | `ObjectModel`: names of things and words of an object as modules of their own | strong | **open** | CODE-137; the stacks, commands and checks are on `e10-1-order-and-groups` (D1753) |
| AR-17 | 11-25 #7 | A text box holds several paragraphs, not one | speculative | **open** | CODE-102; goes against D181 |
| AR-20 | 12-02 #1 | One module for what a shared menu entry does (web): 12 entries handled in all three workspaces, 19 in two | strong | **open** | Wave 2 |
| AR-21 | 12-02 #3 | One frame module per file family (DrawingML, ODF): place, size, turn, flip of an object in a file, used by 13 io modules | strong | **open** | CODE-120–126, CODE-133, CODE-127; builds on D1820. Wave 0 design, wave 1 code |
| AR-22 | 12-02 #2 | The server's method description says which requests are changes; drop `PRINT_CHANGES`, `HISTORY_MOVES`, `'base' in params` | strong | **open** | Follow-up of AR-04; possible bug, see below |
| AR-23 | 12-02 #4 | One slide host and one list module shared by the web sessions; "can continue a list" only on the server | worth exploring | **open** | `slide-host.ts` exists, but `Session` and `SlideSession` still forward to it |
| AR-24 | 12-02 #5 | One constructor for an app's method table (`export_office`, guards, `slide` once; no override by registration order) | worth exploring | **open** | Do with AR-10 |
| AR-25 | 12-02 #6 | Web test fakes check their answers against recorded server answers | worth exploring | **open** | Follow-up of AR-04 |
| AR-26 | 12-02 #7 | One place checks an anchor (server placement only builds it) | speculative | **open** | |

AR-18 and AR-19 are left free. Which candidates of 2026-11-21 (seven in all) and 2026-12-01 were turned down and
why was not written down; only the picked ones reached the log. Any of them that comes back gets the next free AR
number.

## Found on 2026-12-02, not yet logged

- **Possible bug, size 3:** with the print preview open, a change sent without `base` is not refused
  (`refusedInPreview`, `base-session.ts`), against the UX-103 rule. Read, not measured. Fixed by AR-22 if built.
