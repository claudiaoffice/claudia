---
id: D2021
title: "An import reads its file once, for the model and what the model does not show"
status: current
applies-to: all
date: 2026-12-04
round: "Bug eater, batch 8 (branch batch-8)"
supersedes: []
superseded-by: []
---

# D2021 · An import reads its file once, for the model and what the model does not show

**Agreed with the owner (2026-12-04, "fine with the fix suggestions"); built in batch 8 (PERF-18).**

**Rule.** Each office format reads a file once: one reading gives both the model and the losses (what the model does not
show). `OfficeFormat.read` goes through that reading (`read_docx`, `read_odt`, `read_xlsx`, `read_ods`, `read_pptx`,
`read_odp`), and so do the format's model reader on its own (`docx_to_text` …) and its list of losses on its own
(`docx_import_losses` …). The three cannot drift apart, because they share the same steps. A new format follows the
same rule.

**Why.** Each `_read` called the reader and then the losses, and each opened, checked and parsed the package again. For
xlsx and ods the losses also built the sheets, their looks and their objects a second time, and for pivot tables a
whole second model. The second pass was 34–50 % of an import (measured on `test-documents`, 2026-12-04).

**Not in this rule.** The fonts a file carries (`fonts_in`) are still read on their own. They are read from a kept
original too, when it is patched, and they are a reading of the package, not of the model.

**Tests.** `tests/test_one_reading_per_import.py` (every test document: `read` gives what the two give alone);
`tests/test_import_reads_once_performance.py` (`read` opens the package no more often than the model and fonts alone).
