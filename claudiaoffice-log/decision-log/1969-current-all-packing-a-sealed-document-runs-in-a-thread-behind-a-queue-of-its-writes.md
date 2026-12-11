---
id: D1969
title: "Packing a sealed document runs in a thread of its process, and its writes wait in a queue meanwhile"
status: current
applies-to: all
date: 2026-12-06
round: "E3.15 S6, outcomes, render and packing off the loop (questions of #857 with the owner, 2026-12-06; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1969 · Packing a sealed document runs in a thread of its process, and its writes wait in a queue meanwhile

**The pack of a sealed document every 500 changes (D1269), its sealed copy for download and the renewal of its keys
(D1282) run in a thread of the document's own process, not on its loop and not in its worker. The keys stay in that
process, and every write of the document's file stays under the one lock of that process. While such a rewrite runs,
the document goes on answering reads, cursors and presence; its changes wait in a queue in front of it and are
written, in order, once it is done (D1282's queue; D2015's drain still comes first, and a failed drain still evicts the
document, D2013). CODE-19's retry of the file replace on Windows leaves the loop with it, and CODE-19 is closed.
Should the wait reach about a second for documents of a realistic size, changes that go on into a journal of the next
generation become a task of their own.**

**Notes.** Owner, 2026-12-06 (#857, Q9 "Thread", Q10-Q12 yes). Measured on Linux (`pack_journal`, 500 changes, a
2 MB snapshot): a 5, 20 and 50 MB file packed in 184-924 ms in a thread with the loop silent at most 4 ms (zlib, AES
and file I/O release Python's lock), against 353-733 ms of a silent loop when packed on it, and 345-1129 ms in a
worker process. The worker was turned down: it would wait behind the document's export, need a token a pack must never
be refused, write the file outside the process's lock, and be spawned on Windows. D1881 allowed packing in the worker;
it did not require it. Supersedes D1282 in part: renewal no longer runs on the loop.
