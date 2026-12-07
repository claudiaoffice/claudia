---
id: D1895
title: "A document whose process died comes back when its windows do; every end the server did not ask for is a death"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S4 (#708; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1895 · A document whose process died comes back when its windows do; every end the server did not ask for is a death

**Nothing starts by itself: a document process that dies closes its windows with 4512 (`RESTARTED_CLOSE`), the apps
connect again, and the first hello starts the next process once the dead one is reaped; it comes back from its journal.
A hello that meets a death while it comes in is refused with `restarted` and the same close code, and the apps try
again. A death is every end the main process did not ask for: the link closing before the process said it let go of
its document, a signal or an exit code, the watchdog's kill, the memory cap, a crash while opening or replaying. Being
unloaded when idle, making room for another document and the server stopping are not. The apps say: "The document was
restarted on the server. Everything that was saved is there; your last change may not have been."**

**Notes.** Owner, 2026-12-04, Q1, Q2 and Q6 of #708 (yes to the recommendations). A document nobody comes back to is
not started again: it would only hold memory, and a journal that crashes every replay would crash with nobody there.
Because the next process waits for the dead one to be counted, a crash that repeats on every hello reaches the limit
of D1896 instead of going round. Pending keys, presence, locks and render jobs are lost with the process (D1886); every
acknowledged edit is in the journal (D2010).
