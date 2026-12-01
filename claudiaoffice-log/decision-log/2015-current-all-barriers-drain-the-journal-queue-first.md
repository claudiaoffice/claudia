---
id: D2015
title: "Pack, rewrite, key renewal, release and sealed copy drain the queue first, inside the barrier"
status: current
applies-to: all
date: 2026-11-30
round: "Bug eater, architecture track A1 (branch perf-02-journal-writer): PERF-02"
supersedes: []
superseded-by: []
---

# D2015 · Pack, rewrite, key renewal, release and sealed copy drain the queue first, inside the barrier

**Decided 2026-11-30** by the owner (PERF-02, Q12 as extended).

**Rule.** A step that reads, swaps or replaces the journal file first waits until every record queued for it is
durable: packing, a redaction's rewrite, the key renewal of a role change or a removal, the release of a document and
the sealed copy (through packing). The drain sits inside the barrier, before its `try`, so a drain that fails is a
failed sync (D2013), not a packing error that is logged and swallowed. The writing thread takes the store's writer for
every batch, so a writer swapped at a barrier is seen without an indirection. This holds until PERF-06 makes these
steps queued steps of their own.

**Notes.** Built in `sealed.py` (`_pack`, `rewrite`, `_change_people`, `release`) and `filestore.py`. Beyond the
note's list, and for the same reason: the plain store's `rewrite` and `release`, and `SealedDocuments._is_empty`,
which reads the journal before a document whose only person leaves is deleted.
