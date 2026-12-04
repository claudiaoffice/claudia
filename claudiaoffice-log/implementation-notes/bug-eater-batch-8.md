# Implementation note: bug eater, batch 8

Written 2026-12-04, branch `batch-8` (from `main` at `640be6e4`, with `backlog` merged in: `taiga/sync-state.json`
kept both sides' new issues). The owner chose the PERF items of the import/export list (PERF-17, PERF-18, PERF-21),
widened PERF-21 to odt and PERF-17 to "reads every entry", and agreed the fixes proposed in the triage. Each item started
with a failing test.

| Item | Cause found | Why it escaped | Change | Tests seen red |
|---|---|---|---|---|
| PERF-21 (docx, odt) | 1. `name_paragraphs` asked `TextModel.name_is_fixed` for every paragraph, which found it by reading all of them: quadratic (0.3 s, 1.4 s, 5.2 s at 4,000, 8,000, 16,000 paragraphs, docx and odt alike). 2. python-docx found a paragraph's default style by reading the type of every style, twice per paragraph | missing test | `TextModel` keeps where each paragraph is, checked on every look, and rebuilt only when it is wrong. The docx reader looks each style up once per reading (`ParagraphStyles`) | `test_text_import_performance.py`: unused styles 1.65×, odt 3.0×, and docx 2.67× once the styles were fixed. `test_text_performance.py`: a lookup read the whole text |
| PERF-18 (all six formats) | Each `_read` was `X_to_model(data), X_import_losses(data)`. xlsx and ods losses rebuilt the sheets, looks and objects, and pivots a second model | missing test | One reading per format (`read_docx` …, D2019) | `test_import_reads_once_performance.py`: all six formats opened the package more often than model plus fonts (docx 4 against 3, odt 6 against 4 …) |
| PERF-17 | `export_later` called `ctx.original()` on the loop, and `read_original` unpacked every entry of the document file (about 1 ms per MiB, 46 ms for 40 MiB of original and 20 MiB of fonts) | missing test (a small original, kept in memory) | `KeptToRead` reads the original in a thread (D2020). `read_original` unpacks only its entry | `test_server_export_offload.py`: read on the loop. `test_file.py`: 35 MiB to read a 1 MiB original next to 32 MiB of fonts |

## Measured (docx of short paragraphs, `DOCX.read`, this machine)

| Paragraphs | Before | After |
|---|---|---|
| 8,000 | 11.9 s (6.9 model + 5.0 losses) | 1.0 s |
| 16,000 | about 26 s | 2.2 s |
| 40,000 (random words, 0.94 MiB: the tracker's "1 MiB of short paragraphs") | 62 s (tracker) | 3.6 s |

## Checked against `main`

Every document of `test-documents` (49, six formats) read with `main`'s packages and with `batch-8`'s gives the same
model (its serialised state) and the same losses, in the same order. Run once by hand (`main` in a worktree on
`PYTHONPATH`), because the parity test in `tests/` compares paths that now share their steps.

## Review (`code-review`, two axes)

Fixed: the `must_not_break("E3.17")` mark had moved from the long-text budget test to the new helper class; after a
rebuild, `TextModel` found the last of two paragraphs with one id, where the scan finds the first (a test now); names in
`xlsx._reading` (`name_losses`, `pivot_losses`), a reused variable in `_position`, a tuple built for its side effects in a
test. Left, with the reason: `_read_entries(path, wanted)` takes the entries wanted as data, not as a switch; the
openings guard counts `zipfile.ZipFile` because the acceptance is "one pass" and work counts on small files measure fixed
costs (the built-in styles), not parsing; the six `read_*` keep their own small shapes (a shared helper would only
delegate); one `ParagraphStyles` per reading step (three per docx) costs a handful of lookups.

## Assumptions (the owner may veto)

- `model.paragraphs` stays a plain list that anyone may change in place (tests do). The places kept for finding a
  paragraph are checked on every look, so they cannot go stale, at the price of a scan when an id is not a paragraph's
  (an object's), as before.
- `ParagraphStyles` holds only for a reading. A patch that rewrites styles does not use it across its rewrite.
- An original that is gone between taking the job and reading it makes a new file that says why (D2020).
- `X_to_model` alone and `X_import_losses` alone now take the same reading. `xlsx_import_losses` and `ods_import_losses`
  on their own therefore build the model (they did for pivot tables already). Only tests call them on their own; the
  server calls `read`.

## Found (proposed for the tracker; not entered, the owner merges the tracker later)

| Size | What | How known |
|---|---|---|
| 3 | `distinct_name` builds the set of taken names on every call, so an import with many named bookmarks is quadratic in them (`name_paragraphs`) | read |
| 3 | `fonts_in` opens a docx or odt once more on every import (outside D2019) | measured (count of openings) |
| 3 | `original_may_go` (copying a document) reads the kept original on the event loop too | read |
| 2 | `test_server_memory_cap.py::test_a_task_that_needs_too_much_is_stopped_…` failed in one of two full server runs on a 2-core machine: the worker capped at 64 MiB died (`BrokenProcessPool`) instead of raising `TooMuchMemory`; alone it passed twice. A flaky test (coding standards §2) | seen once; batch 8 does not touch the pool or the cap |
