# E3.15 · Handoff for S5 and S6

For whoever builds S5 (#709, the DocumentExecutor) and S6 (#614, #615, #616) on branch `e3-15-crash-isolation`. Read
`e3-15-crash-isolation.md` first: the decisions (D1880–D1898), the slices and what S1–S4 built. This note says where
things are, where S5 and S6 attach, and what to watch out for. Paths are under `packages/claudia-server/` unless they
say otherwise.

## 1. The code as it stands (after S4, commit 14668b5b)

### Where each part lives

| Part | Module | Key types and entry points |
|---|---|---|
| The seam (S2) | `app_host.py` | `AppHost` (what the gateway may ask of an app: `enter`, `admit`, `exists`, `find`, `listing`, `place`, `describe_methods`, `tell_open_documents`, `use_ai`, `use_server_fonts`, `open_documents_asking_for`); `Session` (`greet`, `handle`, `close`, `broken`); `Hello`, `Entered`, `Guards`. In-process implementations: `enter_here`, `admit_here`, `LocalSession`; the import is `_read_upload` and `_import` |
| One process (default without a folder; the desktop apps) | `suite.py` | `Module` is the `AppHost` of one app in this process; `Suite` holds the modules, `share_settings`, `watch(settings)`, `supervisor` |
| The main side of document processes | `document_host.py` | `ProcessHost(Module)` (the `AppHost` when there are document processes: `enter`/`_enter`, `admit`, `_plan_now`, `share`); `DocumentProcesses` (one per server: `process_for`, `refuse_if_held`, `_make_room` for the most open documents, `start` = watchdog + spare, `_watch`, `stop`, the spare on spawn); `RunningDocument` (one process: `enter`, `connect`, `drop`, `watch`, `kill`, `_reap`, `how`, `_letting_go`, `_gone`); `RemoteSession` (a window's `Session` across the link) |
| How a process is started | `document_process.py` | `start_method` (forkserver where Python offers one, else spawn: the one place the systems part ways, D1894); `document_processes(models)` (the forkserver context with its preload); `preload_for`; `FREEZE` = `_frozen_forkserver.py` (`gc.freeze()` last); `context_for`, `start`, `describe` |
| The document process side | `document_side.py` | `run(connection, preload)` (the process's target); `DocumentSide` (`serve`, `_start` builds the `Hub` from the plan, `_enter`, `_connect`, `_end`, `_alarm` = faulthandler stall dump, the beat answer in `_message`, `_end_if_idle`); `_LinkedHashing` (the SEC-03 slot from the main process) |
| What a process starts from | `document_plan.py` | `DocumentPlan` (picklable: model, storage, limits, timings, `memory`, `renderings(shared)`), `RenderPlan`, `Shared` (the server's own, sent again on change: catalogue, AI desk, server name, getting fonts) |
| The link | `document_link.py` | `Link` (one `multiprocessing.Pipe`, read in a thread at each end, handed to the event loop): `send_frame(sid, data)` (a window's frames pass unread), `send(op, **data)` (small control messages), `call(name, **args)` / `call_blocking(name, timeout, **args)`, `on_message`; `Frame`, `LinkClosed`, `CallFailed`, `CallRefused`. Main → document: pickles; document → main: JSON only (`trusted_peer`). The main process never unpickles |
| Calls a document makes of the main | `document_calls.py` | `LinkedDesk`, `LinkedRunner` (the AI: the model runs in the main), `LinkedServerFonts`, `LinkedFontGetter`; the main's answers are `DocumentProcesses.answer` |
| The supervisor (S4) | `supervisor.py` | `Supervisor(state_dir, deaths=3, within=300)`: `died(app, doc_id, how) -> held?`, `is_held`, `held()`, `reopen(app, doc_id, by)`; held list in `<state>/supervisor/held.json` |
| The memory cap | `memory_cap.py` | `cap_process(bytes)` (RLIMIT_AS soft = hard, Linux only); `within_memory` / `TooMuchMemory` (the import's own 2 GiB, D2017) |
| Settings | `server_settings.py` | `ProcessSettings` (`stall_log_seconds` 5, `stall_kill_seconds` 120, `memory_mib` 4096; `checked()`), `ServerSettings.processes`, `most_open_documents` |
| Admin API | `admin_api.py` | `_held_routes` (`GET /api/admin/documents/held`, `POST …/held/{app}/{doc_id}/reopen`), `PUT /api/admin/settings/processes`, `…/most-open-documents` |
| The switch | `cli.py` | `--document-processes` / `--in-process-documents` (`dest="document_processes"`, default `None`); `_check_places` makes it `bool(args.dir or args.plain_dir)` (D1898); `make_plan` builds `ProcessHost` + `DocumentProcesses` or the in-process `Module`s; `--watchdog-log`, `--watchdog-kill`, `--document-memory`, `--most-open-documents` |
| Close codes | `protocol.py`, `app.py` | `RESTARTED_CLOSE = 4512` (not final; error code `restarted`), `HELD_CLOSE = 4513` (final; `held`); `app._CLOSE` maps codes to closes |
| Web | `web/app/lib/protocol.ts`, `web/app/lib/base-session.ts` | 4512: notice and reconnect; `restarted` on a hello is tried again (`STILL_COMING`); 4513 in `FINAL_CLOSES` |

### How a request travels

1. **Gateway** (`app.py`, the WebSocket route): origin, waiting queue, reads the hello, login throttle, access secret.
   Then `module.enter(hello, guards, on_admitted)` (`app.py` ~414).
2. **In one process**: `Module.enter` → `app_host.enter_here` checks the password (thread), opens/creates/imports the
   document in the hub, returns `Entered` whose `connect(send, hang_up)` makes a `LocalSession`.
3. **With document processes**: `ProcessHost.enter` → `DocumentProcesses.process_for(app, doc_id, plan)` (waits for a
   dying process of the same document to be reaped, `refuse_if_held`, `_make_room`, starts or reuses a
   `RunningDocument`) → `RunningDocument.enter` sends `enter` over the link → `DocumentSide._enter` checks the password
   in the document process (D1881; the hashing slot via `_LinkedHashing`), opens the document, answers with a ticket.
   `RunningDocument.connect(ticket, …)` gives a `RemoteSession`. A `LinkClosed` during enter waits for `running.ended`,
   then `refuse_if_held` (4513) or `HubError("restarted")` (4512).
4. **Greeting**: `session.greet(request_id, greeting(entered))` (`app.py` ~551). Across the link, `connect` makes the
   document process open the window and greet it in one step (`Session.greet`), so no other edit falls between.
5. **Frames**: `session.handle(frame)` (`app.py` ~559). `RemoteSession.handle` → `link.send_frame(sid, data)` →
   document process `DocumentSide._frame` → the window's `_Window` inbox → `Connection.handle` in the hub (same code as
   one process). Answers and broadcasts come back as frames → `RunningDocument._frame` → `RemoteSession.take` → the
   socket.
6. **Death**: the link closes without `letting_go` and the server is not stopping → `RunningDocument._gone` →
   every window `hang_up(4512)` → `_reap` (`supervisor.died`, `forget`, `ended.set()`). The next hello starts a new
   process, which replays the journal.
7. **Watchdog**: `DocumentProcesses._watch` every `BEAT` (1 s) sends `beat` and calls `RunningDocument.watch(settings,
   now)`: logs at `stall_log_seconds`, kills at `stall_kill_seconds` (a kill is a death). In the process, `_alarm`
   re-arms `faulthandler.dump_traceback_later(log_after)` each second, so a stuck loop dumps its stack to the log.
   After `letting_go` the process gets `ENDING_TIMEOUT` (60 s) for packing instead.

## 2. Where S5 and S6 plug in

### What runs where today

| Job | Where it runs now | Entry point |
|---|---|---|
| Office **export** (#613) | `hub.workers` (a `WorkerPool`), off the loop | `office_export.export_later` → `_made` → `workers.submit(export_file, fmt, job)`; `PoolBusy` → `busy`, `BrokenProcessPool` → `internal`; `ctx.workers` is `protocol.Context.workers`, filled from `HostedDocument.workers` (`hub.py` ~609) |
| **Import** | `hub.workers`, under `within_memory` (2 GiB) | `app_host._read_upload` → `hub.workers.submit(within_memory, hub.import_memory, import_state, …)`; runs before the document exists |
| Heavy formulas (D1314) | `hub.workers`, computes only, whole-formula calls only | `heavy_dispatch.HeavyDispatcher` (`hub._heavy_dispatch_for`), result applied or discarded by revision |
| **Render** of a container (#614) | on the document's loop as a task; the tool is a subprocess run by `claudia_render` (`cli.py`, `tools.py`) | `Hub._start_render` → `_render_job` → `containers.Renderings.render_into` → `RenderService.render`; result applied only if the source is unchanged (already D1883-shaped) |
| **Rasterise** (SVG → PNG, #614) | inside `export_file`, so in the worker during an export; plain blocking `subprocess` of `rsvg-convert`, 20 s timeout | `rasterise.svg_rasteriser` (made in `cli.py` ~549), passed as `rasterise=ctx.renderings.rasteriser` (`office_export.py` ~70) |
| PDF (#614) | made by the client (browser); the server only records it (`protocol.py` ~1466) | — |
| **Packing** (#615) | **on the loop**, synchronously, every `pack_every` changes; in a thread when a document is released | `SealedStore._after_change` → `_pack` (`sealed.py` ~727); also `sealed_copy`, open with a pending journal, `release` (via `Hub.housekeeping` / `Hub.stop` in `asyncio.to_thread`) |
| What-if **outcomes** (#616) | on the loop | `what_if.py` (`WhatIfDesk`, `add_what_if_methods`) |

**The pool.** In one process (`suite.py` ~135) every app shares the first hub's `WorkerPool` (default 4 workers,
`max_waiting` 8, D134). In a document process `DocumentSide._start` builds its `Hub` with `max_workers=1`: a pool of
one per document process (Q4 of #707), commented as the place the helper replaces. The worker inherits the process's
RLIMIT_AS (4 GiB).

### What a DocumentExecutor would attach to

- **The seam to replace**: `Hub(max_workers=…)` → `hub.workers`, and its three consumers: `office_export._made`,
  `app_host._read_upload`, `HeavyDispatcher` (its `Submittable` protocol is already the narrow interface: `submit`).
  `HostedDocument.workers` and `Context.workers` carry it to methods.
- **Per document, one helper, jobs in order (D1882)**: today the pool is per process; in one-process mode it is shared
  by every document of the server, so a per-document executor needs its own object per `HostedDocument`, not per hub.
- **Tokens from the main process (D1882)**: a new pair of link messages/calls (`document_link.Link.call` from the
  document side, answered in `DocumentProcesses.answer`), like the hashing slot (`_LinkedHashing`) is today. In one
  process the same token source is local.
- **Results (D1883)**: snapshot jobs (pack, export) always land; view jobs (render, outcomes, heavy formula) only
  with unchanged inputs. `HeavyDispatcher` and `Renderings.render_into` already check inputs; export answers with its
  revision.
- **Packing with the key (D1881, #615)**: the key is in `SealedStore._open[doc_id].keys` in the document process;
  packing off the loop means the helper needs the keys and the journal writer handover (`held.store.writer`,
  `drain`, D2013/D2015). CODE-19 (journal file writing) goes with S5.

### What I expect to break or need care

- **The watchdog.** Anything long left on the loop now logs at 5 s and is killed at 120 s. A helper job must not hold
  the loop; a slow `call_blocking` stalls it too (`test_supervisor.py` has a test for exactly that).
- **A helper's death is not a document's death.** The supervisor counts only the document process's link closing
  without `letting_go`. A helper that dies should fail its job (as `BrokenProcessPool` does now), not count toward
  holding the document closed, unless the owner decides otherwise.
- **`letting_go` and packing.** The main gives packing 60 s after `letting_go` (`ENDING_TIMEOUT`). If packing moves to
  the helper, `_end` must still wait for it before `ending`, or the journal is left unpacked (safe, but replayed).
- **Pickling direction.** The main never unpickles from a document process (`test_document_link.py`). Results from a
  helper into the document process can be pickles (same trust), but nothing a helper produces may be forwarded to the
  main as a pickle.
- **Memory.** The helper inherits RLIMIT_AS; an import also sets its own 2 GiB cap. A helper that preloads more than a
  worker today counts against the 4 GiB.
- **Budgets.** `tests/test_document_process_performance.py` guards an idle document process (about 8 MB own, 10–25 ms
  to open after the fork). A helper must start on demand, not with the process.
- **Windows (spawn).** No forkserver: a helper started by spawn imports everything (1.5 s, about 90 MB). D1890 keeps a
  spare for document processes only.
- **Error mapping.** `office_export` maps `PoolBusy` → `busy` ("The server is busy…") and `BrokenProcessPool` →
  `internal`; the web and tests rely on those codes. `heavy_dispatch` catches `PoolBusy`.
- **One-process mode must keep working** as the test and development mode (D1965): most server tests use `TestClient`
  without a folder. Every product (the desktop apps, the Windows service, a server with a folder) runs document
  processes.

## 3. Traps

### Python 3.14 and the forkserver

- On Linux, 3.14 starts `multiprocessing` children and `ProcessPoolExecutor` workers by **forkserver** by default.
  Python keeps **one forkserver per process**, so `set_forkserver_preload` (in `document_processes`) applies to every
  forkserver context of the server, the worker pool's too, and only if set **before** anything starts a process. The
  server sets it at start.
- **A `__main__` guard is required** in any script that starts a server: the forkserver and spawn re-import the main
  module, and without the guard each document process starts a whole server. Every launcher uses
  `python -m claudia_server` or `claudia-server.exe` (whose entry calls `freeze_support()` behind the guard).
- `gc.freeze()` runs last in the forkserver (`_frozen_forkserver.py`); without it one collection makes about 48 MB of
  shared pages private.
- **Ctrl+C** reaches every process in the terminal's process group: a document process ignores SIGINT and the main
  ends them in order. The `KeyboardInterrupt` traceback printed on Ctrl+C by the server (both modes) existed before
  E3.15 and is not fixed.
- **Finding a document process's pid**: it is a child of the server's forkserver, which is a child of the server.
  `pgrep -f claudia_server` gives the `uv run` wrapper; start the server with `.venv/bin/python -m claudia_server` to
  have the real pid. `tests/e2e/specs/test_document_restarted.py` (`document_processes`) walks `/proc` for this.
- In tests, `make_plan(...).app.state.suite.module(app).processes.running(app, doc_id).process.pid` gives it directly
  (`tests/test_document_crash.py`, `pid_of`).

### The tests

- New tests live in `tests/test_document_*.py`, `tests/test_supervisor.py`, `tests/test_server_app_host.py`; the
  must-not-break tests are marked `@pytest.mark.must_not_break("E3.15")` (`test_document_crash.py`,
  `test_document_calls.py`).
- `tests/test_no_sleeps_as_waits.py` (repo root) rejects a `sleep` used as a wait: poll for the condition, or mark a
  deliberate pace with a comment as `test_document_crash.py` does.
- Admin login in a test: setup body `{"name", "password", "code": str(read_code(state))}`, then
  `Authorization: Bearer <response.json()["token"]>`.
- Two servers on the same folder in one test: `plan.close()` the first, or the second gets `FolderLocked`.
- Coverage follows child processes (`concurrency = ["thread", "multiprocessing"]` in `pyproject.toml`). Remove
  `.coverage` and `.coverage.*` before a fresh `--cov` run, or old parallel files mix in.
- `test_document_crash.py` passed 6 of 6 runs, one under `--cov`. Nothing in the E3.15 tests was seen to be flaky.
- The Linux client's tests are skipped by the gate here (no client Python with `gi`); run them by hand:
  `cd clients/linux && PYTHONPATH=src uv run --project ../.. python -m pytest tests/test_server.py tests/test_connect_flow.py tests/test_private_server.py`.

### The browser suite

- `./run-e2e.sh --list`; `./run-e2e.sh specs --feature document-restarted` for one spec; `./run-e2e.sh regression`
  for everything (about 2,000 s). The web app must be built first (`cd web && npm run build`) or the specs skip.
- Since S4, every e2e server started with `--dir`/`--plain-dir` runs document processes by default; no switch needed.
- The spec of S4: `claudiaoffice-log/specs/server/document-restarted.feature`, steps in
  `tests/e2e/specs/test_document_restarted.py`. `tests/test_specs_are_bound.py` checks every spec has steps.
- Logs land in `.claudia/e2e/logs/` (`pytest-e2e.log`).

### The live crash check

Copies of the two scripts are in the shared notes folder of this session family
(`~/.config/Claude/side-session-notes/local_47b8de0b-09aa-4370-b6e7-ebb65e080f00/`): `live_check.py` (make a
document, a request, a wrong password → 4401, log in again, import an xlsx, the list) and `live_crash.py` (SIGSEGV
every document process of a server, expect 4512, come back, chat kept). Both need `httpx`/`websockets` from the venv.

```bash
L=$(mktemp -d); .venv/bin/python -m claudia_server --no-tls --port 8792 --dir $L/docs --state-dir $L/state > $L/server.log 2>&1 & SP=$!
uv run python live_check.py 8792 test-documents/xlsx/stand-in-fonts/source.xlsx
uv run python live_crash.py 8792 $SP
kill -INT $SP; wait $SP
```

Then the same with `--in-process-documents` (without `live_crash.py`). Check `server.log` for the supervisor's
warning and the faulthandler stack, and `ps` for leftover processes after Ctrl+C.

## 4. Open, or done only in part

- **Windows**: document processes have never run on a real Windows server. Spawn and the spare are tested on Linux by
  spawning, and on GitHub's `windows-latest` (#746). The Windows service template and the desktop launchers run
  document processes (D1965, #747). No memory cap on Windows (a job object would be needed).
- **S8**: no page yet for document processes, held documents, the watchdog and memory settings, or the most open
  documents; only the API and the command line.
- **Taiga, story E3.15 (#563)**: on *Ready for test*: #705 (S1), #706 (S2), #707 (S3), #708 (S4), #613 (export off the
  loop, done with E3.17's pool). In progress: #617 (the umbrella). New: #709 (S5), #614, #615, #616 (S6), #710 (S7),
  #711 (S8). Closed: #618, #683.
- **Decided by me in S4, not asked of the owner** (all in D1895–D1898 or the code; worth a line in #709's grilling if
  S5 touches them):
  - `ENDING_TIMEOUT` = 60 s for packing after `letting_go`, then the process is killed (counted as a death).
  - The beat comes from the main process (`beat` message each second); the document answers from its loop.
  - Deaths are counted in memory only (a server restart forgets them); being held closed is on disk (the owner's Q3).
  - Reopening forgets the document's deaths.
  - `ProcessSettings.checked()`: log ≥ 1 s, kill > log, memory 0 (no cap) or ≥ 512 MiB.
  - The next process of a document starts only after the dead one is reaped and counted.
- **Not fixed, found in passing**: the `KeyboardInterrupt` traceback on Ctrl+C; `layout/node_modules` half-installed
  in this checkout (the gate's `layout` checks fail for that reason only); no backpressure on frames over the link.

## 5. The gate

```bash
uv sync
uv run python scripts/check_debt.py            # everything CI checks, the e2e greeting included
uv run python scripts/check_debt.py --fast     # without the docs build and the performance guards
```

Pieces run on their own while working:

```bash
uv run ruff check packages/claudia-server && uv run ruff format --check packages/claudia-server
uv run pytest packages/claudia-server -q -p no:cacheprovider
uv run pytest tests --ignore=tests/e2e -q -p no:cacheprovider        # repo-level checks: specs bound, sleeps, API, catalogs
uv run pytest packages/claudia-server --cov && uv run python scripts/check_coverage.py
uv run vulture                                                        # new routes go into vulture_whitelist.py
uv run sphinx-build -W --keep-going -q -b html docs /tmp/docs_out     # no :data: refs to module constants; no automodule that duplicates a class
uv run python scripts/api_surface.py --write                          # refresh tests/api/*.json after a public API change
uv run python scripts/generate_protocol.py                            # after a protocol change: web/tests/support/protocol/*.json
cd web && npx vitest run && npx tsc --noEmit -p .
```

After new messages: `uv run python scripts/extract_i18n.py`, `uv run python scripts/update_po.py`, translate in
`po/de.po`, `uv run python scripts/make_pseudolocale.py`, then for `de` and `xx`:
`uv run python scripts/compile_mo.py po/<l>.po <l>` (and again with
`--locale-dir packages/claudia-server/src/claudia_server/locale`) and `uv run python scripts/po_to_json.py po/<l>.po <l>`.

Done for a slice, as for S1–S4: the gate green, the server checked live in both modes, docs (`docs/server.md`,
`docs/api/claudia_server.rst`), changelogs and the API snapshot updated, the implementation note's section written,
a Taiga comment on the task, and the task on *Ready for test*.
