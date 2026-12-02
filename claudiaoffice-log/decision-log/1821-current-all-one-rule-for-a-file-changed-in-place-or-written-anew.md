---
id: D1821
title: "`FormatTemplate` decides once for every format whether the kept original is changed in place, the fonts it carries, and what it says it does not hold"
status: current
applies-to: all
date: 2026-12-02
round: "One office format interface; import and export on the worker pool (E3.17, branch e3-17-office-formats)"
supersedes: []
superseded-by: []
---

# D1821 · `FormatTemplate` decides once for every format whether the kept original is changed in place, the fonts it carries, and what it says it does not hold

**Settled by the owner on 2026-12-01 (grilling Q4, Q6, A3); the rule of the losses refined while building it.**

* **`write` decides.** A kept original (D441) is changed in place unless the caller gives a reason not to (descriptions
  written as comments), it is not the file that was imported ("the kept file is missing"), it carries a font that may
  only stay on this server (D1059), or the patch cannot take the edits; each time a new file is written and its losses
  end with `not-patched` and the reason. Either file carries the kept fonts where its format can (D1048).
* **One rule for what a file says it does not hold:** what it does not hold of the document as Claudia shows it. A new
  file says what the format's export losses say. The original changed in place keeps whatever it held that Claudia
  does not show, so it says what the edits added to that: what the patch itself could not keep, what changed in a part
  the patch has no place for, and of what a new file would lose, as much as the document loses **now** beyond what it
  lost **as it was imported** (each kind with the count it grew by). Where two of these count the same thing, the
  larger count. A cell nobody changed keeps the original's own formula and is not counted.
* **A3 was "each adapter names its document-wide losses";** the difference between now and as imported gives the same
  for every format with nothing to list, so no adapter names any.

**Why.** The same document said different things depending on whether an original was kept (CODE-107, CODE-109): a
kept docx, odt or xlsx did not say what its edits could not hold (red under the old rule in `test_office_formats.py`).
