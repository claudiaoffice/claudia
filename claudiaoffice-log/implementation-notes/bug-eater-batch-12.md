# Implementation note: bug eater, batch 12

Written 2026-12-10, branch `batch-12` (from `github/main` at `41850a2c`, which has E11.11 / PR #84 merged; batch 11,
PR #86, is not merged yet and is not in this branch). The owner chose the batch-12 proposal of the same day, with
UX-147 in it, and the rule of batch 11 that whatever AR-22 touches is left to that work. No item needed a decision; no
decision number was taken. One commit per item, its message starting with the ID.

| Item | Cause | Why it escaped | Change | Tests seen red |
|---|---|---|---|---|
| CODE-141 | `Hub.stop` let the documents go (packed, journals closed) before it ended their workers, so a heavy result landing in between was written to a closed store and lost | missing test | the hub stops noticing heavy work (closes each workbook's dispatcher, stops rendering), ends the workers, lets the documents go, then ends any worker a request made meanwhile | `test_server_hub.py`: the order (`plan let go` before `worker stopped`); the dispatcher not closed; a worker made during the stop not stopped |
| CODE-140 | `JournalStore.close` closed the journal, and the next write opened it again, so a `Document` held after `FileProvider.release` wrote behind the provider's back | missing test (the sealed store's was not mirrored) | `close` closes the store for good; a later change or redaction is refused with a `ValueError`; `rewrite` closes only the file | `test_server_filestore.py`: no refusal after the release, for a change and for a redaction |
| PERF-31, second half | `_finish_late` turned a late answer into JSON to check it, then `deliver` did it again | missing test | the text checked is the text sent (`Connection._deliver_text`), refused or not | `test_server_hub.py`: the late answer written twice |
| CODE-178 | `RemoveSheet` dropped a pivot's `PIVOT()` cell and its name with the sheet, but not its definition in `model.pivots` | missing test (every pivot test made its pivot on the sheet that stays) | the pivots on the sheet (`WorkbookModel.pivots_on`) go with it; undo puts them back after the sheet and before its cells | `test_pivot_workbook.py`: the definition still there after the removal |
| UX-147 | After a move or a level change the outline's row focused itself once the server had answered, wherever the keyboard was by then; Enter pressed meanwhile had put the caret in the text, and the row took it away | test passed but wrong: the @core spec only fails when the server's answer is slower than the next key | the row takes the keyboard back only from nowhere (the rows were drawn again) or from itself (`sections.stepTakesKeysBack`), asked when it focuses | the @core spec "Choosing a heading in the outline…" (6 of 6 before the machine restarted); `outline-keeps-the-keys.test.ts` |
| PROC-82 | The coverage floors of claudia-render and claudia-test-documents lagged behind what the tests reach | the floors are raised only by hand | `check_coverage.py --ratchet` on this branch's run, in a commit of its own | n/a |

**UX-147 could not be reproduced after a restart.** On 2026-12-10 the spec failed 6 times of 6 in Chromium (main
`79d674b9`, github/main `41850a2c`, batch-11) and, after a power loss and a restart of the machine, passed 5 times of 5
on the same web build, with and without the change. The race in the code is real (`relevel` and `move` waited for the
server and then focused the row); the probe showed the caret at the start of "Results" once the row stopped taking the
keyboard back. With the change, the outline's specs pass in Chromium (all 15) and in Firefox (the 4 tagged for it).

## The code review (`code-review`, two axes)

Fixed:

- **CODE-141**: the hub also stops noticing heavy work before it ends the workers (each workbook's `HeavyDispatcher`
  closed, rendering stopped), as the acceptance asks, and ends a worker a request made while the documents were let
  go of (spec review). Tests for both.
- **CODE-140**: a redaction (`rewrite`) is refused too after the release (spec review); the flag and its check are
  called `_closed_for_good` and `_refuse_if_closed` (standards review: one name for one state).
- **PERF-31**: a late answer, refused or not, is written once and goes by one path (standards review).
- **UX-147**: the rule is a function with a test of what it does, in place of a test that read the component's text
  (standards review, coding standards §2); the row no longer takes the keyboard from another row or from the filter,
  and asks when it focuses, not a tick before (spec review).

Left, with the reason:

- **The CODE-141 test checks the order of the steps of a stop, with no heavy job ending during it** (spec review): a
  job that ends exactly then cannot be timed without the clock (D1660); the order is what makes it safe.
- **The plain store raises a bare `ValueError`**, as `SealedStore._write` does for a record that is too large; the
  sealed store's own refusal after a release is the closed writer's error. One error class for both belongs with the
  shared base of the two stores (A11 of PERF-02), which stays undone: it was optional in CODE-140, and `SealedStore`
  overrides `close` and `_write`, so the flag it inherits is unused there.
- **`FileProvider` closes the old store for good when a document is opened again**, so an old `Document` is refused
  there as well (spec review): that is the same case as a release.
- **CODE-178 keeps the pivots whose source table was on the removed sheet**: their source is a name, which goes with
  the sheet; such a pivot shows an error until there is a name again, as a pivot whose source name was removed always
  did. Only the pivots shown on the sheet go. The work is in `RemoveSheet.apply` with `WorkbookModel.pivots_on`, not
  in `drop_sheet` as the issue suggested (spec review): `drop_sheet` has no undo of its own to put them in.
- **Story ids in comments** (`CODE-140`, `UX-147` …) and commit subjects not in the imperative: the house habit, as in
  every batch.

## Not run

- The @core specs in Firefox beyond the outline's.
- The Linux client tests: nothing under `clients/` changed.

The @core specs in Chromium: 634 passed, 266 skipped, none failed. The full suite with coverage: 13,400 passed, every floor held.
