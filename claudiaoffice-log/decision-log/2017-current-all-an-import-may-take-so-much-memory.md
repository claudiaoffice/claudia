---
id: D2017
title: "Reading one file may take 2 GiB of memory; where that cannot be capped, a file may unpack to less"
status: current
applies-to: all
date: 2026-12-03
round: "Bug eater, batch 7 (branch batch-7)"
supersedes: []
superseded-by: []
---

# D2017 · Reading one file may take 2 GiB of memory; where that cannot be capped, a file may unpack to less

**Proposed default of batch 7 (SEC-19), built; the owner may veto the numbers.**

**Rule.** The worker that reads an imported file runs under an address-space limit: what it has when it starts plus
`Hub(import_memory=...)`, 2 GiB by default. A file that needs more is refused in words ("… needs more memory to read than
one file may take on this server"), nothing is made of it, the limit is put back and the worker reads the next file.
Only Linux enforces such a limit. On macOS and Windows a package may unpack to less instead: 64 MiB a part, 256 MiB in all
(Linux keeps 256 and 512 MiB).

**Why.** `check_package` bounds what a file unpacks to, not the model. Measured on 2026-12-03: an xlsx takes about 45 times
the size of its worksheet (10 MiB: 0.6 GiB; 40 MiB: 2 GiB), so a part of 256 MiB would take some 11 GiB. With the limit a
30 MiB worksheet (over a million cells) opens, and one of 120 MiB is stopped after 3 s at 2.2 GiB.

**Notes.** libxml2 has no `MemoryError`: it reports error 2 (`XML_ERR_NO_MEMORY`), which counts as one. A reader killed
outright still ends as a broken worker, as before. The limit is per file: four workers may take four times as much. What
the import *makes* is still handed to the server's own process. Not capped on macOS and Windows, where 64 MiB of worksheet
may still take some 3 GiB.
