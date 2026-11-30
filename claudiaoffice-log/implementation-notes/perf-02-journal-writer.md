# PERF-02 · The journal is written off the event loop (design, draft of 2026-11-30)

Branch `perf-02-journal-writer`. Architecture track A1 of `notes/bug-eater-queue.md`, first slice. **Status: design agreed
question by question with the owner on 2026-11-30 (Q1–Q15); not yet reviewed as a whole; no code.** Decisions proposed
below take D2010 on from the block D2001–D2100.

## Words (kept here, not in the glossary: the owner's rule of 2026-11-30)

- **Durable.** A record is durable once `fsync` has returned for the file it is in: it survives a crash or power loss.
- **Acknowledged.** Told to somebody: the author's response, an event to another person, any frame that carries content.
  The promise of D106, widened: *nothing about an edit is acknowledged before it is durable*.
- **Position.** The number of the last record queued for a document's journal (`JournalWriter.seq`). Grows by one per record.
- **Durable mark.** The highest position that is durable.
- **Gate.** The one place per hosted document where outgoing frames wait until the durable mark reaches their position.
- **Batch.** The records the writer thread puts down with one `fsync`.
- **Barrier.** A step that needs the journal file to itself (pack, rewrite, release): it waits for the queue to drain.

## Scope

Only the appends of the journal (entries, chat, branch, discard, snapshot lines) move off the loop. Not in this slice:
PERF-06 (packing on the loop), PERF-10 (what-if outcomes), PERF-15 and PERF-16 (exports), SEC-19 (memory cap of the import
worker), the module workers of E3.15. They plug into the same seam later and keep their own tests.

## What happens to one edit

1. `Connection.handle` runs as today, on the loop. `Document._commit` applies the command in memory and calls
   `store.append_entry`.
2. The store **seals and numbers the record on the loop** (cheap; keys never leave this process) and puts the finished bytes
   on the document's `JournalQueue`. It returns at once with the record's position. `_commit` goes on: log, events, response.
3. Every frame the document sends (the response, events to others, answers to reads) goes through the gate, stamped with the
   queue's position at the moment it was built. If that position is above the durable mark, the frame waits in the gate's
   FIFO (positions only grow, so one FIFO per document keeps every connection's order). With nothing pending a frame goes
   straight out.
4. A thread of the shared `JournalThreads` pool takes the document's queue when it has bytes, writes **everything that
   is queued**, calls `fsync` once, and reports the new durable mark to the loop (`call_soon_threadsafe`). The gate releases
   the frames up to that mark. Records that arrived during the sync form the next batch. There is no timer.

## Where it goes

| Where | What |
|---|---|
| `claudia-document-file` `journal.py` | `JournalWriter.append` is split into `seal_record(part, payload) -> (position, frame_bytes)` (loop) and `write_synced(frames)` (thread: write, flush, fsync). `append` stays as both in a row, for every caller that is not the server |
| `claudia-server` new `journal_queue.py` | `JournalThreads` (shared, 4 threads by default, started by the first write, stopped by `Hub` after every queue drained); `JournalQueue` (one per open document: `submit`, `position`, `durable`, `drain`, the bound of Q13) |
| `claudia-server` `sealed.py`, `filestore.py` | `SealedStore._write` and `JournalStore._write` seal on the loop and `submit`; `pack_journal`, `rewrite_journal` and `release` call `queue.drain()` first. Both stores share the one queue code |
| `claudia-server` `hub.py` | `HostedDocument` owns the gate (`DurableGate`); `Connection.deliver`, `HostedDocument.broadcast` and `_on_event` send through it; `HostedDocument.durable()` is awaited by the HTTP routes that hand out content |
| `claudia-core` | **Unchanged**, apart from the docstring of `DocumentStore.append_entry` (returns when handed over, not when on disk) |

## When a sync fails (Q10)

The whole batch fails. The gate answers every held request frame of the batch with an `internal`-class refusal whose
message says the edit was not saved, drops the held events (nobody else saw them), and closes the document's connections.
The document is reloaded from its journal (`JournalWriter.open` cuts a half-written last record, as after a crash). If the
reload also fails, the document refuses edits until the server can write again. `Document._commit`'s undo stays for the
failures that are still synchronous (a record too large, no key).

## Bound (Q13)

A document may have 64 records or 4 MiB queued. Past that a request that would add a record is refused at once with "the
disk is busy, try again in a moment" (nothing queued, the loop not blocked); the numbers change after the NAS measurement.

## Tests, in the order they are written (TDD, each red for the right reason first)

1. A store whose sync sleeps 50 ms: another document's `ping` answers in under 20 ms (the PERF-02 acceptance).
2. The author's response arrives only after the sync returns (a fake store with a latch).
3. Events to another person arrive only after the sync, in order.
4. Five edits queued during one sync cost exactly two syncs.
5. A read made after an edit that is not durable yet waits for it; with nothing pending it does not wait.
6. A download, export, render and search of the document wait for the mark.
7. A failed sync: the authors are told it was not saved, nobody else is told anything, the document equals its journal
   afterwards, the connections are closed; a failed reload makes the document refuse edits.
8. The bound: past 64 records the request is refused, another document is not affected.
9. Barriers: edits mixed with packs, rewrites and releases at random; reopened from disk, every acknowledged edit is there.
10. Shutdown drains every queue; nothing acknowledged is lost; no thread is left.
11. One scenario in `specs/document-file/` (Gherkin, the owner's decision of 2026-11-30): when the disk write fails the
    person is told the edit was not saved.

## Decisions proposed

- **D2010** Nothing about an edit, not even the author's own answer and not an answer to a read, leaves the server before the
  edit is durable (D106 widened to reads and downloads).
- **D2011** The journal is written by a small shared pool of threads with one ordered queue per document; one `fsync` per
  batch, no batch window.
- **D2012** The document in memory may run one batch ahead of the disk; the gate, not the document, holds the frames back.
- **D2013** When a sync fails, the batch fails as a whole, the document is reloaded from its journal and its connections close.
- **D2014** A document queues at most 64 records or 4 MiB; past that requests are refused as "busy".
- **D2015** Pack, rewrite and release wait for the queue to drain until PERF-06 turns them into queued steps.

## Assumptions to check before code

- The apps reconnect when the server closes their socket (Q10); to be read in `web`, `clients/gtk` and `clients/neutralino`.
- `os.fsync` on Windows and on the owner's NAS volume: the measurement script is still to be written and run by the owner.
- Tests that read the journal file right after an edit need a `flush()` helper in their fixture.
- `pack_journal` swaps `held.store.writer`; the queue must hold the writer through one indirection so a swap is seen.
