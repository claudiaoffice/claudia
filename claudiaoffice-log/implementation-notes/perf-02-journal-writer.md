# PERF-02 · The journal is written off the event loop

Branch `perf-02-journal-writer`. Architecture track A1 of `notes/bug-eater-queue.md`, first slice. **Status: design agreed
with the owner on 2026-11-30 (Q1–Q15, then Fable's review and the owner's yes to its three changes); go for code given
2026-11-30.** Decisions D2010–D2015 from the bug-eater block D2001–D2100 (no reservation needed).

## Words (kept here, not in the glossary: the owner's rule of 2026-11-30)

- **Durable.** A record is durable once `fsync` has returned for the file it is in: it survives a crash or power loss.
- **Acknowledged.** Told to somebody: the author's response, an event to another person, any frame that carries content.
  The promise of D106, widened: *nothing about an edit is acknowledged before it is durable*.
- **Position.** A per-document counter owned by the queue: one more for every record queued. It **never resets**
  (not `JournalWriter.seq`, which `replace` restarts at 0 on every pack, rewrite and key renewal; the plain
  `JournalStore` has no seq at all).
- **Durable mark.** The highest position that is durable.
- **Gate.** Per hosted document: outgoing frames that carry content wait until the durable mark reaches their stamp.
- **Batch.** The records the writer thread puts down with one `fsync`.
- **Barrier.** A step that reads, swaps or replaces the journal file (pack, rewrite, key renewal, release, sealed copy):
  it drains the queue first.
- **Ephemeral frame.** A frame that carries no edit content (presence, typing, `left`, pings): it passes the gate.

## Scope

Only the journal appends (entries, chat, branch, discard, snapshot lines) of both stores (`SealedStore`, `JournalStore`)
move off the loop. Not in this slice: PERF-06 (packing on the loop), PERF-10, PERF-15, PERF-16, SEC-19, E3.15.

## What happens to one edit

1. `Connection.handle` runs on the loop. **Before dispatch**, a method that writes (`write=True`, `protocol.py`) is
   refused with "the disk is busy, try again in a moment" when the document's queue is over its bound (soft bound, Q13 as
   changed: 64 records or 4 MiB; a request already admitted may overshoot; an empty queue always admits, one record may be
   16 MiB). Nothing is refused inside the store, so no request is left half-applied.
2. `Document._commit` applies the command and calls `store.append_entry`. The store **seals on the loop** (keys never
   leave the process), hands the frame bytes to the document's `JournalQueue`, and returns. `_commit` goes on.
3. Every frame that carries content goes through the gate, **as the text already shaped for its connection** (role
   shaping and the `removed` check happen before the frame is held, so a held `person_removed` is still delivered). It is
   stamped with the queue's position when it is built. One FIFO per connection; ephemeral frames bypass it. **The
   welcome** (`app.py` `_Live.run`, it carries the revision) goes through the gate too.
4. A thread of the shared `JournalThreads` pool (4 threads, started by the first write) takes the queue when it has bytes,
   writes everything queued, `fsync`s once, and reports the new mark with `call_soon_threadsafe` (guarded against a closed
   loop). The gate releases frames up to it. Records arriving meanwhile form the next batch. No timer.
5. **Inline mode.** A queue built without a running loop (most server tests, `Hub.sweep`, the desktop in-process use)
   writes and syncs inline, as today, the way `hub.py` and `heavy_dispatch.py` already fall back.

## Barriers (Q12 as extended)

The drain is inside the barrier, **before its `try`**: `SealedDocuments._pack`, `SealedStore.rewrite`,
`SealedDocuments._change_people` (key renewal: `renewal.py` reads the journal from disk and replaces it under new keys),
`release`, `sealed_copy` (via `_pack`). The thread takes the writer per batch from the store, so a swap at a barrier is
seen without an indirection. A drain failure is a failed sync (below), not a swallowed pack error.

## When a sync fails (Q10)

The whole batch fails. In order:

1. The journal is **truncated to the last durable byte offset** and fsynced (a written-but-unsynced batch is complete and
   CRC-valid; a plain reopen would bring it back).
2. The gate answers every held response of the batch with a refusal "your edit was not saved", drops the held events,
   and the connections are **closed with a new close code that the apps retry on** (not 1013, which
   `web/app/lib/base-session.ts` treats as final). The code and its message go into the protocol and i18n.
3. The `HostedDocument` is **evicted** without packing (the in-memory document is ahead of the disk); the next open
   rebuilds it from file and journal. If that fails, the open fails: no extra "refuse edits" state.
4. Edits that do not come through `handle` (import and setup in `app.py`, `HeavyDispatcher`, render in `containers.py`,
   restore in `hub.py`, the ai's `_call` and `_say`) have no response to refuse: their frames are dropped with the
   batch, the failure is logged, and the eviction covers them. The ai's `_say` must not crash on the new error (it catches
   only `ValueError` today).

## Where it goes

| Where | What |
|---|---|
| `claudia-document-file` `journal.py` | `JournalWriter.append` split into `seal_record(part, payload) -> bytes` (loop) and `write_synced(frames) -> end_offset` (thread); `append` stays as both in a row; a `truncate_to(offset)` for the failure path |
| `claudia-server` new `journal_queue.py` | `JournalThreads` (shared pool, owned and stopped by `Hub` after every queue drained) and `JournalQueue` (position, durable mark, durable byte offset, `submit`, `drain`, `over_bound`, inline mode) |
| `claudia-server` `sealed.py`, `filestore.py` | both `_write`s seal and submit; drains in the barriers listed above |
| `claudia-server` `hub.py` | gate per connection inside `Connection.deliver` / `broadcast` / `_on_event`; the bound check in `handle`; eviction on failure; fix the stale comment at `hub.py:973` |
| `claudia-server` `app.py` | the welcome through the gate; the new close code |
| `web`, `clients/linux`, `clients/neutralino` | the new close code reconnects and says the edit was not saved (translated); check whether the desktop shells reuse the web session |
| `claudia-core` | unchanged apart from the docstring of `DocumentStore.append_entry` |

Dropped from the first draft (Fable): `HostedDocument.durable()` for HTTP routes (no HTTP route hands out content;
download is a socket method and gated like any response), the "refuses edits until it can write" state, the writer
indirection.

## Tests, in the order they are written (TDD, each red for the right reason first)

1. A store whose sync sleeps 50 ms: another document's `ping` answers in under 20 ms (the PERF-02 acceptance).
2. The author's response arrives only after the sync returns (fake sync with a latch).
3. Events to another person arrive only after the sync, in order; presence passes at once.
4. Five edits queued during one sync cost exactly two syncs.
5. A read after an edit that is not durable yet waits for it; with nothing pending it does not wait; the welcome waits.
6. A held `person_removed` still reaches the removed person.
7. A failed sync: the authors are told it was not saved, nobody else hears of it, the journal is cut to the durable offset
   (the unsynced batch is not back after reopen), the connections close with the retry code, the document is evicted
   without packing.
8. The bound: a writing request over the bound is refused before dispatch; an empty queue admits a 16 MiB record;
   another document is unaffected.
9. Barriers with `pack_every=3` and a latched sync, mixed with rewrites and key renewal: stamps never decrease, nothing is
   released early, and reopened from disk every acknowledged edit is there.
10. Shutdown drains every queue; nothing acknowledged is lost; no thread is left; no callback hits a closed loop.
11. Inline mode: the existing synchronous server tests pass unchanged.
12. Web: a socket closed with the retry code reconnects (Playwright).
13. One Gherkin scenario in `specs/document-file/`: when the disk write fails, the person is told the edit was not saved.

## Decisions

- **D2010** Nothing that carries an edit's content leaves the server, not the author's answer, not an answer to a read,
  not the welcome, before the edit is durable; ephemeral frames pass.
- **D2011** The journal is written by a small shared pool of threads, one ordered queue per document, one `fsync` per
  batch, no batch window; positions are the queue's own and never reset.
- **D2012** The document in memory may run ahead of the disk; the gate, per connection and after shaping, holds frames.
- **D2013** A failed sync fails the batch: the journal is cut to the durable offset, the authors are told, the
  connections close with a code the apps retry on, the document is evicted without packing.
- **D2014** A soft bound of 64 records or 4 MiB per document, checked before dispatch for writing requests; an empty
  queue always admits.
- **D2015** Pack, rewrite, key renewal, release and sealed copy drain the queue first, inside the barrier, until PERF-06
  makes them queued steps.

## Still to measure

`fsync` on the owner's NAS volume and on Windows (page-cache behaviour after a failed `fsync` is unknown); the numbers
64 / 4 MiB / 4 threads are adjusted afterwards.
