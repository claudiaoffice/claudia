# Implementation note: bug eater, batch 11

Written 2026-12-10, branch `batch-11` (from `main` at `79d674b9`; `backlog` had nothing `main` lacked). The owner
chose batch A, "an office file is read once", from the proposal of the same day, with the rule that whatever AR-22
(what the server and the window count as a change) or E11.11 (PR #84, one door for requests, which rewrites `hub.py`)
touch is left to that work. No item needed a decision; no decision number was taken. One commit per item, its message
starting with the ID.

| Item | Cause | Why it escaped | Change | Tests seen red |
|---|---|---|---|---|
| PERF-24 | `FormatTemplate.read` asked `fonts_in` for the fonts, which unpacked the file again (docx, odt, ods, odp) | test passed but wrong: the PERF-18 guard counted the fonts' opening as allowed | `FormatTemplate._read` gives the whole `Reading`; the docx reader takes the fonts from the package python-docx opened (`_docx_package.PackageParts`, parts looked up only when asked), the OpenDocument readers from the parts they unpacked (`docx_fonts_in`, `odf_fonts_in`) | `test_import_reads_once_performance.py` (4 == 2 openings for docx, odt, ods, odp) |
| PERF-31, first half | `sniff` and `file_details` (or `export_made`) each opened the upload as a zip | missing test | `zip_of` opens it once; the probes take the open zip | `test_server_upload_reads_once.py` (2 == 1) |
| PERF-25 | `original_may_go` read and decrypted the kept original on the event loop before a download | missing test | it takes the import and the fonts that stay here at once and reads the original when called; `download_claudia` calls it in a thread inside its late work, as an export does (D2022) | `test_server_this_server_fonts_stay.py`: the original read on the loop |
| PERF-23 | `distinct_name` built the set of taken names on every call; four loops called it once per name | missing test | `claudia_core.TakenNames` keeps the keys of the names taken; the bookmarks of an import, the titles of headings (`paragraph_names`), the bibliography's names and a presentation's file names use it | `test_text_import_performance.py`: 3.6 times the work for twice the bookmarks |
| #902 | The flaky test asked for the turn while the writer thread might already have failed the sync | test passed but wrong (thread timing) | the test's sink holds the bad write until the turn is queued | forced order in a scratch script: `NotSaved` raised outside `pytest.raises` |
| CODE-151 | Already fixed by `bf0b5fcf` (E3.15 S5, D1882) | missing test | a test that a full pool's refusal says "busy" and the same upload goes in at the second try | red with the `PoolBusy` branch of `_read_upload` taken out |

**PERF-31 was smaller than logged.** The upload is opened twice now, not three times (the app's own check had gone
since). Its second half, a late answer encoded twice (`_finish_late` and `deliver` in `hub.py`), is left for after
E11.11 is merged, which rewrites that code.

**PERF-23 fixed the same cause in three more places.** The import's bookmarks were the item; `paragraph_names` (which
works a heading's name out on every call of `named_things`), the bibliography and the names of a pptx or odp file
called `distinct_name` the same way, once per name with the list of names so far.

**API.** claudia-opc-io 0.6.0 (`docx_fonts_in`), claudia-odf-io 0.11.0 (`odf_fonts_in`), claudia-office-io 0.3.0
(`FormatTemplate._read` gives a `Reading`: breaking for a format of one's own), claudia-core `TakenNames` (under
*Unreleased*, as the package's other changes since 0.38.0).

## The code review (`code-review`, two axes)

Fixed:

- **A kept original that cannot be read by the time a download is made stays** (spec review). The original is now
  read later than the request; a document let go in between gives none, and the old rule ("none: it may go") would
  then let an original nobody looked at for fonts that stay here leave. `original_may_go_later` (renamed: it gives the
  answer to call, not the answer) says no; a test holds it.
- `probe` turns an unknown file into 415 in one place (`UnknownFormat` around the opening and `sniff`), not two.
- `TakenNames.add` is gone (its one caller gives the names to the constructor); `TakenNames` sits with the other
  names in `__all__`.
- The changelogs of claudia-opc-io and claudia-odf-io: the new version takes in what was under *Unreleased*, which
  ships with it, instead of a dated entry below it.

Left, with the reason:

- **The PERF-23 guard counts `name_paragraphs`, not a whole import** (spec review), so that the rest of the import
  does not water down the share that grows too fast: it was 3.6 times the work for twice the bookmarks, red against
  2.3. A guard over a whole import of a bookmarked file was not tried. The import-level guards of PERF-21 stay.
- **Scope beyond the acceptance** (PERF-23's three other loops, PERF-24's ods and odp): the same cause in the same
  code, fixed once; the template change is what makes the docx and odt fix possible without a second path.
- **The docx fonts are read without `check_package`** (spec review): python-docx has unpacked the whole package by
  then, and the server's import checks the limits before any reader runs (`import_within`).
- **An error of `fonts_in` on the original is raised in the download's late work**, not by the handler: the window
  gets an error either way.
- **claudia-core has no new version**: `TakenNames` is under *Unreleased*, as every change since 0.38.0.
- **`FormatTemplate.read` only calls `_read`** now: kept as the interface with its docstring, `_read` as what a format
  fills in.
- **Commit subjects are not in the imperative, and the author is not "claudia guy"** (coding standards §10): the house
  habit of every batch, as in batch 10.
