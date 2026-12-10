# Implementation note: bug eater, batch 13

Written 2026-12-10, branch `batch-13` (from `github/main` at `c233b37e`: batches 11 and 12 and E11.12 / AR-22 merged).
The owner chose the batch-13 proposal of the same day, "the server stops repeating work, plus small cleanups". No
item needed a decision; no decision number was taken. `#TIMEOUT!` follows the acceptance of E4.3 ("`#TIMEOUT` for
killed jobs"), written with a `!` as the other codes of claudia's own (`#CIRC!`, `#SPILL!`, `#SQL!`). One commit per
item, its message starting with the ID.

| Item | Cause | Why it escaped | Change | Tests seen red |
|---|---|---|---|---|
| PERF-26 | On a timeout the dispatcher dropped the formula (`discard_heavy`), so every later change to the document sent it again, each time holding its worker and the document's turn for the whole limit | missing test | the answer is `#TIMEOUT!` (`values.TIMEOUT`), kept by the calculation as any answer, so the formula is sent again only when a cell it reads changes; if what it read changed during the run, it is dropped and tried with the new values, as a stale answer is | `test_server_heavy_dispatch.py`: no `#TIMEOUT!`, sent again after a change elsewhere; given up with inputs it never ran on |
| PERF-30 | `OnFirstUse` kept any error of its first read for good, so a passing `OSError` made a dictionary, thesaurus or frequency list unusable until a restart | missing test (only damaged files) | `PackageError(passing=True)` for an `OSError`; such an error is not kept, the part is read again on the next question. The stall half was already gone (E17.6 reads in a thread, the forkserver reads ahead) | `test_language_package.py`: the second question raised the first one's error |
| UX-121 | `Document.undo` made the refusal's English sentence itself; the server passed it on as it was | missing test (the i18n tests covered models' refusals and the server's own messages) | `errors.Templated`, the base of `Refusal` and now of `UndoConflict`; the kernel takes the template from two tables; `message_of` says it, and a reason that is an error, in the reader's language; a redo says "Redoing" and "can no longer be redone"; German for the six sentences | `test_server_protocol.py`: the German reader got English; `test_server_i18n.py`: a redo with a German reason |
| CODE-154 | An add or a Get writes into a hidden folder that becomes its collection in one move; a server stopped in between left it for good | missing test | `claudia_fonts.clear_unfinished`, called by `FontService.from_folders` for the folder the server adds to (not the shipped or the operator's): hidden folders there are deleted; one that cannot be is logged and left | `test_server_add_font.py`: the hidden folder still there after a start |
| CODE-128 | A docstring written before the anchor's key was renamed | a docstring is not checked against the data | `holder`, not `container` | n/a |
| CODE-155 | A comment that cited D93 after D500 changed it | a comment is not checked against the decisions it cites | it says where the layout tests' fonts come from today | n/a |
| CODE-113 | Fixed on `main` already: `ruff check clients/linux` and `ruff format --check scripts` pass at `c233b37e` | n/a | none | n/a |

**A fix of `main` on the side.** E11.12 made `claudia_server.Effect` public without a place on its API page, so
`test_api_documented` failed on `main`; its members' docstrings ("X: a, b, c") broke the Sphinx `-W` build once it had
one. Commit e21eb663 put it on the page and says "X (a, b, c)". Main fixed the page the same day (#91); after merging
main, its entry stays and this batch's went. Why it escaped: E11.12's gate ran without the API documentation test, or
before the name was exported.

**Run:** the full suite after merging main (13,447 passed, none failed; with coverage before the merge, every floor
held), ruff, mypy, vulture, the catalogs' checks, the web app's tests and lint, and the @core specs in Chromium (634
passed, none failed). The Sphinx `-W` build has one warning after the merge, from E1.13's `_docx_names` (#87), not
from this batch. Not run: the @core specs in Firefox, the Linux client tests (only its compiled catalog changed).

## The code review (`code-review`, two axes)

Fixed:

- **PERF-26**: a timeout landed `#TIMEOUT!` against the inputs as they were when it came back (spec review). A
  formula a person made fast during its run was given up with values it never ran on; now it is dropped and tried
  again, with a test.
- **UX-121**: `UndoConflict` took a `redo` flag (CONTRIBUTING rule 2) and copied `Refusal`'s constructor (standards
  review); both are `Templated` now, and the kernel picks the template from tables.
- **PERF-30**: the lazy reader read the cause of the error (standards review: an unwritten contract); `PackageError`
  says `passing` itself.
- **CODE-154**: a folder that could not be deleted was reported as deleted (standards review, §6).
- `message_of`'s docstring names the undo refusal.

Left, with the reason:

- **The step's label and the colleague's change stay English inside the German sentence** (spec review: UX-121's
  acceptance asks for the label too). Command labels are not translated anywhere yet; that is CODE-31. Everything
  around them is in the reader's language now.
- **A what-if outcome job that times out is still sent again on the next change** (spec review: E4.3 says killed jobs
  show `#TIMEOUT`). PERF-26 as narrowed names the heavy formulas; outcomes have no cell to show an error in. Left for
  E4.3.
- **The `#TIMEOUT!` detail ("this formula took longer than the server allows") is an English literal** (standards
  review, §11): every `ErrorValue` detail of computes is, as the other heavy-formula errors in `heavy.py`.
- **A missing language file (`FileNotFoundError`) is read again on every question** (spec review): it fails at once,
  raises as before, and comes right if the file is put back.
- **`#TIMEOUT!` written to xlsx is an error code Excel does not know**, as `#CIRC!` and `#SQL!` already are.
- **Commit subjects are not in the imperative**: the house habit, as in every batch.
