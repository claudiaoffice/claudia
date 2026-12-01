---
id: D2014
title: "A soft bound of 64 records or 4 MiB per document, checked before a writing request is handled"
status: current
applies-to: all
date: 2026-11-30
round: "Bug eater, architecture track A1 (branch perf-02-journal-writer): PERF-02"
supersedes: []
superseded-by: []
---

# D2014 · A soft bound of 64 records or 4 MiB per document, checked before a writing request is handled

**Decided 2026-11-30** by the owner (PERF-02, Q13 as changed).

**Rule.** Before a request whose method writes (`write=True`) is dispatched, the server looks at the document's
queue: while it holds more than 64 records or more than 4 MiB that are not durable yet, the request is refused with "the disk is busy, try
again in a moment" (error code `busy`) and nothing is done. Nothing is refused inside the store, so no request is
left half applied. The bound is soft: a request already admitted may go past it, and an empty queue always admits, so
one record may be as large as the journal allows (16 MiB). Other documents and requests that write nothing are not
affected.

**Notes.** Built in `Connection.handle` and `JournalQueue.over_bound`. The numbers are to be measured (D2011).
