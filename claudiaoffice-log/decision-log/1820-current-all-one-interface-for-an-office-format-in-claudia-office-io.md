---
id: D1820
title: "An office format is one `OfficeFormat` (read, write, fonts_in) in the new package claudia-office-io; the server reaches the formats only through it"
status: current
applies-to: all
date: 2026-12-02
round: "One office format interface; import and export on the worker pool (E3.17, branch e3-17-office-formats)"
supersedes: []
superseded-by: []
---

# D1820 · An office format is one `OfficeFormat` (read, write, fonts_in) in the new package claudia-office-io; the server reaches the formats only through it

**Settled by the owner on 2026-12-01 (architecture review candidate 1; grilling Q1, Q4, Q5, A1, A2).**

* **Six formats, one interface.** docx, odt, xlsx, ods, pptx and odp are each an `OfficeFormat`: `read(data)` gives
  the model, what of the file it does not show and the fonts the file carries; `write(job)` gives the file and what
  it does not hold; `fonts_in(data)` the fonts a file carries (a kept original may not leave a server with a font that
  must stay there, D1059, without reading the whole file). Claudia's own export and print/PDF are not office formats.
* **Where.** The interface, the shared rules (D1821), the job and the results, and `Loss`, `LossLog`,
  `unwritten_changes` and `DocumentInfo` (moved from claudia-odf-io) are the new package **claudia-office-io**,
  between claudia-opc-io and claudia-odf-io. The adapters are their apps' io packages' (`claudia_composes_io.DOCX`...).
  The server's registry is `office_formats.FORMATS`. Turned down: the shared part in claudia-core (a kernel of
  documents and commands, not of files) or in claudia-odf-io (the wrong name for Word and Excel).
* **The format's own functions stay the io packages' business** (`text_to_docx`, `apply_edits_to_xlsx`,
  `*_export_losses`...): their own tests use them (2,627 calls in 66 files, not moved), the server may not; a test
  says so (`test_server_reaches_formats_through_one_interface.py`).

**Why.** Each format was six loose functions and each app wired them by hand, and the wiring drifted: the patch of a
kept odt threw away what it lost (CODE-109), the patch of a kept file never said what a new file would (CODE-107).
