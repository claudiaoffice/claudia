---
id: D1886
title: "A supervisor restarts a document process that dies or hangs, and stops after three deaths in five minutes"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1886 · A supervisor restarts a document process that dies or hangs, and stops after three deaths in five minutes

**The main process watches every document process. When one dies, its windows are closed with the new close code
4512, which the apps do not treat as final: they connect again and say that the document was restarted and their work is
kept; the document comes back from its journal. Nothing that was acknowledged is lost (D2010); pending keys, presence,
locks and render jobs are. A document whose loop has not answered a heartbeat for 5 seconds is logged; after 120 seconds
it is killed and restarted (both in Server settings). After three deaths in five minutes the document stays closed: its
hello is refused with a final "this document cannot be opened right now; the administrator has been told", and an
administrator can open it again. Every document process and every helper runs under a memory cap (`RLIMIT_AS`, the way
`memory_cap.py` already holds an import to 2 GiB, D2017; in Server settings).**

**Notes.** Owner, 2026-12-04 (Q6, Q7', Q8, Q10, Q16). The heartbeat does not time computations: it notices a loop that
does not answer at all. Once packing and outcomes are off the loop (#615, #616) a stall over a second is a bug, and the
kill limit is lowered; until then a large document may take long legitimately. Three deaths in five minutes also catches
a journal entry that crashes every replay. The administrator's page for document processes is a slice of its own,
screens first; the log has it from the start. SEC-19's cap on reading a file (D2017, `memory_cap.py`) stays as it is and runs in the helper; this decision
adds a cap on the whole process.
