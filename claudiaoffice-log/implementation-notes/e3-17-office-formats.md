# E3.17 · One office format interface; import and export on the worker pool

Branch `e3-17-office-formats`, decisions D1820–D1824. Story: `Projects/claudia-office/_tasks/e3.17-…`. Spec:
`specs/document-file/office-files-without-waiting.feature`. Grilled with the owner on 2026-12-01 (architecture review
of the same day, candidate 1).

## Where things are

```mermaid
classDiagram
direction TB
class OfficeFormat { <<interface>> name, app, content_type; read(data) Reading; write(job) Exported; fonts_in(data) }
class FormatTemplate { <<abstract>> write(job); _read; _fresh; _export_losses; _patch; _unwritten; _embed }
class ExportJob { state; revision; info; fonts; stays_here; rasterise; kept: Kept; not_patched; options }
OfficeFormat <|.. FormatTemplate
FormatTemplate <|-- DOCX
FormatTemplate <|-- ODT
FormatTemplate <|-- XLSX
FormatTemplate <|-- ODS
FormatTemplate <|-- PPTX
FormatTemplate <|-- ODP
class office_formats { FORMATS; export_file(fmt, job) ⟵ worker }
class office_export { export_job(ctx, …) ⟵ loop; export_later(ctx, …) Later; Exports; answer_of }
class Later { work; settle; leaves; method }
class Connection { handle(raw); _answer_later; _finish_late }
office_formats --> OfficeFormat
office_export --> ExportJob
office_export --> Later
Connection --> Later
```

* **claudia-office-io** (new; between claudia-opc-io and claudia-odf-io): `OfficeFormat`, `FormatTemplate` (D1821),
  `ExportJob`, `Kept`, `Exported`, `Reading`, and `Loss`, `LossLog`, `unwritten_changes`, `NOT_WRITTEN`,
  `DocumentInfo` moved from claudia-odf-io.
* **Adapters**: `claudia_composes_io/office.py` (DOCX, ODT, `TextOptions`), `claudia_computes_io/office.py` (XLSX,
  ODS), `claudia_creates_io/office.py` (PPTX, ODP). Each fills the template's steps with its package's own functions.
* **Server**: `office_formats.py` (the registry and the worker's `export_file`), `office_export.py` (the job, the late
  export, one export at a time), `formats.py` (sniffing and `import_state` through `read`), `protocol.py` (`late=True`,
  `Later`, `refusal_of`, `answered`), `hub.py` (`Connection._answer_later`, `HostedDocument.workers` and `.exports`),
  `rasterise.py` (`SvgRasteriser`), `i18n.py` (`Message.__getnewargs__`), `uploads.KINDS` (the Open page's names).
* **Web**: `BaseSession.exportOffice` flushes the typed words first (CODE-150); `ExportFormatDialog` says the file is
  being made (`data-testid=export-making`, in the status region).

## How an export goes

1. `export_office` (late) → `export_later`: takes the person's turn (`Exports`), builds the `ExportJob` on the loop
   (state 4 ms, annotations 7 ms for 5,000 paragraphs), returns a `Later`.
2. `Connection.handle` sees the `Later` and runs `_finish_late` as a task; the request frame is answered later, other
   frames are answered meanwhile.
3. The work submits `export_file(fmt, job)` to the pool; `PoolBusy` → `busy`, `BrokenProcessPool` → `internal`.
4. When it is done: the turn is given back (always), and if the window is still there the answer goes out and the
   export is recorded (D1823).

## Different from what was agreed (please check)

* **A third operation, `fonts_in`.** The server's `original_may_go` (a kept original may not leave with a copy of the
  document when it carries a font that stays here) needs the fonts a file carries without reading it all.
* **A3 refined (D1821).** No adapter names its document-wide losses: a patched file reports, of what a new file would
  lose, what the document loses now beyond what it lost as imported. Same result, nothing to list per format.
* **The kept original is read on the loop** (`ctx.original()`, as before), not in a thread: the sealed store's
  thread-safety was not checked. The budget test of a kept workbook passes with it.
* **One spec step reworded**: "Ann sees Ben's words in her text before her file is saved" is "… at once": the worker
  made the 5,000-paragraph file before Ben had typed ten letters, so "before" was a race. The 50 ms test is the guard.
* **The CODE-109 scenario** names a footnote, not a comment: the fixture `odt/rich-paragraph` has a footnote.
* **The Examples of "A file changed in place and a file written anew say the same …"** name what the test builds:
  a draw Excel has no formula for (xlsx, ods) and a planned time (pptx, odp), instead of a slide's text box typed by
  two people and an agenda, which are much harder to build in a test.
* **One test removed**: `test_a_patched_ods_download_carries_what_the_patch_itself_lost` replaced the server's
  patch function with `monkeypatch`, which cannot reach a worker process; the rule is the template's now and is tested
  at the format (`test_a_kept_odt_says_what_went_with_a_paragraph_that_was_deleted`).
* **`export_annotations`** (composes) tests the cheap conditions first: it was quadratic in `name_is_fixed`'s lookups
  (0.4 s on the loop for 5,000 paragraphs).

## Assumptions

* The AI and the previews (`what_if_apply`, `as_of`, `as_planned`) never call `export_office`: it is in none of their
  method lists. A late method called that way would answer a `Later`.
* A hosted document without the server's pool (built by hand in tests) makes the file in a thread.
* `Import` of a kept file always has its SHA-256; when not, the original counts as not the imported file.

## Tests

* `packages/claudia-server/tests/test_office_formats.py` (seam 1): CODE-107, A3 over the six formats, CODE-109, the
  patch-or-anew rules, fonts carried either way, a font that stays here, the revision.
* `test_server_export_offload.py` (seam 2): late answer and its record, one at a time, a full pool, a dead worker, the
  revision, a window that is gone; the budgets with the real pool for docx, kept xlsx and kept ods (must-not-break
  E3.17). They measure time, which §2 keeps out of tests and §14 asks for: a busy CI may make them flaky (PROC-66).
* `test_server_reaches_formats_through_one_interface.py` (A2), `test_server_rasterise.py` and `test_server_i18n.py`
  (what travels to a worker), `web/tests/text-session.test.ts` (CODE-150).
* `tests/e2e/specs/test_office_files_without_waiting.py`: the four @core scenarios (Chromium).

## Code review (2026-12-02)

Fixed: an import cycle (`imported.py` holds `import_of` and `original_may_go` now); the template's `try` covers
the whole patched path (a failure outside the patch writes a new file, it is not an internal error); computes and
creates check the document is theirs again before exporting; `OdfFonts` holds the font steps of odt, ods and odp once;
the ods budget, the unchanged cell and the full pool's "nothing made" are tested.

## Open

* **CODE-149** needs the owner's decision: D411 keeps a kept docx's `docProps/core.xml` as the file had it; SEC-31
  asks the same of a viewer's export.
* **UX-113**, a progress bar for an export.
* Import's one pass (Q16) is one call of `OfficeFormat.read` now, but each format still parses the file twice inside
  (`*_to_*` and `*_import_losses`); making each reader one pass is per-format work not done here.
