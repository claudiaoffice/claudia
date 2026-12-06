---
id: D1853
title: "OpenThesaurus is pinned when a language package is built, not in the lock"
status: current
applies-to: all
date: 2026-12-06
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1853 · OpenThesaurus is pinned when a language package is built, not in the lock

**OpenThesaurus' text export (https://www.openthesaurus.de/export/OpenThesaurus-Textversion.zip) is made anew every
night, so `languages.lock.json` does not pin it by SHA-256 (D1852). Every build that may go online fetches the current
export over https; the build checks that it is OpenThesaurus under the LGPL 2.1 with at least 10,000 groups of
synonyms and no larger than 20 MB, converts it to WN-LMF and has the `wn` package load the result. The export's
SHA-256 is written into the German package (`package.json` and the notice, "pinned: when built"), and the export is
kept with the other sources so that `--offline` builds the same package again.** Every other source stays pinned in
the lock.

**Notes.** The owner's choice of 2026-12-06 ("the pin is created on install of the server"), over pinning an archived
copy (web.archive.org) or Debian's copy of 2016. What it costs: two servers built on different days can have slightly
different German thesauri, and nothing checks the export against a hash known beforehand; the package always says
which file it was built from. Detail: `notes/e17-9-architecture.md`.
