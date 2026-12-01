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

## Built (2026-11-30, branch `perf-02-journal-writer`)

**What was built.**

| Where | What |
|---|---|
| `packages/claudia-document-file/src/claudia_document_file/journal.py` | `JournalWriter.seal_record` (loop) and `write_synced` (thread, one `fsync`); `append` is both in a row; `durable_end` and `drop_unsynced()` for the failure path |
| `packages/claudia-server/src/claudia_server/journal_queue.py` | `JournalQueue` (position, durable mark, `submit`, `drain`, `over_bound`, listeners, inline mode), `NotSaved`, `journal_threads()` (the pool), the bound `BOUND_RECORDS` / `BOUND_BYTES` |
| `packages/claudia-server/src/claudia_server/filestore.py`, `sealed.py` | both `_write`s submit to the queue (the sealed store seals first); both stores are the queue's sink; drains in `_pack`, `rewrite` (both stores), `_change_people`, `release` (both providers), `_is_empty` |
| `packages/claudia-server/src/claudia_server/hub.py` | the gate per connection (`Connection.deliver`, `release`, `is_ephemeral`), `HostedDocument.journal_position` / `journal_full` / `not_saved`, the bound check in `Connection.handle`, `Hub.journal_threads`, `Hub._lose` (eviction without packing), the stale comment in `_unload_idle` |
| `packages/claudia-server/src/claudia_server/app.py` | the welcome through the gate; `_Live._hang_up` closes a socket with a code after the frames queued for it |
| `packages/claudia-server/src/claudia_server/protocol.py` | `NOT_SAVED_CLOSE` (4507), the error codes `busy` and `not_saved`, `MethodTable.writes` |
| `packages/claudia-server/src/claudia_server/ai.py` | `_say` does not fall over on `NotSaved` |
| `web/app/lib/protocol.ts`, `web/app/lib/base-session.ts` | 4507 is not final: the window says "Your last edit was not saved …" (a warning) and connects again |
| `po/` | the three new sentences, German translations, the compiled catalogues |
| `packages/claudia-core/src/claudia_core/store.py` | the docstring of `DocumentStore.append_entry` only |

**The desktop shells reuse the web session.** `clients/linux` (WebKitGTK) and `clients/neutralino` show the web app; their
own code speaks to the server only over HTTP (`/api/docs`, to check a server), never over the document's WebSocket.
The new close code needs nothing of their own.

**Tests, in the order of the list.** All in `packages/claudia-server/tests/test_server_journal_writer.py` unless named.

| # | Test | Red, for this reason | Why it escaped |
|---|---|---|---|
| 1 | `test_a_slow_disk_under_one_document_does_not_hold_up_another` | the ping took 52.9 ms: the 50 ms sync ran on the loop | missing test (the acceptance was written in the tracker, never as a test) |
| 2 | `test_the_authors_answer_waits_for_the_sync` | answered before the edit was on disk (no gate) | missing test (inline, the answer could only come after the sync) |
| 3 | `test_the_others_hear_of_an_edit_after_its_sync_in_order_and_presence_at_once` | Ben had the `command` events before the sync | missing test |
| 4 | `test_edits_queued_during_one_sync_are_written_with_the_next_one` | green at once: the writer's loop built for test 1 takes all that waits | missing test |
| 5 | `test_a_read_waits_for_the_edit_before_it_and_does_not_wait_without_one`, `test_a_window_that_opens_while_an_edit_is_not_on_disk_is_welcomed_after_it` | the read: green with the gate of test 2; the welcome: red ("welcomed before the edit was on disk") with the welcome sent around the gate | spec gap (the welcome tells the revision; no rule said so) |
| 6 | `test_a_person_removed_while_an_edit_waits_for_its_sync_is_still_told` | green at once (the gate holds frames after shaping); red when the removed check is moved behind the gate | spec gap |
| 7 | `test_a_failed_sync_tells_the_author_closes_the_windows_and_evicts_the_document`, `test_the_ai_does_not_fall_over_when_what_it_says_cannot_be_saved` | no answer ever came (held for good); the ai raised `NotSaved` | spec gap (D106 never said what a failed sync does once it is off the loop) |
| 8 | `test_a_writing_request_over_the_bound_is_refused_before_it_is_handled_and_only_in_its_document`, `test_an_empty_queue_admits_a_record_larger_than_the_bound` | 99 was applied: nothing bounded the queue | missing test |
| 9 | `test_barriers_drain_first_and_every_acknowledged_edit_survives[nothing_more, redact_latest, renew_keys]`, `test_the_plain_store_writes_what_is_queued_before_a_redaction_writes_its_journal_anew`, `test_a_document_whose_only_edit_still_waits_for_its_sync_is_not_taken_for_empty` | "record 1 cannot be opened": a record sealed under the old keys landed in the renewed journal; each drain removed on its own turns its case red | test passed but wrong at first: a redaction writes the journal anew from memory and healed what an earlier barrier had lost, so one mixed sequence proved nothing; one barrier per run now |
| 10 | `test_stopping_the_server_writes_every_queue_and_leaves_no_thread`, `test_a_record_queued_after_the_pool_stopped_is_written_where_it_was_made` | green at once; red without the pool's shutdown or the release's drain. The stopped pool: `RuntimeError` | missing test |
| 11 | the unchanged synchronous suite (2282 tests), and `test_without_a_loop_a_failed_write_raises_the_change_did_not_happen_and_the_next_one_is_kept[plain, sealed]` | the failed chat message came back after a restart (written, flushed, not synced) | missing test: an old bug, fixed here (see Deviations) |
| 12 | `web/tests/session.test.ts` "says that the last edit was not saved, and connects again …", and the last step of 13 in Chromium | no notice on 4507 | missing test |
| 13 | `claudiaoffice-log/specs/document-file/not-saved.feature` (`@core`), bound in `tests/e2e/specs/test_not_saved.py` on a server whose disk fails on order (`tests/e2e/disk/sitecustomize.py`) | against the server before PERF-02 she is told "internal server error" | spec gap |

Also: `test_a_failure_heard_after_the_document_was_let_go_and_opened_again_leaves_the_new_one_alone` (found in review).

**Deviations from the design, and why.**

1. *`truncate_to(offset)` became `JournalWriter.drop_unsynced()`, and the queue keeps no byte offset.* A barrier swaps
   the writer (packing, renewal, rewrite); an offset kept by the queue would belong to the old file and could even lie
   past the end of the new one. Each writer knows where its own last sync ended (`durable_end`) and which record that
   was, so it cuts there and numbers on from it (the inline mode goes on writing). The plain store does the same with
   its own handle.
2. *`JournalThreads` is not a class of its own:* `journal_threads()` gives a standard `ThreadPoolExecutor` (threads
   start with the first batch, `shutdown` joins them). The hub owns one, as it owns its `WorkerPool`; a server of
   several apps has one per app (3 × 4 threads).
3. *The inline mode is decided per record, not when the queue is built.* The stores are built in a worker thread
   (`Hub.open` calls `provider.open` through `asyncio.to_thread`), so "built without a running loop" would be every
   queue; and the existing tests open with `asyncio.run(hub.open(...))` and edit afterwards without a loop. A record
   is written inline when the hub gave the queue no pool or the thread that queues it runs no event loop.
4. *The answer to the `ping` method waits like every answer.* It tells the revision, which is why the welcome waits
   (D2010); "pings" among the ephemeral frames is read as the WebSocket's own keep-alive pings, which never reach the
   hub. `joined` passes like `left`. Every answer waits, errors and the `busy` refusal too, so a window gets its
   answers in the order of its requests.
5. *More barriers than listed:* the plain store's `rewrite` and `FileProvider.release` (same reason as the sealed
   ones), and `SealedDocuments._is_empty`, which reads the journal before the document of a person who leaves alone is
   deleted (without the drain an edit not yet written made a document look empty).
6. *A window is closed after the frames queued for it* (`_Live._hang_up` waits for the outgoing queue), so the
   refusals reach the page before the close; a client too slow for its queue (1013) is not waited for.
7. *Fixed on the way:* a journal write whose `fsync` failed left its record in the file, written and flushed, so a
   refused change came back after a restart (both stores, before PERF-02 too). The inline mode cuts it back now.

**Assumptions.**

- The ephemeral frames are exactly: the events `joined` and `left`, and `ephemeral` events of kind `presence` and
  `typing`. Everything else, `person_removed`, `role_changed`, `render_result` and the restore events included, waits.
- A failed sync refuses every held answer with "your edit was not saved", also the answer to a read and the welcome
  of a window that was opening (the design's "every held response").
- After a 4507 the app reloads the document from the server, as after any reconnect, so what was typed after the
  failed edit and not answered yet is gone too; the notice speaks of "the last edit".
- Only events (not answers) are dropped silently on failure; the ai's own edits have no answer and are logged.
- One process-wide event loop serves a hub (as in production). A test that drives one hub from several event loops
  in a row, with batches still in flight when a loop closes, would keep frames held: the mark is reported to the loop
  the records came from.

**What could not be run.**

- `fsync` on the owner's NAS volume and on Windows, and so the numbers 64 / 4 MiB / 4 threads: unchanged, to be measured.
- The Neutralino (Windows, macOS) shells and the GTK shell themselves: they show the web app and were not started
  here; the Linux client's unit tests ran in the gate.
- Firefox: the new spec ran in Chromium only.

**Proposed tracker change (for the owner; not made here).** PERF-02: *fixed* on branch `perf-02-journal-writer`
(D2010–D2015), evidence: `test_a_slow_disk_under_one_document_does_not_hold_up_another` (the acceptance) and the
use-it run below (Results). Leave PERF-06 open (packing is still on the loop; its drain now waits for the queue, D2015).

## Results (2026-11-30, after merging `origin/main` at `60243648`)

| What | Result |
|---|---|
| claudia-document-file tests | 419 passed |
| claudia-core tests | 1037 passed |
| claudia-server tests | 2303 passed (2282 before PERF-02, unchanged, plus 21 new) |
| web unit tests (vitest) | 2199 passed, 142 files |
| `scripts/check_debt.py` | ruff, format, mypy, vulture, i18n extraction and merge, catalogues, menus, the whole Python suite, coverage (server 94.7 %, the same as before PERF-02; document-file 95.6 %; core 95.2 %), docs, performance guards, npm audit, layout, web lint, tests and types: ok. Its last step, the whole `tests/e2e` (every spec, not only `@core`) in Chromium: ok. The Linux client's types and tests: ok. "Everything is clean" |
| E2E `@core` specs (`./run-e2e.sh core`, Chromium) | 159 passed, 94 skipped (not automated yet or waiting for a decision), 23 xfailed (`@pending`), 0 failed, before and after the merge; `not-saved.feature` among the passed |
| i18n | the three new sentences in `po/claudia.pot`, translated in `po/de.po`, the pseudo-locale, the compiled server and Linux catalogues and the web's `de.json` regenerated; the catalogue checks pass |

**Use it before delivery.** A real server of composes (sealed documents) with the built web app, Chromium through
Playwright:

- Two windows of one document: "hello from window one" typed in one arrived in the other (749 ms, most of it the
  app's own pacing of what is typed); " and back" typed in the second arrived in the first; after a reload the second
  window showed "hello from window one and back". No browser errors.
- One document's journal slowed to 300 ms per sync (a `sitecustomize` given only to that server process, keyed to
  the document's journal file), 19 keys typed into it one by one; meanwhile a second client pinged another document
  every 20 ms. On this branch: 153 pings, median 0.6 ms, worst 7.3 ms; every key reached the slow document's other
  window 0.9 s after the last one. The same run against the server before PERF-02 (done before the merge; after it
  the rebuilt web app speaks main's renamed protocol, which the old server does not know): median 0.7 ms, worst
  410.5 ms.
- The failing disk: the `@core` scenario of `not-saved.feature`: told "your edit was not saved …", the window
  connected again by itself and shows the text without the lost words.

## Review (2026-11-30, code review of `60243648..27eb14cb`, two axes)

**Fixed, test first where behaviour changed.**

| Finding | What was done | Test (red before the fix, for this reason) |
|---|---|---|
| S1 an inline write drained, then wrote outside the queue's lock | an inline write takes the queue's single-writer slot; what a loop queues meanwhile waits, then goes to the pool | `test_an_inline_write_and_the_pool_never_write_one_journal_at_once_and_keep_the_order`: two writers at once, "queued" written before "held" |
| S2 the durable mark could go back; the gate could be touched from another thread | an inline write posts its mark to the loop when a loop runs elsewhere; `HostedDocument` keeps the highest mark | `test_the_durable_mark_is_heard_on_the_loops_thread_and_never_goes_back`: the listener ran on the inline thread |
| S3 a request between a failed sync and `Hub._lose` was "internal server error" | answered `not_saved` | `test_a_request_handled_after_a_failed_sync_and_before_the_eviction_is_told_it_was_not_saved`: "request failed" was logged |
| S4 a failed `send_text` left `task_done` uncalled, so hanging up waited for ever | the pump marks a frame done in a `finally`; the close waits for the queue or for the pump's end | `test_a_window_whose_socket_failed_while_sending_is_still_closed_with_its_code`: timed out |
| S5 the bound refused at 64 records, not over them | `>`; D2014 and the changelog say "more than" | test 8 sends one record at the bound: it was refused |
| S6 an edit of the ai through `_call` raised `NotSaved` up to its worker ("the ai failed on a question", with a traceback) | `_run` drops the rest of the plan and logs at info, as `_say` does | `test_the_ai_stops_its_plan_quietly_when_its_edit_cannot_be_saved`: `NotSaved` escaped `_run` (the test needs the *act* mode: in *propose* the ai never calls) |
| A1 no "must not break" mark | `test_the_authors_answer_waits_for_the_sync` is marked `must_not_break("E3.15")` with the risk in a sentence; E3.15 is the story that covers PERF-02. The Gherkin scenario is about the failure, not the key risk, so it has no tag | was red before PERF-02 (test 2 above); against the merged kernel the old server no longer imports |
| A2 | `NOT_SAVED_CLOSE` has its own doc comment, `closeMessage` its own again | – |
| A3 | the `NotSaved` that `Hub._lose` expects is logged at info | – |
| A4, A5 | `seal_record` remembers the numbers it gave; `write_synced` returns nothing, as `JournalSink` says | the journal tests |
| A6 | `CLOSE_TRY_LATER` (1013); the too-slow client is closed at once by a path of its own | – |
| A7 | release drains once (packing is its barrier); barriers call `JournalStore.drain()` | test 9, 10 |
| A8, A9 | `_HeldFrame`, its request id typed; one helper builds every refusal, one puts every frame into text (`allow_nan=False`) | – |
| A10 | `JOURNAL_THREADS`, `BOUND_RECORDS`, `BOUND_BYTES` have docstrings | – |

**Left, and why.**

- *A11, the plain store's write and cut-back repeat the journal writer's* (write, flush, `fsync`, where the file ends;
  truncate, `fsync`). The only home both packages share is `claudia_file_writer`'s public, versioned API, for three
  lines each, and the plain store is the demo's stand-in for the document file ("not the real thing"). Not worth an
  API. *`SealedStore` inherits `JournalStore`'s handle, `_file` and `_durable_end` and uses none of them* (refused
  bequest): splitting a base class out of `JournalStore` touches every use of both stores; it belongs with CODE-140 if
  the owner wants that fixed.
- *A12, said here:* when the hub's pool is already shut down (the server is stopping) a record queued by the loop is
  written on the loop's own thread, synchronously, rather than lost or left waiting. `tests/e2e/disk/sitecustomize.py`
  finds a journal by the name `/proc/self/fd/<fd>` links to, so the failing disk works on Linux only (said in the file).
- *Pre-existing, not fixed (the coordinator's finding):* `Hub.stop` releases the documents before it stops the worker
  pool, so a heavy formula call that finishes during the stop commits to a store that is closed. Logged as CODE-141,
  size 3.
- Logged 2026-12-01 by the owner's decision: UX-104, PROC-76, CODE-140, CODE-141 (the ids proposed first, UX-101, PROC-75, CODE-115 and CODE-116, had been taken on `main` meanwhile).

**After the review fixes:** claudia-document-file 419 passed, claudia-core 1037, claudia-server 2308 (5 tests more), web
unit tests 2199; `check_debt.py` "everything is clean" (the whole `tests/e2e` in Chromium included; coverage server
94.9 %, document-file 95.7 %, core 95.2 %); E2E `@core` 159 passed, 94 skipped, 23 xfailed, 0 failed.
