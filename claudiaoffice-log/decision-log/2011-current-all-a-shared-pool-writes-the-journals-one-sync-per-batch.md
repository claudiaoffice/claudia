---
id: D2011
title: "The journal is written by a small shared pool of threads, one ordered queue per document, one fsync per batch"
status: current
applies-to: all
date: 2026-11-30
round: "Bug eater, architecture track A1 (branch perf-02-journal-writer): PERF-02"
supersedes: []
superseded-by: []
---

# D2011 · The journal is written by a small shared pool of threads, one ordered queue per document, one fsync per batch

**Decided 2026-11-30** by the owner (PERF-02).

Every edit used to `fsync` the journal on the event loop, so one slow disk stalled every document of the server.

**Rule.** A store seals each journal record on the event loop (the keys never leave the process) and hands its bytes
to the document's queue. A thread of the hub's journal pool (4 threads, started by the first write, stopped by the
hub once every queue is drained) takes a queue when it has bytes, writes everything queued and syncs once; records
that arrive meanwhile form the next batch. There is no batch window and no timer. Positions are the queue's own: one
more for every record queued, never reset (not the journal's sequence number, which packing starts again).

Without a pool, or outside a running event loop (most tests, a store used on its own, `Hub.sweep`), a record is
written and synced inline, as before; a failed inline write raises, so the change did not happen.

**Notes.** Built in `claudia_server/journal_queue.py`, `filestore.py`, `sealed.py` and
`claudia_document_file/journal.py` (`seal_record`, `write_synced`, `drop_unsynced`). The numbers 4 threads,
64 records and 4 MiB (D2014) are to be measured on the owner's NAS volume and on Windows.
