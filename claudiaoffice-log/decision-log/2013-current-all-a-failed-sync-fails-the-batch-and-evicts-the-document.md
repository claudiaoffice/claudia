---
id: D2013
title: "A failed sync fails its batch: the journal is cut back, the authors are told, the windows reconnect, the document is evicted"
status: current
applies-to: all
date: 2026-11-30
round: "Bug eater, architecture track A1 (branch perf-02-journal-writer): PERF-02"
supersedes: []
superseded-by: []
---

# D2013 · A failed sync fails its batch: the journal is cut back, the authors are told, the windows reconnect, the document is evicted

**Decided 2026-11-30** by the owner (PERF-02, Q10).

**Rule.** When a sync fails, the whole batch fails, and everything queued after it. In order:

1. The journal is cut back to the end of the last synced batch and synced (a written but unsynced record is complete
   and readable, and would come back after a restart).
2. Every held answer becomes the refusal "your edit was not saved" (error code `not_saved`), held events are dropped,
   and every window of the document is closed with the close code 4507, on which the apps connect again and say that
   the last edit was not saved. (1013 is final for the apps.)
3. The document is evicted without packing: in memory it is ahead of its disk. The next open rebuilds it from file and
   journal; if that fails, the open fails. There is no "refuses edits" state.
4. Edits that do not come through a request (import, the heavy formula calls, rendering, restore, the ai) have no
   answer to refuse: their frames are dropped with the batch, the failure is logged and the eviction covers them.

**Notes.** Built in `journal_queue.py` (`NotSaved`), `hub.py` (`Connection.not_saved`, `Hub._lose`),
`protocol.py` (`NOT_SAVED_CLOSE`) and `web/app/lib/base-session.ts`. The desktop shells host the same web session.
