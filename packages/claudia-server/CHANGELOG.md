# Changelog of claudia-server

Newest first. The format follows [Keep a Changelog](https://keepachangelog.com/); versions follow the versioning
policy (`docs/versioning.md`). While the major version is 0, a minor version may break the API.

## [Unreleased]

### Added
- **`apply_word_style`** (E9.35, D2242): put a word style on the words of `ranges` (`{paragraph, start, end}`, one per
  paragraph), replacing the word styles they had; one already on every one of them comes off; `null` takes them off.
  One step for everybody; `command_error` for a style that is not a word style. The event `word_styles` carries the
  paragraph's runs, the word style fifth in each.
- **`create_word_style`** (E9.35, D2242): make a word style from a name, a purpose and the CSS a word style may hold;
  the only way a word style is made. `delete_style` takes `how` `none` for a word style (its words take none), and
  `style_deletion` says `none` where that is on offer.
- `replace_text` takes `word_style`: the words put in take it (`false`: none), the one chosen with nothing selected;
  left out, that of the character before them. A table's box and an object's words take none.
- `replace_text` takes `word_styles` and `styles` for a paste (E9.35, D2243): `[length, word style]` over the words
  (`null`: none) are laid on them in the same step, and a word style of another claudia document (`{id, name,
  purpose, css}`) that this one lacks is added to it; one with the same name is this document's own, and one that
  says what no word style may is left out (its words plain). `invalid` for stretches that do not cover the words.

## [0.57.0] - 2026-12-11

### Added
- `MethodTable.include(other)` (E11.13, AR-24): adds the methods of another table, and fails for a name this one has.

### Changed
- **Breaking:** `MethodTable.method` registers a name once (E11.13, AR-24): a second registration fails at start-up
  instead of quietly replacing the first, unless it says `replaces=True`, which in turn needs a method to replace. The
  two that replace say so: the apps' `changes_since` (D553) in place of the core's, and computes' `remove_object` in
  place of the shared one.
- One `AppSpec` per app (E11.13, AR-10, CODE-28): `claudia_server.apps.<app>.spec` declares the app's model, office
  formats, method tables, the ai's lens, stand-in and rights (`AiRights`), heavy dispatch, glasses and `--shapes`;
  `apps.APPS` and `apps.spec_of` read them. `APP_MODELS`, `formats.FORMAT_APPS` and the hub read the specs.
  `apps.registry` no longer has `MODEL_METHODS`, `PROPOSE_METHODS`, `NOT_FOR_A_MODEL`, `NO_MODEL`, `NoModelEngine`
  or `workbook_context` (read `APPS[app].ai`, `apps.creates.standin`, `WorkbookLens.orient`), and `tables` no longer
  has `TABLE_METHODS` (it is in `apps.composes.spec`).
- **Breaking:** the templates of presentations are creates' own: `template_library` and `template_routes` are now
  `claudia_server.apps.creates.template_library` and `claudia_server.apps.creates.template_routes` (E11.13).
- An app's method table is built one way (AR-24): `composes_methods_with` and `computes_methods_with` build the whole
  table, the shapes once, and `composes_methods` and `computes_methods` are what they build with the built-in shapes.
  Composes keeps its own methods in a table of their own, which the constructor adds with `MethodTable.include`. `export_office` is
  registered by `office_export.export_method` in all three apps; a format of another app is refused with one message,
  `export_office: format must be "…" or "…"`.

## [0.56.0] - 2026-12-10

### Added
- **`set_signing_key`** (E2.14 #914, D2207): a person gives the open document her OpenPGP public key, base64, and it
  is kept with her in the document's list of people. Every role may, the ai may not. Answers `{kept: true}` when
  written and `{kept: false}` for the same key again (`SigningKeyKept`); `signing_key_taken` for another key (the first
  stays, D2202), `bad_request` for what is not a binary public key or holds a secret key (D2201), `unavailable` on a
  server without document files. `SealedDocuments.set_signing_key` and the directory protocol `SigningKeyDirectory`.

## [0.55.0] - 2026-12-10

### Added
- `Effect` and `MethodTable.effect_of` (E11.12, D2026): every method says what running it does to the document, one of
  `read`, `view`, `command`, `print`, `history`, `shared`, `people` and `private`. The protocol's description
  (`/api/<app>/protocol`) carries it next to `write`, which keeps one meaning: the method needs a role that may write.
- `Effect.journaled` and `Effect.edits_content`, and `MethodTable.journaled(name)`: what the server checks is read from
  the effect.

### Changed
- **Breaking:** `MethodTable.method` takes the keyword `effect`, which every method must give; a method without it
  does not register.
- The disk-busy check (D2014) refuses every request that writes the journal: a command, a print change, a step through
  the history, a shared change and a change of people. A change of people (a role, the owner, a key, deleting the
  document) used to go through while the disk was busy; a person's own things (her scrapbook, her glasses, her
  what-ifs) used to wait and no longer do.
- A replay (`as_of`, `as_planned`) and a what-if (`as_what_if`) ask the methods whose effect is `view`; a what-if tries
  (`what_if_apply`) those that are a command or a print change. A change of a colour role (`set_role`) can now be
  tried; any read that is not a view, and a person's own things, no longer can.

### Removed
- **Breaking:** `MethodTable.writes`, `replay.VIEW_READS` and `what_if.NOT_TRIED`: the effect says it.

## [0.54.0] - 2026-12-09

### Added
- `Connection.run` and `Connection.context` (E11.11, AR-28): every request against a hosted document goes through
  one door, a person's from her window (`handle`) and the AI's on behalf of whoever asked it. The request context is
  built in one place, by name, where `handle` built it with 18 positional arguments.

### Fixed
- The AI's changes skipped the check of the journal's bound (D2014): it built a request context of its own. Its change
  is now refused while its document's disk is busy, as a person's is. Its requests also get the whole context (the
  directory, the document's id, its fonts, its executor) where they got a thin one.

## [0.53.0] - 2026-12-09

### Added
- `JobFailed`: what `WorkerPool.submit` (and a document process's worker) raises for a job whose error cannot be
  pickled; it names the error's type (`kind`) and message (CODE-159).

### Fixed
- CODE-159: an error that cannot be pickled, as lxml's `XMLSyntaxError` from a broken office file, came back from the
  worker pool as a `TypeError` about pickling (or, from a document's worker, as "the worker's answer could not be
  sent"), so the log named the wrong error. Both pools now send a job's error back as itself when it can be pickled,
  and otherwise as a `JobFailed` that names it (`workers.travelling`).

## [0.52.0] - 2026-12-09

### Added
- Server settings ▸ Documents (E3.15 S8, #711): `GET /api/admin/documents/kept` says what the server keeps (by app the
  documents, their bytes on disk and the last change; the three largest; the free disk) and
  `GET /api/admin/documents/in-use` what runs now (each open document's people, state, resident memory and deaths in
  the last five minutes; the documents held closed). `documents_view`, `process_memory.resident_bytes`, `Hub.sizes`
  and `Hub.disk`, `sizes()` of both stores, `Supervisor.deaths`, `DocumentProcesses.all`.
- The AI page reads the AI server's state (`GET /api/admin/ai/server`: not started, starting, ready, failed, stopped,
  held) and starts it again after it was held down (`POST /api/admin/ai/server/start-again`, D1973):
  `AiServerRunner.status` and `start_again`.

### Changed
- The AI page's sentence for a local model held down names Start again besides saving the page.
- New dependency: `psutil` (BSD-3-Clause, maintained since 2009, wheels for Linux, macOS and Windows), to read the
  memory a document's processes hold on every system the server runs on. The alternative was calling each system
  ourselves (`/proc` on Linux, `proc_pidinfo` on macOS, `GetProcessMemoryInfo` on Windows through `ctypes`): code of
  our own on two systems CI does not run, failing quietly where a C layout is wrong (the owner's choice, 2026-12-09).

## [0.51.0] - 2026-12-07

### Added
- The local model runs in the AI server, a process of its own, whenever documents run in processes (E3.15 S7,
  D1970, D1973): `ai_server_runner.AiServerRunner` stands on the `ProviderDesk` where a `ModelRunner` stood. It starts
  the AI server (`python -m claudia_ai.server`; `claudia-server.exe --ai-server` in the frozen build), asks it over
  REST with a key, and watches it: a death fails the running question with "The model stopped; try again.", is shown
  on the AI page and is followed by a new AI server at the next question; three deaths in five minutes hold it down
  until the AI page is saved again; an answer 30 s past its time limit has it killed. A question given up here stops
  the model there. `AiRuntime(ai_server=)` and `AiRuntime.local_runner`; `ai_desk.Runner`, what the desk holds.
- The AI page shows the local model's own sentence for what went wrong with it (it showed Anthropic's words only).
- A question to the model that a document process gives up (the person stops it, its time limit, the document
  closing), or whose document process dies, stops the model (E3.15 S7.3, D1972): the main process cancelled nothing
  before, and the model answered on for nobody while every other document waited. `document_link.Link(cancellable=)`
  names the calls whose answering a `cancel` message or the end of the link stops; the main process names
  `ai_answer`. The AI server is told which document asks (`app/doc`), for its log and, later, its fairness.

### Changed
- The JSON of a request to the model is `claudia_ai`'s (`request_to_json`, `request_from_json`);
  `document_calls._request_data` and `request_of` are gone.
- New dependency: `httpx` (BSD-3-Clause, maintained, already the workspace's test client), the main process's client
  of the AI server's REST API; the standard library's `urllib` cannot be cancelled while it waits for an answer.

## [0.50.0] - 2026-12-07

### Added
- A container's picture is made in the document's worker (E3.15 S6, #614, D1968): the tool, checking and measuring
  the SVG and the render cache no longer run on the loop that answers the document's people. `RenderDesk` takes a
  `recipe` (`RenderRecipe`: the state folder, the plugins folder, the tools and the font catalogue as they are now, and
  whether pictures are kept on disk, which a server of sealed documents does not, SEC-42),
  from which the worker builds the render service once and keeps it (`render_in_worker`). A render is a view of kind
  `render` (time limit 120 s in `JobSettings.limits`): it lands only if the container's type, source and settings are
  unchanged. It takes a token of `heavy_jobs`, so renders count toward the server's limit instead of two per
  document; one that finds none free is tried again every second until one is, or until a newer change replaces it,
  and is never dropped. A render past its limit says "the picture took too long to make".
- Packing a sealed document runs in a thread of its process, behind the queue of its writes (E3.15 S6, #615, D1969,
  PERF-06): the pack every 500 changes, the pack before a sealed copy and the renewal of the keys are a *turn* of the
  document's journal queue (`JournalQueue.in_turn`), run on a thread of the journal pool after every change queued
  before them. Changes that come meanwhile wait in the queue and are answered once they are on disk; the document
  goes on answering reads, cursors and presence. A sealed store's records are sealed when they are written
  (`SealedStore.write_synced`), so that they belong to the journal the turn left behind; a record over the journal's
  limit is still refused with its change. `SealedDocuments.sealed_copy_later`, `set_role_in_turn` and
  `remove_person_in_turn`; `download_claudia`, `change_role` and `remove_person` answer late (a person removed or
  lowered is cut off at once, and the answer comes once the keys are renewed). Every write of the file by a turn
  holds the store's lock.
- composes: `insert_citation` (`paragraph`, `offset`, `entries`, `mode`, `base`; E9.16, D2186) cites bibliography
  entries by their ids at a place in the text, one U+FFFC that `fields` reads as the text's citation style says, in
  parentheses (`paren`, the default) or in the sentence (`text`). One step, "Insert a citation". An entry the
  bibliography does not have is a `command_error`. Citations are written to `.odt` and `.docx` as their words.
- composes: the bibliography of a text (E9.15 slice 1, D2181–D2185). `bibliography` answers its entries
  (`BibliographyView`: id, name and whether a person chose it, key, type, family names, whether there are more
  authors, year, title and the BibTeX text as it was given); `add_bibliography_entry` (`bibtex`, `base`) adds one as
  a step in the history and answers its new `entry` id, for owners and editors, not for the ai, and `command_error`
  says in a sentence what is not one entry or which citation key is taken. `rename_bibliography_entry` (`entry`,
  `name`, `base`) gives an entry a name, or back its worked-out one for an empty name; a name another entry has is
  refused. The
  event `bibliography` (`BibliographyEvent`, declared in `EVENT_DATA`) carries every entry; it is content
  (`EVENT_RULES`), and `bibliography` is answered for a past revision too (`replay`).

## [0.49.0] - 2026-12-07

### Added
- `UploadDesk.probe()` (what a file is, slow, run beside the event loop) and `UploadDesk.hold()` (keep it under a
  token); `put()` is the two in one. `Connection.gone()` closes a window of a deleted document; `HostedDocument` takes
  `on_deleted`. `Hello.names_hidden` and `Gateway(list_documents=)`: whether the server keeps its names to itself.

### Fixed
- A server that does not list its documents no longer tells a stranger whether a name is taken (SEC-40): a hello
  that brought a file for a name in use said "is here already" before any password was checked and counted no failed
  login, so that even someone without the access secret could try names. There, only a person of that document is
  told now; anyone else is refused as a wrong password is, and counted. A server that lists its documents answers as
  before.
- A server of sealed documents keeps no picture of a container on disk (SEC-42): a formula or a diagram lay as plain
  SVG in `<state>/render/results`, beside the sealed file. The main process and every document process render with
  `keep_results=False` there, and a sealed server removes the pictures an earlier version kept when it starts.
- Deleting a document closes every window of it (CODE-177): a colleague's window stayed open and an edit sent after
  the delete was taken. Every window now stops taking requests, is closed with 4404 once the owner's answer is out,
  and the hub lets go of the document.
- Uploads, a presentation made from a template, and the base64 of an export are no longer made on the event loop
  (PERF-27), so other documents are answered meanwhile.
- A scrapbook change no longer keeps a lock per person for as long as the server runs (PERF-29).

## [0.48.0] - 2026-12-06

### Fixed
- The glasses of a text read in its own process too (E17.6 merged into E3.15, D1965; the owner, 2026-12-06): the
  language service reached only the hubs of the main process (`module.hub.languages`), so a text in a process of its
  own had none. `Suite.use_languages()` and each module's `use_languages()`; `Shared` carries the packages' folder,
  the detectors' folder and the writing settings, sent again when Server settings ▸ Writing tools change. Where
  processes are forked the forkserver reads the packages once (`_shared_languages`, before it freezes) and every text
  shares them: a text's first reading takes 10 ms and 2 MB of its own instead of 1.3 s and 140 MB (measured with the
  German and English packages). On Windows a text's process reads them itself when its glasses first read.
  `glasses` and `languages` load `claudia_language` and FastAPI only when they are used, so a document process loads
  neither until a text is read.
- A document process no longer loads every app's readers and writers when it has a file made: the export runs in its
  worker, which alone loads them (`office_export.export_in_worker`), and the media types are `formats.CONTENT_TYPES`.
  A document process kept 26-33 MB more after its first export; now 2-4 MB (E3.15, #747).
- A presentation open in its own process changes to the server's templates again: Change theme and Change template
  found no template there, because the templates are the main process's. A document process now asks for the one
  chosen (`document_calls.LinkedTemplates`, E3.15, #746).
- A process that ends without ending the document processes it started ends them, instead of waiting for them for
  ever: `multiprocessing` waits for its children at exit, and a document process waits for its link to close. Seen
  on Windows, where a test's server whose lifespan never ran hung the run (E3.15, #746, D1963).
- The watchdog also asks each document's process whether it still runs: one that ended without its link closing
  (a copy of its end of the pipe outlived it, seen on Windows) was never found dead, and a hello waited forever
  (E3.15, #746).
- The server starts on Windows again: `document_process` imported `ForkServerContext`, which Windows does not have
  (E3.15, #746). `document_processes()` gives a `BaseContext`.
- An import's memory cap (D2017) holds what reading the file takes, not loading the readers: `formats.import_within()`
  loads them first, in a document's fresh worker (E3.15 S5).

### Added
- What-if outcomes too large for an edit are computed in the document's worker (E3.15 S6, #616, D1967, PERF-10): an
  edit is answered at once, and the outcomes follow as an ordinary `cells` event, which enters neither the log nor the
  history. In PERF-10's model (three inputs of 30 alternatives, 1,000 formulas reading them) an edit took 9 s on the
  loop. `HeavyDispatcher` sends them (kind `outcomes`, time limit 60 s in `JobSettings.limits`); `outcome_table` is
  computed in the worker too and answered later (`late`). A `JobSettings` saved before a kind had a limit uses that
  kind's default.
- A document's worker is started by the main process from the server's forkserver where document processes are
  forked (Linux, macOS; E3.15 S6, #744, D1966): about 10 ms to start instead of 0.3 s, and no forkserver per
  document. `document_worker` (`LinkedWorkerPool` in the document process, `run` in the worker),
  `document_process.start_worker`, `RunningDocument.workers` and `worker_pids()`, the link's `worker` call and
  `worker_end` message, `DocumentPlan.workers_from_server`. The worker holds the document's memory cap and ends with its
  document process, even in the middle of a job; before, a worker running a job outlived a killed document process.
- `WorkerPool`'s workers end as soon as the process that started them is gone, even in the middle of a job
  (`workers.end_with_parent`, E3.15 S6, #744): on Windows, where a document process spawns its own worker, a worker
  running a job outlived a killed document process.
- `CLAUDIA_REQUIRE_DOCUMENT_PROCESSES=1` (`cli.REQUIRE_DOCUMENT_PROCESSES`, D1965): a server that would keep its
  documents in its own process does not start; `./run-e2e.sh` sets it for every server of the browser tests.
- Every document runs its heavy jobs in a worker of its own (E3.15 S5, #709, D1882-D1884): `DocumentExecutor`
  (`document_executor`), one per document (`Hub.executor_for()`, `HostedDocument.executor`, `Context.executor`), around
  a `WorkerPool` of one worker. `snapshot(kind, fn, ...)` for a job whose result always lands (an export, an import),
  `view(kind, fn, ..., inputs=, of=)` for one that lands only if what it read is unchanged (a heavy formula), with only
  the newest request of a kind running after a short wait, and a running one stopped with its worker when what it read
  changes (`changed()`, `Stale`). A job of a kind runs at most its time limit; a worker without work ends. Tokens bound
  the heavy jobs of the whole server (`Tokens`, `LocalTokens`; `HeldTokens` in the main process for each document
  process, `document_calls.LinkedTokens` in one): a job without one is refused at once (`PoolBusy`, `busy`).
  `server_settings.JobSettings` (`heavy_jobs`: the CPUs, at least 2; `wait_seconds` 0.3; `idle_seconds` 60; `limits`:
  formula 30 s, import and export 120 s), `JobSettings.checked()`, `default_heavy_jobs()`, `ServerSettings.jobs`,
  `PUT /api/admin/settings/jobs`, `--heavy-jobs N`, `Suite.use_jobs()`, `DocumentProcesses.jobs`,
  `DocumentProcesses.tokens`, `Shared.jobs` (sent to every document process),
  `Hub(tokens=, jobs=)`, `Hub.use_jobs()`, `Hub.forget_executor()`, `Hub.make_pool`, `WorkerPool.kill()`,
  `WorkerPool.pids()`.
- A heavy formula is computed whole in the document's worker (D1884): `=HEAVY(A1:A5)+1` and a formula with two heavy
  calls land too (`claudia_computes.heavy`). `HeavyDispatcher(document, executor)`, `heavy_dispatch.Viewing`.
- The supervisor of document processes (E3.15 S4, D1886, D1895-D1898): a document whose process dies closes its
  windows with `protocol.RESTARTED_CLOSE` (4512, the apps connect again) and comes back with the next hello; three deaths
  in five minutes hold it closed, kept on disk, and a hello is refused with `held` and `protocol.HELD_CLOSE` (4513)
  until an administrator opens it again (`GET /api/admin/documents/held`, `POST /api/admin/documents/held/{app}/{id}/reopen`).
  A hello that meets a death is refused with `restarted` (4512). `supervisor.Supervisor`, `supervisor.Held`,
  `Suite.supervisor`, `DocumentProcesses.supervisor`, `refuse_if_held()`, `RunningDocument.died`, `kill()`, `how()`.
- The watchdog and the memory cap of a document process (D1897): `ServerSettings.processes`
  (`server_settings.ProcessSettings`: `stall_log_seconds` 5, `stall_kill_seconds` 120, `memory_mib` 4096),
  `PUT /api/admin/settings/processes`, `--watchdog-log`, `--watchdog-kill`, `--document-memory`, `Suite.watch()`,
  `DocumentProcesses.watch`, `RunningDocument.watch()`, `memory_cap.cap_process()`, `DocumentPlan.memory`. A document
  process writes every thread's stack to the log when it crashes or its loop is stuck.
- Document processes (E3.15 S3, D1880, D1887, D1888, D1891-D1894): `--document-processes` runs every open document of
  a server in a process of its own, so that one that crashes takes no other with it; `--in-process-documents` (the
  default of a server in memory, the desktop apps and the Windows service) keeps them in the server's process. Only
  for a server with `--dir` or `--plain-dir`, where it is the default since S4 (D1898).
  `document_host.ProcessHost` (the `AppHost` of such an app) and `DocumentProcesses` (a server's document processes,
  with `most_open`, `keeps_spare`, `start()`); `document_side` (a document process), `document_link` (the one
  socket pair: frames unread, small messages and calls; the main process never unpickles), `document_plan`
  (`DocumentPlan`, `RenderPlan`, `Shared`: what a document process starts from), `document_calls` (the AI's model and
  the server's fonts, asked of the main process); `document_process.start_method()`, `context_for()`, `describe()`,
  `modules_of()`, `start()`.
- The most documents open at once (D1888): `ServerSettings.most_open_documents` (default 50),
  `PUT /api/admin/settings/most-open-documents`, `--most-open-documents N`, `Suite.most_open_documents`. Past it the idle
  document unused longest is unloaded first; if every one is in use, the next is refused for now (1013).
- On a server that spawns its document processes (Windows) one is kept started ahead (D1890).
- On a server of document processes every change on the settings pages (`/api/admin`, anything but a read) sends every
  document process what it holds of the server's own again before it is answered (`Suite.share_settings()`,
  `ProcessHost.share()`): the server's name in a history line, the tools of containers.
- `app_host.Session.greet()` and `app_host.greeting()`: a window's welcome in one step. `Module.in_this_process`,
  `Module.start()`, `Module.stop()`, `Suite.in_this_process`, `Hub.note_made()`.

### Changed
- No document process can hold up the main process any more (E3.15 S5, #709): the main process writes to a document's
  link from a thread of its own through a queue of at most `document_link.MOST_QUEUED` bytes, and a link whose queue is
  full refuses with `document_link.LinkFull` (a kind of `LinkClosed`), so the window that sent is closed; making room
  for a document stops an idle one that has not ended within `document_host.END_WAIT` (10 s); the fonts a document
  adds to the server are written in a thread. `Link(most_queued=...)`; `document_calls.answer_font_add()` is a
  coroutine.
- `WorkerPool.submit()` hands a job to its pool in a thread: a pool starts its processes there, which held up the event
  loop of a document process for 80-150 ms on its first heavy job (E3.15 S5).
- A server with `--dir` or `--plain-dir` runs document processes unless told `--in-process-documents` (D1898), the
  desktop apps' server and the Windows service too (D1965, #747).
- `AppHost.open_documents_asking_for()` and `Module.open_documents_asking_for()` are coroutines (a server of document
  processes asks each one); `FontsPageServer.open_documents_asking_for` gives an awaitable.
- `app_host.Session` has `greet()` instead of `welcome()` and `deliver()` (`LocalSession` keeps both).
- `Suite.hub_in_this_process` raises `RuntimeError` on a server of document processes, and `app.state.hub` is `None`
  there. `Suite` asks its modules through `AppHost` only (`exists`, `find`, `listing`, `start`, `stop`).
- The seam between the main process and an app's documents (E3.15 S2, D1887): `app_host.AppHost` (what the gateway
  and the settings pages may ask of an app), `app_host.Session` (a window, as the socket sees it), `app_host.Hello`,
  `app_host.Entered` and `app_host.Guards`. `Module` answers it in this process: `Module.exists()`, `find()`,
  `listing()`, `describe_methods()`, `place()`, `enter()`, `admit()`, `tell_open_documents()`, `use_ai()`,
  `use_server_fonts()`, `open_documents_asking_for()`. `Suite.limits`, `Suite.use_server_fonts()`,
  `Suite.font_getter` and `Suite.hub_in_this_process`. A `Suite` now tells every hub where its documents' people are
  kept (before: `create_app`).
- `document_process.document_processes()` (E3.15 S1, D1880): a forkserver that has loaded the hub and every app, then
  frozen the garbage collector, for document processes (8-12 MB and 11-44 ms each on Linux).
- What a method answers and what an event carries, declared on the server (E3.2, D2161): a handler's return annotation
  names a closed shape of `claudia_server.wire_shapes` (`Method.answers`, `MethodTable.answers_of`), and the
  description gives it as a method's `result` and as `event_data` (JSON Schema). Declared so far: `ping`, `log`,
  `chat_log`, `history`, `checkpoints`, `branches` and the events `command`, `history`, `chat`. The server's tests check
  every answer and event that declares its shape against it.
- **Breaking** — the protocol version at the door (D2162, D2163): `hello` must name the `protocol` the client speaks. A hello
  without it, or with a version the server does not support, is refused with the error `unsupported_protocol` and the
  close code 4426, before the password is looked at. There is no backward compatibility yet. The description names the
  supported versions (`supported`).
- Glasses in composes (E17.6, E17.3; D1840, D1841, D1857): `glasses.py` with the contract (`Gloss`, `Glasses`), the
  spelling glasses (each word checked in its detected language, alternatives worked out on request) and
  `GlassesDesk`, one per hosted text, which reads the paragraphs again once an edit pauses (`GLASSES_DELAY`), reads a
  paragraph's text once per pair of glasses whoever wears them, drops a reading whose paragraph changed meanwhile, and
  sends each wearer a `glosses` event for a paragraph whose glosses changed for her, filtered by her dismissals, to
  her window only (a viewer's too). The methods `glasses`, `glasses_wear`, `gloss_alternatives` and `gloss_dismiss`
  (composes). The hub hands its texts the language service (`Hub.languages`, set by `create_app`); `Context.glasses`
  and `Context.window`. Which glasses an owner or editor wears and what she dismissed are kept in her private notes
  (D1857): `glasses` answers them with `"kept": "document"`; a viewer or a store without private notes answers
  `"kept": "browser"`, and the window keeps them. A dismissal whose words changed has lapsed; taking glasses off drops
  their dismissals. A word the detector was not sure of that another installed language has is not glossed (the
  spelling glasses' version 2).
- The language detector (E17.2, D1856): `LanguageService.read_words(text, stated)` gives each word of a text a language
  and a confidence with the detector the server settings name (`WritingSettings.detector`, `claudia` by default; a
  name the server does not have means `claudia`), looked up at every call, so a change applies without a restart.
  The detectors are Claudia's own and those of the `.py` files in `STATE_DIR/detectors`, loaded at start; the banner
  names them, the one in use, and every file left out with why.
- Server settings ▸ Writing tools (E17.2, D1856): `GET /api/admin/settings` says `detectors` (every detector with its
  version, the one in use, the files left out) and `PUT /api/admin/settings/writing` (`{"detector": name}`) switches
  it; a name the server does not have is refused (400). `AdminContext.languages`.
- The language packages' folder is `--languages`, else `$CLAUDIA_LANGUAGES_DIR` (which the Docker image, the Debian
  package and the Windows installer set to the German and English packages they bring), else `STATE_DIR/languages`
  (D1855). A folder named in the variable that does not exist stops the start, as one given with `--languages` does.

### Changed
- The server checks its language packages at start and reads their dictionaries, thesauri and frequencies the first
  time each is asked (D1855): a start takes about 0.2 s for both, not about 14 s. A damaged file in a package is named
  on that first question (`PackageError`), no longer in the start-up banner; a missing one still is.
- A person's scrapbook (E16.8, D2122): the methods `scrapbook`, `scrapbook_image`, `scrapbook_jot`,
  `scrapbook_add_image`, `scrapbook_edit`, `scrapbook_remove`, `scrapbook_make_folder`, `scrapbook_rename_folder`,
  `scrapbook_remove_folder`, `scrapbook_file`, `scrapbook_pin` and `scrapbook_unpin` (owners and editors, never the ai;
  answered late, D1823), registered in every app by `scrapbook_methods.add_scrapbook_methods`. The key to a person's
  private notes is kept from her login for the window it opens (`SealedDocuments.take_private`, also after a recovery)
  and held by that window alone (`Connection.private`, `Context.private`); a viewer's is never kept.
  `SealedDocuments.scrapbook` and `change_scrapbook` read and change it; `private_notes.PrivateNotesStore` is what a
  store offers for it, and the memory and plain stores answer `unavailable`. A what-if preview never reaches it.
- `scrapbook_export` (E16.8, D2123): a person's own private notes as one HTML page, in her window's language
  (`scrapbook_page.notes_page`, `notes_filename`); not recorded as an export of the document.
- `scrapbook_mark_shared` (E16.8, D1113, D2124): marks a note as shared now; each note in a scrapbook answer has
  `shared`, the time or null. Only its person sees it.
- `put_picture(id, data, alt, source_name, source_path?, decorative?)` (E10.27): a picture from disk into the picture
  box of a slide; the box keeps its placeholder's frame and the picture fills it, cut to fill.
- `remove_slide(slide)` (Edit ▸ Delete Slide): a slide goes with everything on it, its notes and its planned time,
  and with the layout nobody named that it was the last slide to follow (E10.5, D1536); one step. The only slide of a
  presentation is not removed.
- The offer of a presentation (E10.5, D1533): `move_object`, `resize_object`, `rotate_object`, `set_object_style` and
  `remove_object` on a box that takes a placeholder put its slide on a provisional layout of its own; with `slide`
  they, and `write_words`, do the same for an object of the slide's layout seen there (a logo, a footer). `update_layout_instead`,
  `update_layout_preview` (`changed` with `text` for new words, `freed`, `removed`, `taken_off`) and `name_layout` answer the offer; `layouts`
  says `to_name` and `parent`.
- `GET /api/languages` and `create_app(languages=…)`: the languages of the writing tools and the sources of their
  data with their licences, for Help ▸ About ▸ Data and licences (E17.9, D1854; `languages_router`,
  `LanguageService.listing`).
- `--languages DIR` (default `STATE_DIR/languages`): the language packages of the writing tools (E17.9, D1846,
  D1852; `claudia_server.languages`, read with claudia-language), read at start and named in the banner; a package
  that cannot be read is left out with the reason, and a dictionary whose hyphenation language has no patterns here is
  named.
- computes' `export_office` takes `chart_pictures` (E6.33 #607, D1942): the PNGs the window drew of charts a format has
  no chart for, by the chart object's id; each must be a PNG of a chart object within the image limit. `chart_kinds`
  describes options of numbers and of choices, and which formats want a kind's picture (`pictures`).
- computes: `apply_named_style(sheet, row, col)`, "Apply style “Revenue”" of a cell's menu (E6.33 slice C, D1927): the
  style the cell's text names, into both slots of that one cell, in one step. A chart's figure and the panel's
  `problems` carry the colours of series from the cells that name them (D1878, D1879, D1926, D1928).
- computes' line, area and scatter charts (E6.33 slice B, D1920 to D1925): `chart_kinds` lists them, a channel says
  which channel of another kind it takes over (`same_as`) and an option may be automatic (`default` `null`);
  `preview_figure`'s `reading` says what each option is for the chart (`options`).
- computes' charts (E6.33 slice A, D1873 to D1876): `preview_figure` answers `reading` too, what the draft read and what
  there is to say of it; `update_chart(id, definition, was?, name?)` changes and renames a chart in one step and answers
  `conflict` when it is no longer `was`; `insert_chart` and `update_chart` refuse a chart with nothing to draw. A chart
  definition is of format 3 (`charts`), and `chart_figure` has dates and words in the language of the connection.
- computes' `move_to_sheet(object)`: a chart of a slide beside the cells it reads, in one step; answers the sheet
  (UX-119, D1867, D1869).
- The layout editor's methods of a presentation (E10.27, D1545–D1547; `claudia_server.layout_methods`): `layouts`,
  `layout`, `new_layout` (a copy of a layout), `describe_layout`, `add_placeholder` (text or picture; a text one's
  words, its hint, are "Click to add text" in the person's language, D1542),
  `mark_placeholder`, `unmark_placeholder` and `set_slide_layout`. The object methods take a layout id where they take a
  slide id, and taking an object of a layout away frees the slides' boxes. The `slide` read says the `layout` a slide
  follows and what lies `under` it.
- `template_change_preview(template)`, a read method of a presentation (E10.4, D1540): what Change template would do,
  counted and not done. `describe` and the admin check name only the layouts a person can choose, the hidden ones
  (Basic in a template of its own layouts) are left out (CODE-90).
- Templates (E10.4, E10.22, D1537–D1539). `claudia_server.template_library`: `template_file`, `read_template_file`,
  `TemplateLibrary` (the built-in Basic template and the files under `STATE_DIR/templates`), `describe`.
  `GET /api/templates?locale=` lists them and `POST /api/templates/{id}/upload?locale=` makes the new presentation a
  template starts, as an upload for `hello` with `create` (D1538). Server settings ▸ Templates: `GET`, `POST
  /check`, `POST` and `DELETE /api/admin/templates…` (`AdminContext.templates`, `create_app(templates=)`), the whole
  page as the answer, administrators only. Methods of a presentation: `template`, `save_as_template` (an export in
  the audit record), `change_theme` and `change_template` (`Context.template_library`). The `template` event is
  content in the audience table. The server starts with `STATE_DIR/templates`.
- `Hub(import_memory=...)` (SEC-19, D2017): reading one file may take 2 GiB of memory in a worker, and is refused in words
  past that (Linux). On macOS and Windows a file may unpack to 64 MiB a part and 256 MiB in all.
- Server settings ▸ Fonts for fonts got from font sources (E3.13 slice d, D1803–D1805): `ServerSettings.fonts`
  (`server_settings.FontSettings`: `get_open_fonts`, on by default, and `got_fonts_limit`, 2 GB by default;
  `checked_got_fonts_limit` refuses less than 100 MB). `GET /api/admin/fonts` answers `getting: {on, limit, used}` and
  a collection's `got` and `version`; `PATCH /api/admin/fonts/getting`; `GET /api/admin/fonts/collections/{id}/removal`
  says how many font files and bytes a removal deletes and how many documents open now ask for its fonts.
  `FontService.got_bytes()`, `FontService.forget_copies()`, `fonts.font_files_of()`,
  `Hub.open_documents_asking_for()`.
- Get and Get all in Fonts… (E3.13 slice d, D1800, D1802–D1804): `font_getting.FontGetter`, one per server (the register
  of Gets in progress, its limits, a got family added as a font collection of its own); the method `get_fonts`
  `families:list base:revision?` (editors and owners, never the ai; answers late, D1823) and the event `fonts_getting`
  (`EVENTS`); each row of `fonts_in_document` says `source`, `source_size` and `windows_family`, and the answer
  `getting {on, limit}`. `HostedDocument(font_getter=)`, `Hub.font_getter`, `Context.font_getter`. A removal of a
  collection waits for a running Get of its families (edge case 22).
- Fixes of the review of E3.13 slice d: a style-linked name ("Open Sans Light") is pinned to the family the source
  answered for; a family over 64 MB, or with a download over 16 MB, is not offered and its row says `too_large`;
  `waiting` only for another document's Get; Get all's line names one source once; any failure of a Get's thread ends
  it as `server-error`; `FontService.watch`/`changed` and the ephemeral `server_fonts_changed` tell every open document
  when the server's fonts or the getting of fonts change; `DELETE /api/admin/fonts/collections/{id}` takes the counts
  the page showed (`removal`) and answers 409 with the new ones when they changed; `FontGetter.removing(families)` holds
  them; the page, the removal's walk and forgetting copies run in a thread; `fonts_in_document`'s `getting.at_once`.

### Changed
- The import diet (E3.15 S1, D1890): `claudia_server`'s names load when they are first used (PEP 562), and a document
  process loads neither the web server nor the readers and writers of office files nor the other apps nor
  `claudia_render` until something asks for them. The server starts in about 1.0 s and 88 MB instead of 1.55 s and
  119 MB. `formats.FORMAT_APPS`; font changes go through `font_changes` (`change_fonts`, `add_got`, moved from
  `admin_fonts`).
- Removing a font collection in Server settings ▸ Fonts also deletes the WOFF2 copies made of its files for browsers,
  each only if no font the server still has is the same file (D1805). `font_admin_routes` takes a
  `FontsPageServer` (the settings, how to save them, the documents open now) instead of `access_secret_set`.
- **Breaking** — a chart's `definition` is `{title, legend, subplots}` (D1861).
- `export_office` answers late (E3.17, D1822, D1823): the file is made in the worker pool while the server answers
  everybody else, from the document as it was when it was asked for; the answer names that `revision`, and always has
  `losses`. One export at a time per person and document, a full pool and a worker that died say so (`busy`,
  `internal`); the export is recorded when its file reaches the window. `MethodTable.method(..., late=True)` and
  `Later` are how a method answers late; `describe` says `late` of every method; `answered` does a late answer's work
  for a caller with no window. `ERROR_CODES["busy"]` says what else is busy now.
- Every office format is reached through its `claudia_office_io.OfficeFormat` (`office_formats.FORMATS`, D1821): one
  rule for what a file changed in place and a file written anew say they do not hold (CODE-107, CODE-109).

### Removed
- **Breaking.** The worker pool every document of a server shared (E3.15 S5, #709, D1882): `Hub(max_workers=,
  max_waiting=)`, `Hub.workers`, `HostedDocument(workers=)`, `HostedDocument.workers`, `Context.workers`;
  `HeavyDispatcher(workers=, timeout=)`, `heavy_dispatch.DEFAULT_TIMEOUT` and `heavy_dispatch.Submittable`. Each document
  has its own executor instead, and the server's tokens bound them all. `WorkerPool` and `PoolBusy` stay.
- **Breaking.** `Gateway.prepare()`: hashing ahead of a request is the session's now (`app_host.LocalSession.handle`).
  `Gateway.module_for()` answers an `app_host.AppHost`.
- **Breaking.** The method `font_report` (E1.9, D1306) and `claudia_server.font_report`: the notice on opening reads
  `fonts_in_document` (E3.13 slice i, D1051).

### Added
- `chart_kinds` (the catalogue of chart kinds, D1860) and `preview_figure` (the figure of a draft, D1863).
- `fonts_in_document` in every app: every font the styles ask for and what it is shown with here, in five words
  (E3.13 slice g, D1042); a step that first asks for a font pins its files (D1043); documents keep fonts beside their
  history, and a download carries only those a style or checkpoint asks for (D1044).
- `font_file` in every app: the files a document is drawn with, for its own people only (E3.13 slice h, D1045, D1046).
- Imports keep the fonts an odt, odp, ods or docx file carries, refusals say why (`problem` in the rows); exports embed
  kept fonts; the unencrypted Claudia export is format 3 and carries them (E3.13 slice j, D1048–D1050).
- `check_font_file`, `add_font` and `add_font_to_server` in every app: Add font… and Add to server…; a font of a
  *This server* collection never leaves with a download or an export (E3.13 slice k, D1056–D1059).
- `replace_font`, `use_this_version` and `keep_server_fonts` in every app (E3.13 slice i, D1052–D1054);
  `fonts_in_document` rows have `used_by` and `stays_on_server`, a missing font's `stand_in`, and the answer
  `keep_server` (D1053, D1055).
- `fonts_in_document` rows have `on_server`; the answer has `imported_from`, `limits` (`{font, document}`) and
  `keep_server.kept`; `check_font_file` answers `may_go_to` and `axes`; `font_file` answers `stays_on_server`, and print and PDF
  lay such a family out with another font (E3.13 review, D1059).
- A server has a name of its own: `PUT /api/admin/settings/name`, `name` in `/api/admin/settings` and in the public
  `/api/admin/status`; a history line names the server by it, or says "this server" (D1060); the pages' label of a
  server prefers it (D168).

### Changed
- `add_table` in composes: a table put into an empty paragraph takes its place (UX-104, D1785): the paragraph before
  takes the empty one in and the table hangs from its end, in the one history entry "Add table"; undo gives the empty
  paragraph back. An empty first paragraph, one after a table of contents and one something hangs from stay.
  `add_table_methods` takes `make_room` for this (default: nothing to make room for).
- `export_office` of a kept pptx says what the patch could not keep (`turn`, `flip`), as odp, docx, xlsx and ods do
  (D1722).
- **Breaking.** The glossary's word is **proposal** (E1.18, D1439). On the wire: `suggest`, `suggest_words`,
  `suggestions`, `accept_suggestion` and `reject_suggestion` are `propose`, `propose_words`, `proposals`,
  `accept_proposal` and `reject_proposal`; the event `suggestions` is `proposals`; `chat`'s `ai_mode` takes `"act"` or
  `"propose"`. In the code: `restore.Proposal` is `RestoreProposal`, `ai_mode.SUGGEST` is `PROPOSE`,
  `apps.SUGGEST_METHODS` is `PROPOSE_METHODS`, `Ai(suggest_methods=)` is `Ai(propose_methods=)`. The stand-in still
  reviews when asked with "suggest", and now with "propose" too.
- The journal is written off the event loop (PERF-02, D2010–D2015): a slow disk under one document no longer stalls
  every other document of the server. Each store seals its records on the loop and hands them to the document's
  `journal_queue.JournalQueue`; a thread of the hub's journal pool (`Hub.journal_threads`, 4 threads) writes what
  waits with one `fsync` per batch. Without a running event loop a record is written inline, as before.
- Nothing that carries an edit's content leaves the server before the edit is on disk (D2010, D2012): every answer, a
  `ping` too, every event but presence, typing, `joined` and `left`, and the welcome wait, per connection and in
  order, for the edits queued before them. `Connection.release`, `HostedDocument.journal_position`.
- Packing, a redaction's rewrite, key renewal, release and the sealed copy write what is queued first (D2015).

### Added
- Two error codes: `busy`, a writing request refused before it is handled while the document's queue holds more than
  64 records or 4 MiB (D2014, `MethodTable.writes`, `HostedDocument.journal_full`), and `not_saved`, an answer whose
  edit could not be written (D2013).
- `protocol.NOT_SAVED_CLOSE` (4507): when a sync fails, the journal is cut back to its last synced record, every held
  answer is refused with `not_saved`, every window is closed with 4507 (the apps connect again) and the document is
  evicted without packing (D2013). `HostedDocument.connect(..., hang_up=)` and `Connection(..., hang_up=)` close a
  window with a code; `Connection.not_saved`, `HostedDocument.not_saved`; `journal_queue.NotSaved`.

### Fixed
- An export to an office format reads the kept original in a thread, not on the event loop (PERF-17, D2022):
  `office_export.export_job` gives the job and a `KeptToRead`, which `export_later` reads just before the file is made.
- A journal write whose `fsync` failed left the record in the file: written and flushed, it came back after a restart
  although the change had been refused. The journal is now cut back first (both stores).

### Removed
- **Breaking** — the protocol's `apply` method is gone (D2016; SEC-25, SEC-30). It ran a change sent in its stored
  form `{k, s, d}` and so walked around the checks of every app's own methods; no client sent it. A person's change
  comes in only through an app's named methods (`set_cells`, `replace_text`, `add_object`, ...). The messages of its
  refusals left the catalogs. `PROTOCOL_VERSION` is 3.

## [0.47.0] - 2026-11-28

### Changed
- **Breaking.** The glossary's word for the one non-human user is **ai** (E1.18, D1435, D1437): `claudia_server.assistant`
  is `claudia_server.ai` and its class `Assistant` is `Ai`; `Account.assistant()` is `Account.for_ai()` and the flag
  `Account.system` is `Account.is_ai`; `HostedDocument.assistant` is `.ai`; `Hub(assistant=)` is `Hub(ai_factory=)`
  (the attribute `Hub.ai_factory`); `model_assistant_for`, `stand_in_assistant_for` and `routed_assistant_for` are
  `model_ai_for`, `stand_in_ai_for` and `routed_ai_for`; `admin_api.assistants_for` is `ai_factories_for`;
  `AdminContext.ai` is `AdminContext.ai_runtime`; the command-line flag `--no-assistant` is `--no-ai`, and `--ai
  MODEL_DIR` is `--ai-model-dir MODEL_DIR` (a bare `--ai` now stops the server at start as an ambiguous option; the
  launcher's `./start.sh --ai` is unchanged). `ServerSettings.ai` and the key `"ai"` of the settings file keep their
  names. Messages and help say "the ai" (German: "die KI"), never "assistant" or "AI user". Names only, no change of
  behaviour, except that the identity line of the prompt no longer calls the model "an assistant". The chat format's
  own role name `assistant`, in the messages sent to a language model, stays.

## [0.46.0] - 2026-11-25

### Added
- A person's private server (E8.5, D1620; CODE-99): `create_app(owner_key=...)` and `--owner-key-file FILE` make the
  server answer `GET /api/owner?challenge=<64 lower-case hex digits>` to this computer with an HMAC of the challenge
  and the port it listens on (`owner_proof.py`), so that her desktop apps use it only when it proves to be hers.

### Security
- What a person may read of the chat and the history is decided in one place, `audience.Reader` (D2008), which every
  way out asks. An owner's export with history no longer carries the private messages between other people (SEC-24).
  An office export (odt, docx, xlsx, ods, pptx, odp) made by somebody whose role does not hold the history says
  neither who made or changed the document nor when; her open suggestions are dated with the export (SEC-26).
- `apply` refuses with `forbidden` a change only the server makes (SEC-25, D2007), also inside a batch: an editor could
  replace the document with a raw `core.Import` and write checkpoint, redaction and restore records that skip their
  methods' checks. `tests/command_senders.json` lists who may send each kind of change, so a new kind is reviewed.
- A picture's path is saved only when the person wants it, and then everyone who can open the document reads it
  (SEC-27, D2009). `add_image` with an empty `source_path` stores no path (not in the state, the history or an export). A
  saved one is the same in `slide`, `objects`, the `objects` event, `snapshot` and the exports; before, the event and
  `objects` hid it from all but the importer while `snapshot` and the exports did not. The hub sends every event's
  `to_data()` to everyone again (no per-person `to_data_for`). In the web app, Insert ▸ Image has "Don't save the
  path" (unticked) with the hint "Everyone who can open this document sees it." when a desktop shell said where the
  picked file is; a browser never knows it and shows no box.

### Added
- `HeavyDispatcher.idle()`: returns when every heavy call sent to the workers so far is answered (PROC-69).
- `WorkerPool(make_executor=)`, `FontService.make_webfont`, `hyphenation.main(argv, download=)`: what a test needs to
  give instead of replacing a private name (CODE-106).
- `HostedDocument.rendered()`: returns when every picture asked for so far has been made or given up, as
  `Assistant.idle()` does for questions (D1662, PROC-66). `MemoryProvider` stamps a new document with its `clock`
  option.
- An owner's export that is imported brings the history and chat of the original as one read-only note of its
  `core.Import` step (PROC-37, D2005): `log` gives that step `original`, `[{when, who, what, said}]` oldest first (each
  step as the original's history said it, each chat message for everybody; private messages stay out). The upload
  answer of an export says `with_history`, so the import dialog says that the names stay as text.

### Changed
- `KdfPolicy` has no `_set` any more (only its tests used it).
- `formats.import_state` answers an `Imported` (`state`, `losses`, and an export's `history` and `chat`) instead of a
  pair; `formats.export_made` answers whether the export brings a history as a third value. Both are internal.
- The refusals of the HTTP routes (the server settings and the uploads) are said in the first language of
  `Accept-Language` when they are the server's own messages; a refusal with more fields is a `Refused` (`retry_after`,
  `reason` as before); `message_of` keeps the message of a `ValueError(msg(...))` (CODE-92, D2003).

## [0.45.0] - 2026-11-24

### Added
- `create_app(..., api_docs=False)` and the command-line switch `--api-docs`: the interactive API description at
  `/api/swagger` is served only when asked for, because FastAPI's page loads its script from a CDN; the landing page
  links it only then (SEC-14).
- `Hub.tell_open_documents(kind, data)`; when the administrator changes the AI provider, every open document hears
  `ai_consent_changed` (data `{provider}`, no sender), so an open window asks again who answers `@ai` (UX-75).
- A chart becomes a slide (E6.31 step 3, D1475): computes' `insert_chart(definition, show_as, place, name?)` makes a
  chart with its definition in one step, as a new slide after a tab (`slide`, `{after}`), on a slide (`on_slide`,
  `{slide}`) or floating on a sheet (`sheet`, `{sheet, row, col, w, h}`); `move_to_slide(object)` puts a chart of a
  sheet on a new slide after it. A new slide is the next free "Slide n" in the language of the request. computes'
  `remove_object` takes a chart's definition and a slide left empty along. `free_name(kind)` (every app) is the next
  free generic name of a kind, in the language of the request.

### Removed
- **Breaking** — the chart tabs (E6.31 step 3, D1475): computes' `charts` as the list of the tabs, `add_chart`,
  `remove_chart`, `add_diagram_object` and the event `charts`; a chart is made with `insert_chart`, and `charts` lists
  the charts' definitions now (D1476).

### Changed
- The server's own certificate is no longer an authority (`ca=False`, no certificate signing); one made before is
  replaced at the next start, so a pinned fingerprint changes once (SEC-06, D2001).
- `PUT /api/admin/settings/typeset` keeps a program only when it names itself as XeTeX or pdftocairo, run once in the
  typesetter's sandbox; otherwise 400 with a sentence (SEC-16, D2002).
- computes' `export_office` writes a slide as a tab of its own with its objects where they were, and no longer reports
  `slide` among the losses (E6.31 step 5, D1477 to D1479; `claudia-computes-io`).
- **Breaking** — the chart names of E1.18 (D1476): computes' `diagrams`, `define_diagram`, `update_diagram` and
  `forget_diagram` are `charts`, `define_chart`, `update_chart` and `forget_chart`; `chart_figure(chart)`; the id of a
  chart's definition is answered as `chart` (by `define_chart` and `insert_chart`), the event of a definition is
  `chart`, and the kind of a chart object is `chart` everywhere, `free_name("chart")` included.

## [0.44.0] - 2026-11-24

Skills and persona per app (E7.2, D1560–D1563), and what came with it.

### Added
- **`ai_guidance`** (D1560–D1562): `Guidance`, `Skill`, `load_guidance` and `parse_skills`. Each app ships `ai/persona.md`
  and `ai/skills.md` in its package; `load_guidance(model_cls)` reads them, and `Guidance.skills_for(offered)` gives the
  skills whose requests are all offered to the asker. A test holds persona and skills of an app to 6,000 characters.
- `ModelParts.guidance` and the `guidance` parameter of `ModelEngine`: the persona and skills the model is given.
- **`help_search` and `help_topic` as requests that look** in the workbook, text and slide lenses (D1563), shown as plain
  text, not fenced as data. `HELP_METHODS` and `show_help` in `claudia_server.lens`.
- The AI page edits the answer length of the provider that is chosen: Claude's `claude.max_tokens` has a field of its own.
- `ClaudeSettings.max_tokens` (default 4096): Claude's own answer length (CODE-82, D1564). `AiRuntime.claude_runner` uses
  it; `AiSettings.max_tokens` (512) is the local model's. `PUT /api/admin/settings/ai` takes `claude.max_tokens` (at
  least 1); settings saved without it read as 4096.

### Fixed
- The examples of a request in the computes and creates lenses showed doubled braces to the model (CODE-81).
- A final answer of the model with no text was shown as "I have nothing to add."; it is "I could not comply." when nothing
  was changed and "I made these changes: set_cells x2." when something was (CODE-82, D1565).

### Changed
- **One owner per document in the consent texts** (D1499). The words about Claude's consent say "the owner" where they
  said "the owners": the note under an answer ("Claude is not allowed in this document. The owner can change that in
  Preferences ▸ AI…", `ai_desk.NOTE_NOT_ALLOWED`) and the two refusals of `set_ai_consent`. German is updated with them.
  The wire format is unchanged: `ai_consent` still lists `owners`.

## [0.43.0] - 2026-11-23

### Added
- **`Lens.outline`** and **`OutlineLens`** (CODE-80, D1568): a lens's start without anything a person wrote (counts and
  ids). `ModelEngine` uses it, without a parameter, for a runner whose model is remote. A lens written outside this package
  must add `outline`. The local model's first message is unchanged.

## [0.42.0] - 2026-11-22

### Added
- **Claude as a provider of the `@ai`** (E7.11, D1490–D1499). `AiSettings.provider` (`"stand-in"`, `"local"` or
  `"claude"`) and `AiSettings.claude` (`ClaudeSettings`: model, confirmation, key), with `load` and `public` (the key is
  never in `public`). `AiRuntime.desk` (a `ProviderDesk`: who answers a question, whether Claude is offered, the last
  failure), `AiRuntime.anthropic_key` and `anthropic_url`, `claude_model()`, `claude_runner()` and `key_in_use()`.
- Consent per document (D1490, D1491): `SealedDocuments.record_consent` and `consent_rows` keep the second sealed list
  of the document file; `Assistant.answering(consent)` and `offers_claude` say who would answer now, and the same on
  `HostedDocument`. The `ai_consent` view says `{provider, allowed, by, at, owners, history, answering, offered}`;
  `set_ai_consent` (owner only) and the ephemeral `ai_consent_changed` tell the others.
- The administrator's page (D1495): `PUT /api/admin/settings/ai` takes `{provider, model_dir, device, max_tokens,
  timeout, claude: {model, key, remove_key, confirm}}` and refuses with 400 `{detail, reason}`; the settings say
  `ai.answering`, `ai.last_error` and `ai.claude` (`key_set`, `key_tail`, never the key). Start option
  `--anthropic-base-url` (hidden, for tests).
- Every answer says who gave it (D1493): `Say.via`, kept as `ChatRecord.via`. A failure of Claude is said in words, with
  no silent fallback (D1492); switching Claude off ends a running question before its next step (D1497).

### Changed
- **Breaking** — `ModelEngine(runner, tools, lens, *, memory=None, budget=…)`: `memory_turns` is gone; the earlier chat
  is a shared `ConversationMemory`, and goes with the next question whoever answered (D1498). `runner` is any
  `Answerer`.
- **Breaking** — `AiRuntime` takes `desk`, `anthropic_key` and `anthropic_url` instead of `runner`; `runner` is a
  property of the desk. `Task` takes `consent`, a function that says what the document allows.
- The server settings page *Config* is *Preferences* (D1494) and the AI settings moved to the AI page.

### Fixed
- A refusal of a model reaches a person in her language (CODE-78, D1510): `i18n.message_of(error)` keeps the
  template of a `claudia_core.Refusal`, every `command_error` and `bad_request` that passes on a model's refusal uses
  it, and `localized` says a message that fills another message in the same language. The reasons of the style
  deletion targets are said in the connection's language.

### Security (SEC-12)
- **The first administrator needs the setup code** (D1370, D1371), on every server: `POST /api/admin/setup` takes
  `code` and answers 403 for a wrong one, 429 with `Retry-After` after too many tries (the sign-in's waits) and 409
  once somebody is named. The code is made at every start that ends with no administrator, printed in the start-up
  report with a link (`/admin#setup=...`, D1372) and written to `admin/setup-code` of the state folder (0600); no
  answer contains it. **Breaking** for a client that called `setup` without it.
- A server behind a proxy counts as exposed whatever its `--host` (D1374, `hosts.is_exposed`).

### Added
- `describe()` (served at `/api/<app>/protocol`) names every event the server can send under `events`: the state events
  of the apps (`cells`, `objects`, `tabs`, ...) too, each with a word on what it is (`protocol.STATE_EVENT`), from
  `audience.EVENT_RULES`. The web tests' fake server (E11.7) checks the events it pushes against it.
- A workbook's slides on the wire (E6.31 step 2, D1473): `tabs` (`{kind, id, name}` in their one order) and the event
  `tabs`, which replaces `sheets`; `slide` (the objects of a slide); `add_object` (a text box or a shape, on a slide only)
  and `shapes`; `add_image`, `add_container`, `move_object` and `resize_object` take a slide's `slide`, `x` and `y`
  as creates does, beside a sheet's `sheet`, `row` and `col`. `computes_methods_with(library)` for a server's own shapes.
- Computes' `search_find`, `search_preview` and `search_replace` look at the words on a workbook's slides too (UX-72):
  a match there is at `{slide, object, source}`, a scope may be `{slide}`, and `leave` takes those places; a
  replacement of cells and words is one step in the history.
- `GET /api/admin/status` says `setup_code` (whether one is asked for); `POST /api/admin/setup-code` checks a code
  without naming anybody; `GET` and `DELETE /api/admin/reset-note` (signed in): the note of the last reset (D1375).
- Start options `--reset-administrators` (D1375: the administrators only; `admins.json` is kept aside, settings, fonts
  and documents stay) and `--admin NAME` with `--admin-password-file FILE` (`CLAUDIA_ADMIN`,
  `CLAUDIA_ADMIN_PASSWORD_FILE`; D1376: only while there is nobody). Modules `setup_code` and `admin_start`;
  `AdminContext.setup_code` and `AdminContext.reset_note`; `AdminDirectory.check_new` and `AdminDirectory.clear`.
- The container takes `CLAUDIA_ADMIN` and `CLAUDIA_ADMIN_PASSWORD` (`docker/entrypoint.sh`).
- `add_paragraph_after` (`block`) in composes (D1331): an empty paragraph after a paragraph and after what hangs from
  its end, such as a table at the end of the text; returns `{revision, block, offset}`. It reads the content (D1261).
- `add_image` takes `fit` in every app (D1332): `w` × `h` are then only the most; the picture is shown at its own size
  within them, at least as tall as the body text and within its room, with its proportions.
- **What-if methods** in every app (D1308): `what_if_start` (`at?`), `what_if_apply` (`token`, `method`, `params`),
  `as_what_if` (`token`, `method`, `params`), `what_if_changes`, `what_if_commit` (`token`, `via?`) and `what_if_drop`.
  A what-if is private to the person who started it (three each, twelve a document, dropped after 15 minutes idle or
  when their last window closes); a write on it is one of the app's own methods, answered with the person's own rights,
  and nothing else of the document is reachable (`NOT_TRIED`). `what_if_commit` answers `{applied: false, reason,
  conflicts}` when somebody worked on the same places since, and changes nothing.
- **`font_report`** in every app (E1.9, D1306): the fonts the document asks for that this server does not have, each
  with its stand-in (`{checked, missing: [{family, stand_in, closeness}]}`). A read for anybody; it never blocks, and
  getting a font stays the administrator's (Server settings ▸ Fonts). `Context.font_catalogue` and the hub option of
  the same name carry the catalogue.
- **`export_choices`** in a text (E1.13 A4): `{descriptions}`, how many paragraphs have a description that `export_office`
  could write as a review comment. The export dialog shows its tick only above zero. A read for anybody.
- **`export_office`** of a text takes `description_comments` (default off, E1.13 A4-A6): what a person wrote about a
  paragraph is written as a review comment by the person who exports, dated that day. A name a person gave is always
  written as a bookmark; a generic or worked-out one is not. A file that an import kept cannot be patched with
  comments: the answer is a new file and its `losses` say `not-patched`.
- An import names every thing of the file that has no name (a slide, a paragraph), in the language of the one who
  imports, in one pass (`import_state(fmt, data, locale)`, `thing_names.name_unnamed_things`).
- **`name_and_describe_range`** (`range`, `name`, `description`) in a workbook: the *Name & describe…* dialog for cells that have no name yet; it asks for the name, since a range is not a thing without one, and writes name and description as one step.
- **`thing_details`** (`id`) and **`name_and_describe`** (`id`, `name`, `description`, `decorative`): the two methods behind
  the one *Name & describe…* dialog for every thing (D1317, D1318). The second writes name and description as one step
  of the history, so one Undo takes both back, and writes nothing when nothing changes. `blocks` says each paragraph's
  `description` when it has one.
- `thing_names.is_generic_name`: whether a name is the one a thing got by being made, in any language; only a name a
  person chose is written to a Word or OpenDocument file as a bookmark (D1311).
- CPU-bound work off the event loop (E3.5, D37, D134, D1314, D1316). **`workers.WorkerPool.max_waiting`** bounds how many
  submissions may be in flight at once across every document the server holds, as `Assistant.max_waiting` bounds one
  document's question queue. Past the bound `submit` raises the new **`PoolBusy`** at once, before anything reaches the
  executor: never queued, never run inline instead. `Hub` takes `max_waiting` too (`DEFAULT_MAX_WAITING`).
- **`heavy_dispatch.HeavyDispatcher`**: one per workbook document (`Hub.open` attaches it, `HostedDocument
  .heavy_dispatch`). It watches `claudia_computes.calc.Calculator.pending_heavy`, runs what it can safely resolve on the
  hub's `WorkerPool`, and applies the answer through the `computes.ApplyCalculated` command, or discards it when the
  document moved on while the worker ran (D37: "a worker computes on a copy at revision r and its result is discarded
  if the inputs changed"). Only a deferred call that *is* the whole formula (`=HEAVY(...)`, not `=HEAVY(...)+1`) is
  resolved, a deliberate limit of this first slice (D1314).
- **`heavy_dispatch.Submittable`**: the `submit(fn, *args, **kwargs)` shape `HeavyDispatcher` needs from a pool, so a
  test can stand in a fake one.


### Changed
- It depends on `claudia-document-file` (was `claudia-container`, D1430, E1.18): imports and `ContainerError` →
  `DocumentFileError` follow; nothing on the wire changes.
- `claudia_server.audience` speaks of the glossary's parts (D1434, E1.18): `Rule.part` (was `Rule.domain`) and
  `may_read(role, part)`; nothing on the wire changes.
- **Breaking** — a paragraph on the wire (D1430, E1.18): composes' `blocks` is `paragraphs`, and the ai's paged
  reader that was called `paragraphs` is `read_paragraphs`; every parameter and answer that named a paragraph `block`
  says `paragraph` (`add_paragraph_after`, `replace_text`, `set_style`, `move_object`, the object methods' place, the
  list methods, `continue_list`, search places, the style target `{paragraph}`); the anchor kind is `paragraph`; the
  events `paragraph_fields` and `paragraph_generated` (were `block_fields` and `block_generated`).
- **Breaking** — containers on the wire (D1430, E1.18): the methods `container_types`, `containers`,
  `add_container` (answers `{object, container, revision}`) and `set_container_source` (answers `{container,
  revision}`) were `rendering_types`, `renderings`, `add_rendering` and `set_rendering_source`; the object kind is
  `container` and the event `container` (were `rendered` and `rendering`). The module is `claudia_server.containers`
  (was `rendered`), with `add_container_methods`. A new container is called "Container N" (was "Diagram N").
  The render desk, `render_result` and the claudia-render package keep their names: rendering is what they do.
- **Breaking** — on the wire, the slide, sheet or paragraph an object is at is its `holder` (D1430, was
  `container`): in every anchor, in an `objects` region (`presence`, `lock`, a step's focus) and in the `objects` event.
- **Breaking** — the glossary's words (D1430): `AiTurn` (was `Step`, what the ai says or calls); the methods
  `branches` and `peek_branch(branch)` (were `lines` and `peek_line(line)`), `propose_switch(branch)`, and `branch`/
  `branches` in the welcome and in the answers (were `line`/`lines`).
- `move_object` in composes may take an object to another paragraph (D1351); it is refused with `locked` where a
  colleague is writing.
- The first picture of a container added with `fit` is sized by `claudia_core.new_object_size` (D1332, D1333): at least
  as tall as the body text, with its proportions (a 43 × 12 formula is 72 × 20 in a text, not 43 × 20), within the room
  it has. `rendered.fit_within` is gone.
- A paragraph a person makes (typing Enter, pasting lines, `replace_text`, `replace_words`, `add_paragraphs`) is named
  when it is made, with the first free "Paragraph N" in the language of the connection (D1310). `name_unnamed` names the
  paragraphs of a text from before that. **`rename_thing`** is refused for a heading, which is called by its words
  (D1311). `paragraphs` leaves out `name` for a heading and for a name a paragraph got by being made.
- `formats.import_state(fmt, data, locale=DEFAULT_LOCALE, *, state_schema=None)`: the locale of E1.13 stays the third
  positional parameter, the `state_schema` of D1272 (0.40.0) is keyword-only since E1 and E2 were merged.
- E1's new methods and the `thing_described` event read the content under D1261 (`tests/method_reads.json`);
  `what_if_start` with `at` is `forbidden` to a viewer, since an earlier step is the history.
## [0.41.0] - 2026-11-19

### Added
- Roles can change and people can be removed (D1263, E2.3). Methods `change_role {name, role (editor|viewer)}` and
  `remove_person {name}`, owners only; an owner is refused with `command_error` (ownership is handed over). Both answer
  after the keys are renewed. `PeopleDirectory` (`set_role`, `remove_person`) is implemented by `SealedDocuments`.
- Ephemeral events `role_changed {user, role}` and `person_removed {user}`. The hub updates the person's open
  connections at once: the new role applies before the event is delivered; a removed person's connections get the
  event, then no more events, and their requests are answered `forbidden`.
- A renewal runs on the event loop under the document's lock, not off it as D1263 sketched: appends would race with the
  rewrite of the file. For a normal document it takes about as long as writing the file once.

### Changed
- Reads of `change_role` and `remove_person` are `content` in `method_reads.json`.

## [0.40.0] - 2026-11-19

### Added
- Everything that leaves a document is recorded (D1271, E2.9). `Method.leaves="export"` on `export_content`,
  `export_office` (all three apps) and the new `export_claudia`: after the method has answered, `MethodTable.dispatch`
  records who (the account), when, the format and the parts through `Context.record_leaving` and
  `AuditDirectory.record_audit` (`SealedDocuments`: with the keys the open document holds, so a viewer's export is
  recorded). New methods `report_output {kind: print|pdf, format, pages}` (the window reports a print or a PDF; the name is
  the connection's; 20 a minute per person, error code `too_many`; `MAX_REPORTED_PAGES`) and `audit_log` (reads history:
  owners and editors). The ephemeral event `audit_recorded` is classified as history, so a viewer is never sent it; the
  sender is not sent it either. `tests/method_reads.json` lists the new methods.
- `export_claudia {include_history}` gives Claudia's unencrypted zip (D1270): `{format: "claudia-unencrypted", filename,
  content_type, data, parts}`; the history and chat only for an owner (`forbidden` otherwise).
- An unencrypted export is imported as a new document (D1272): `formats.sniff` knows `claudia-export `,
  `import_state(fmt, data, state_schema)` returns its state (refused if another `state_schema`), `Hub.state_schema` and
  the provider's `state_schema`, `UploadDesk` takes `.zip` exports (`format: "claudia-export"`, `kind: "Claudia export"`,
  `made_by`, `made_at`) and keeps no original for them. The document starts with one `core.Import` step; the importer is
  its only owner. The history and chat parts of an export are not read back yet.
- `formats.export_made(data)`: who made an export and when, from `export.json` alone.
- `AuditDirectory` (a runtime-checkable protocol), implemented by `SealedDocuments` (`record_audit`, `audit_rows`); a server that keeps plain files or memory records nothing.

### Changed
- `PROTOCOL_VERSION` stays 2: the new methods and the new upload fields are additions.

## [0.39.0] - 2026-11-19

### Added
- A viewer is shown the content and nothing of the history or the chat (D1261, SEC-17). `claudia_server.audience`
  (`EVENT_RULES`, `EPHEMERAL_RULES`, `shape_for`, `may_read`): every pushed event is classified once as content, history
  or chat, and each connection is sent what its role's keys open; owners and editors get everything, a viewer gets
  content events unchanged, a `command` event reduced to `{type, revision}`, a `branch` event to `{type}`, and nothing
  from history, checkpoints, chat, redactions or restores. What nobody classified goes to owners and editors only.
  `welcome` for a viewer carries no checkpoints, lines, proposal or returned text.
- `MethodTable.method(..., reads="content"|"history"|"chat")`, `Method.reads` and `describe()["reads"]`: a method says
  which part of the document it shows, and a viewer who calls one that reads the history or the chat is refused with
  `forbidden`. 12 methods read the history, 1 the chat (`chat_log`); `tests/method_reads.json` pins the list.
- Failed logins wait (D1266, SEC-11): `LoginThrottle` (`login_throttle.py`). Three free tries, then 1, 2, 4, 8 … seconds,
  at most 30 per address and 10 per document and name; forgotten after 15 quiet minutes; in memory, so a restart forgets
  it (D1276). A login inside a wait is refused before any hashing with the error code `too_many_tries`, close code 4429
  and `retry_after` (whole seconds); the administrator's sign-in answers 429 with `Retry-After` and `retry_after`.
  `create_app(login_throttle=...)`, `Gateway.login_throttle`.
- Requests that confirm a password no longer hash on the event loop (SEC-21): `set_details`, `download_claudia`,
  `change_password`, `add_user`, `leave`, `delete_document`, `propose_owner` and `accept_owner` say so with
  `Method.hashes`, and the gateway hashes in a worker thread behind its hashing cap before handling them
  (`Gateway.prepare`, `Connection.hashing_for`, `MethodTable.hashes_of`, `WarmableDirectory.warm`,
  `SealedDocuments.warm`).
- The cost of password hashing for new documents is measured by the server at start, in the background, to take about
  0.75 s (D1267): `KdfPolicy` (`kdf_policy.py`), `SecuritySettings`, `PUT /api/admin/settings/security
  {kdf_target_seconds}` (0.1 to 30), and `kdf` in `GET /api/admin/settings`. `SealedDocuments(kdf=...)` takes a function
  as well as a value. Documents made before keep their cost.

### Changed
- A viewer's `ping` is how a window learns the revision; the history, the log and the checkpoints are not asked for.
- The `sealed` refusal of a viewer who is first at a sealed document now says what will happen (D1262).

## [0.38.0] - 2026-11-19

### Added
- `download_claudia` (D110, D1270, E2.12), for every role: the document as Claudia's own sealed file, for File ▸ Download.
  `{password}` is the person's own current password, which also finds their slot; the answer is
  `{format: "claudia", filename, content_type, data (base64), parts}`. An owner gets the whole file, an editor the file with
  only her own slot, a viewer only what the content key opens. `unauthorized` for a wrong password, `unavailable` on a
  server without Claudia files. `SealedCopyDirectory` is the protocol a directory implements for it (`SealedDocuments`
  does, with `sealed_copy`, which packs an open document first so the file has what was said so far).
- `--proxy-hops N` and `create_app(proxy_hops=N)` (D1275, SEC-02): with `--behind-proxy`, a connection is counted by the
  `X-Forwarded-For` entry that many places from the right (default 1: the one the nearest proxy appended), not by the
  proxy's own address. `claudia_server.client_address` (`ClientAddress`, `forwarded_address`). The banner says how people
  are counted, and the log says once if a trusted proxy sends no usable header.

### Fixed
- Behind `--behind-proxy` every client had the proxy's address, so the per-address caps (waiting sockets, lookups,
  uploads) were one cap for everybody (D1275).

### Changed
- `rotate_object` refuses a table (D1232, D1224): "A table does not turn", as it refuses a chart. A table in a text never
  had a rotation in the file formats or the clients, so no document holds one; a client that sent it got a turned table
  nobody could see turned back.

### Added
- `set_text` and `write_words` in composes (D1232): the words of a text box or a shape in a text, written as a person types
  them. They moved from `creates` to `claudia_server.shape_methods`, next to `add_object`, so both apps have them; their
  behaviour in creates is unchanged.
- `add_rendering` takes `fit` (D1229): `w` and `h` are then only the most the container may take, and its first
  picture is shown at its own size if that is smaller (never below 20 units a side). Without it nothing changes.
- Tables in a text over the wire (E9.32, D1212): `tables` (each definition with `used_by` and its derived `totals`),
  `add_table`, `remove_table`, `set_entries`, `insert_rows`, `delete_rows`, `move_rows`, `sort_rows`,
  `insert_columns`, `delete_columns`, `move_columns`, `set_column`, `set_table_options`, `merge_cells` and
  `split_cell`, all by the ids of rows and columns (`claudia_server.tables`, `add_table_methods`, `TABLE_METHODS`).
  Typing in a box is `replace_text` / `replace_words` with the box's id; a line break written into a box is a space.
  The event of a table change is `{type: "table", id, definition}`.
- Search looks in the boxes of tables: the kind `table`, with the place `{block, table, row, col}` (`search_find`,
  `search_preview`, `search_replace`; a held box is skipped and the holder named).
- The assistant reads tables (`tables`, the orientation, the report of a change) and, in act mode, makes and changes
  them with the table methods (`apps.MODEL_METHODS`); none of them is a suggestion.
- The preview of a redaction (D721, E3.14): `redaction_plan` keeps the planned state under a token (`plan`) and names
  the places to mark (`regions`); `as_planned` answers a view's read requests from that state, as `as_of` does for an
  earlier step. The views of the three apps draw the preview with what they already have.
- The history view of a step (`log`, `steps` of a plan) says its `kind` and whether it is `redacted`.

### Changed
- `search_find` counts texts of the kind `table` too: `counts` has the key `table`.
- `objects` (composes) gives an object's `ref` in place of `shape`, `image`, `diagram` and `rendered` (D1211).
- A new object is named "Table 1", "Table 2", … in the language of the person who made it.

### Removed
- `claudia_server.composes_lists`: its methods are `structure_methods`'.

### Fixed
- An uploaded file is judged by `claudia_opc_io.check_package` before any reader opens it: a zip that unpacks to far too much (a part over 256 MiB, 512 MiB together, a part that compresses 250 times over, more than 10,000 parts) is refused with a sentence, not read whole in a worker (SEC-15). `claudia-opc-io` is now a declared dependency.
- The LaTeX programs set in Server settings (`xelatex`, `pdftocairo`) and the `render` tools are used as they are
  now, not as they were when the server started: changing a path no longer needs a restart (CODE-55).
- A document that is opened draws the containers that have text and no picture (CODE-51). Before, a picture was made
  only when its text changed, so a container whose picture was never made (the tool failed, the server stopped first)
  stayed without one for ever.
- `renderings` (wire) gives each definition an `outcome`: what the last try to draw it said, as in the event
  `render_result`, or `null`. A window that joins after a try failed now hears it and says "could not draw it"
  instead of "drawing…". `Context` has `render_outcomes`; `HostedDocument` has `render_unfinished` and
  `render_outcomes`.
- LaTeX formulas use fonts added in Server settings ▸ Fonts at once, not after a restart (CODE-50): the render desk
  is given the font service's current catalogue for every job. The page no longer says a restart is needed.
- Add fonts… no longer stays blocked after too many files were chosen (CODE-49): files waiting to be added are held per
  administrator, `DELETE /api/admin/fonts/files` lets go of those given up, the refusal says the limits and what to
  do, and `GET /api/admin/fonts` sends them as `limits` so the dialog says them before anything is sent.
  `FontUploads.put`, `files` and `drop` take the administrator.
- A fresh docx, xlsx or pptx download has the properties of the log (D466, IEW-02); a docx patch keeps the links of a
  paragraph whose words were edited (D468, IEW-01); an imported odp or pptx downloaded as a fresh file keeps its colours
  (D467, IEW-20).

### Changed
- Fonts whose collection may go to this server's people only (`redistributable: false`, "This server", D1041) are
  listed and served to a request with the access secret or an administrator's session; before, they were never handed
  out. On a server without an access secret that is everyone who reaches it. Their files and the listing are kept by
  the person's own browser only (`Cache-Control: private`). `font_router` takes `local`, `FontService.servable` and
  `listing` take `local`.
- `STATE_DIR/fonts` is read after the folders of `--fonts` too (it was read only without them): it is where Server
  settings ▸ Fonts adds collections. `FontService.from_folders` takes `shipped` and `added_root`, and the service
  knows each collection's origin (`Origin`: shipped, operator, added) and reads them again with `reload`.
- The server's state files (certificate, key, settings, the file store's list) and the fetched hyphenation patterns are
  written with `claudia_file_writer` (CODE-34, D701): ten attempts with waits up to a second on Windows instead of
  five, a temporary file name that two threads cannot share, and the pattern fetch is the one the fonts use.

### Added
- Deleting and hiding styles (E1.10, D226, D785), in every app's table: `style_deletion` (read: how many places have
  the style, what is based on it, `suggested`, the plain style of its kind for a dialog to preselect, and the styles
  that could take its place, each with whether assigning it changes a look and whether re-basing on it can hold the
  look), `delete_style` (`style`, `how` one of `assign` or `rebase`, `assign` when left out, `target` the style that
  takes its place; returns `{stand_in, revision}`) and `hide_style` (`style`, `hidden`). Deleting is one undo step,
  changes a look only when assigning, and is refused for a built-in or template style (hide it) and when somebody
  began to use the style meanwhile. They are write methods and not on the assistant's list.
- `styles` says `origin` (when it is not `document`) and `hidden` (when it is true) for a style.
- References (step H) in composes and creates (`claudia_server.structure_methods`): `reference_targets(query?)`
  (headings with their numbers, numbered items, named things), `insert_reference(paragraph, offset, target, show?)`,
  `set_field(paragraph, index, show)` and `fields` (what every reference reads as; a `fields` event brings changes).
  `blocks` sends a paragraph's `fields` and `shown`. Words a person writes (`replace_text`, `write_words`, the
  assistant's) make no reference: their U+FFFC are taken out.
- `write_words` in creates (step G): the words of an object as a person typed them; only what differs from the words it
  has changes, so the words that stay keep their writer (`set_text` gives all of them to whoever saved). The web app
  writes through it from its new paragraph editor.
- Tables of contents and agendas (step E, E9.31): `contents` (every table's entries) and `set_contents` in composes and
  creates (`claudia_server.structure_methods`); `insert_contents` and `remove_contents` in composes
  (`claudia_server.composes_contents`: a "Contents" paragraph in the reader's language and the table, as one step);
  `insert_agenda` in creates. `blocks` sends a table's `generated` and `entries`. `PROTOCOL_VERSION` stays: methods
  were added.
- Lists, numbered headings and numbering schemes in composes and creates, one module for both
  (`claudia_server.structure_methods`, step D, E9.22): `lists` (the lists, the schemes and every label),
  `make_list`, `indent_item`, `continue_list` and `list_start` on any paragraph id in reading order (in creates the
  objects whose words they are, so a list runs on across text boxes), `number_headings` (creates: Number All Slide
  Titles), `new_scheme`, `change_scheme`, `reset_scheme`, `remove_scheme`; `set_style_numbering` in all three apps.
  `blocks` sends the document's own schemes, each with its `levels`. `PROTOCOL_VERSION` stays: methods were added.
- `set_heading_level` (E9.22), in the three apps: make a paragraph style give its paragraphs a heading level (0 the title,
  1 to 9 a section, `"body"` none, null as its parent). `styles` says the level each style gives as `heading`.
  `PROTOCOL_VERSION` stays: a method was added.
- Server settings ▸ Fonts (E3.13 f, D1041): `/api/admin/fonts` (the catalogue as the page shows it: collections, the
  starter set as one card, families with what each stands in for, every font not used with a reason code),
  `/api/admin/fonts/files` (hold a file), `/check` (what each font would become; changes nothing) and
  `/collections` (add, `PATCH` to rename, `DELETE` to remove a collection added there). Administrators only.
  `AdminContext.fonts`, module `claudia_server.admin_fonts`, `ADMIN_FONTS_FORMAT` 1.
- `GET /api/fonts` also sends `generics`, the font of each CSS generic family and the fallback, from
  `claudia_fonts` (E3.13), so clients keep no table of their own; `FONTS_FORMAT` stays 1 (a field was added).
  `FontService.listing` takes them as `generics` (default `DEFAULT_GENERICS`).
- `add_image` and `describe_object` in composes (CODE-27): a picture comes into a text from disk, hanging from a
  character (`block`, `offset`), and any object of a text can be described or marked decorative, as in the other two
  apps. `PROTOCOL_VERSION` stays 1: methods were added.
- The AI in composes (E7.10, D680, D681): a document lens (`DocumentLens`), so a server with a language model answers
  `@ai` in a text with the model-driven loop as in computes and creates; the stand-in answers without one. For a
  person who chose *act* the assistant may also call `replace_words` and `add_paragraphs`; for *suggest*,
  `suggest_words`. A model is never offered `replace_text` or `suggest`, which take offsets. New methods for the text
  by what it says, open to everyone except `suggest_words` (the assistant's): `paragraphs(first?, count=20,
  containing?)`, `outline`, `replace_words(block, find, text, occurrence=1)`, `add_paragraphs(text, after?, style?)`
  and `suggest_words(block, find, reason, replacement?, occurrence=1)`. `Lens.orient` takes `asker` and `writes`.
  `PROTOCOL_VERSION` stays 1: methods were added.
- `name_thing` (D554), in the three apps: give a thing that has no name the one it gets when first pointed at (a
  heading of a text its own words, anything else "Paragraph 1", "Text box 3" ... in the asker's language); a named
  thing keeps its name and nothing is written. `blocks` in composes says a named paragraph's `name`.
- A new document's things are named in its `Setup` entry, in the maker's language: a presentation's first slide was the
  one thing without a name (UX-40).
- `rotate_object` turns an object about its centre in all three apps (rotation-ui): any whole number of degrees (-20 is
  340); in creates a turn that would push the outline off the slide also moves the object just far enough in, in the same
  step of the history, and one that cannot fit is refused; a chart (computes) does not turn; in composes the assistant may
  not (D63). `move_object` in composes takes `dx` and `dy`, how far the object floats from the character it hangs from; left
  out, it keeps the offset it has. `PROTOCOL_VERSION` stays 1: a method and optional parameters were added.
- `changes_since` (D553), in the three apps: `{regions, truncated}`, every place that changed after a step of the line
  (`replay.MAX_CHANGES` at most), for "show differences from now" in a replay.
- `propose_restore_step` (D553): suggest going back to the state after one step of the history, with the same
  agreement as `propose_restore`. A suggestion now carries `revision` (and `checkpoint: null`) in `restore_proposed`
  and in the welcome; a checkpoint's carries `revision: null`. Not for the assistant.
- `names` in computes returns each range's `id` (D552); `rename_thing` renames a sheet (E6.24) and refuses a name a
  range has, as a range refuses the name of a thing.
- Names of things (D550): `rename_thing` and `name_unnamed` in the three apps (the assistant may not in composes,
  D63); a new object, slide or diagram gets the first free "Text box 1", "Slide 2" ... in the maker's language; `slides`
  says each slide's `name`. `PROTOCOL_VERSION` stays 1: methods and a field were added.
- `peek_revision` (D551): the document after one step of its history, with the step and the regions it touched
  (`focus`), for replaying the history in the dock; `state: false` asks for the place only.
- `as_of` (D551): any of the reads a view makes (`slides`, `cells`, `blocks`, ... the list is `replay.VIEW_READS`),
  answered for an earlier revision, so the views draw the past from the requests they already make. It never writes;
  any other method is `forbidden`. States rebuilt for it are kept for a moment, so one step costs one rebuild.
- `thing_last_seen` (D551): `{present, revision}` for an object, slide, sheet or chart tab by id: whether it is there
  now and the last step after which it was, so that a tag in the chat to something deleted can take a replay there.
- The event `thing_renamed` `{id, name}` is documented (it was sent since D550): clients update the names tags show.
- The text app (composes) places rendered containers (D563): `add_rendering` (`block`, `offset`), `move_object`,
  `resize_object` and `remove_object` hang an object from a character of a paragraph, size it and take it away. The
  assistant is refused, as it is for the words. `add_rendering_methods` takes a `guard` that says who may change
  containers. No change to `PROTOCOL_VERSION`: the methods are new.
- computes: `pivots`, `define_pivot`, `update_pivot`, `delete_pivot`, `pivot_sql`, `pivot_to_sql` (E6.30, D620, D626)
  and a pushed `pivots` event: make, change, delete and read pivot tables, and turn one into the `SQL()` query it is.
  `define_pivot` may make the sheet it starts on (`new_sheet`) in the same step of the history.

### Fixed
- `add_object` in creates refuses `rendered` and `diagram` with a sentence that says where they come from; it failed
  inside the server (CODE-24).
- A docx imported and kept stays a patch of that file when paragraphs were added or removed (D456); before, the download
  was a new file without the file's tables and pictures, with a `not-patched` loss. It also says `removed-...` for what
  went with a removed paragraph.
- A web app built again while the server runs is no longer blocked: the Content-Security-Policy's hashes of the inline
  scripts follow the files in the web folder (`WebScriptHashes`, read again when a page's name, time or size changed).
  The desktop apps' shared server (D445) outlives its windows, and the start scripts build the web app at every start,
  so the second start showed an empty window (the new build's inline script was refused).

### Changed
- **Breaking** for the assistant in composes (D640): it acts or suggests as in the other apps. In *act* mode it may
  write through `replace_text` and `set_style` (`apps.MODEL_METHODS["composes"]`), and the scripted stand-in makes its
  replacements itself, from the end of each paragraph; in *suggest* mode it suggests, as before. composes' own guard
  (`_people_only`) is gone, and with it the `guard` hooks of `add_style_methods`, `add_name_methods`,
  `add_list_methods`, `add_object_methods`, `add_rendering_methods` and `SearchApp.before_replace`, which only
  composes used: the assistant's allow-list (SEC-10) is the one rule. Page setup stays people's in every app
  (`printing.people_only`, now with the message "people set a document up, not the assistant").
- The methods that change one object (`images`, `add_image`, `describe_object`, `move_object`, `resize_object`,
  `rotate_object`, `remove_object`) are registered once for the three apps by `object_methods.add_object_methods`
  (CODE-27); an app says only where an object is, with a `Placement` that `rendered.add_rendering_methods` takes too
  (in place of its `anchor` tuple). `wire.fresh_id`, `wire.done` and `wire.current_revision` replace the per-app
  copies. The wire names and parameters are unchanged (`tests/test_server_object_methods.py` holds them); the help
  texts of these methods now share their first sentences.

## [0.37.0] - 2026-11-16

### Added
- Wire methods `redaction_plan` and `redact` (D726, D727): owners redact anything they can read, editors their own
  changes and messages; an editor's plan that would blank somebody else's later step says `allowed: false` and names
  them in `others`, and `redact` refuses it. The person sees what a redaction does (the steps, the
  later steps blanked with them, the chat messages, the document as it will look) and confirms that plan by repeating
  its dependents. The `redacted` event carries `chat`. An owner redacts only chat messages she can read.
- `filestore.history_items(log)` and `chat_items(chat)`: the journal items that build a log and a chat again.

### Changed
- `SealedStore(path, writer, keys)`: the store keeps the document's keys to seal the file anew.
- Both stores implement `DocumentStore.rewrite` (D725, SEC-05): the sealed store seals the blocks anew and replaces
  the journal; the plain store writes its journal anew, all at once. A redacted import also loses its kept original.

## [0.36.0] - 2026-11-15

The uid of a document: found by its exact value, kept when a file is placed, never twice on a server (D533–D535).

### Added
- `POST /api/docs/lookup` `{uid}` answers `{app, id, modified}` of the document of any app with exactly that uid, or
  404; follows the list's rules (no answer with `--no-list`, the access secret when there is one) and is throttled per
  address (`Throttle`, `app.state.lookup_throttle`).
- The welcome carries `uid`; the upload answer of a Claudia file carries `same_document` (the name of the document here
  that is the same one, or `null`).
- `Hub.find`, `Hub.uid_of`, `Suite.find`, `SealedDocuments.find`, `SealedDocuments.uid_of`, `StoredInfo.uid`,
  `hub.DuplicateDocument` (what a store raises for a file whose uid it has), `hub.same_document_message`.

### Changed
- Placing a Claudia file refuses (409) one whose uid is on the server already, under any name and in any app, and says
  which document it is.
- `set_details` may be called by an editor as well as an owner (a viewer is refused with `forbidden`) (D530).
- Needs `claudia-container` 0.7.0: `SealedDocuments` makes documents by `name`.

### Removed
- The `title` of a Claudia file in the upload answer.

### Changed
- Every server has the starter set of open fonts (D500): the copy shipped with `claudia_fonts` is read first, the
  folders of `--fonts` (or `STATE_DIR/fonts`) after it, and win for the same family and style. A server started with
  no fonts (the desktop apps' local server) can print. The Docker image no longer fetches the set.

### Fixed
- On Windows the built web app's `_nuxt/` files were revalidated on every load instead of kept for good: Starlette
  hands the path over with backslashes there, and the rule looked for a slash.
- The hyphenation patterns fetched into the Docker image were readable by root only (`mkstemp` makes 0600 files), so
  the container, which runs as another user, stopped at start with "Permission denied"; fetched files are 0644 now.
  A start-up error from reading a file or folder is no longer worded as a problem with the redirect port.
- The patch of a kept odt gets the document's `info` and the times of its suggestions, as a new file does (D411, D454).

### Changed
- `export_office` of a document imported in that format and kept answers `losses` also when it patched the file: what
  the patch writer reported (`removed-...`, `stale-reference`) and the unwritten changes since the import
  (`not-written`, `layout`, `chart`, `planned-time`...) (D450, D452). The docx answer has a loss list now too, and
  opening a docx or pptx names what the model does not show of it (D451).

## [0.35.0] - 2026-11-15

Description and tags of a document (D530, D531).

### Added
- `GET /api/docs` and `GET /api/{app}/docs` list `description` and `tags` of every document (`StoredInfo.description`,
  `StoredInfo.tags`); they are read from the plain manifest, so they need no password. A store that has none lists them
  empty.
- The protocol method `set_details(password, description, tags)`: an owner replaces them, confirming with their own
  password (`unauthorized` if wrong, `forbidden` for anybody else, `command_error` with a sentence if they do not fit,
  `unavailable` on a store that cannot keep them); the people connected get `details_changed`. `DetailsDirectory`
  names the capability, `SealedDocuments.set_details` implements it.
- The upload answer has `description` and `tags`: the Dublin Core description and keywords of an Office or
  OpenDocument file (`formats.file_details`; a part that is large, not XML or has a DOCTYPE says nothing), or those of a
  Claudia file's manifest.
- `hello` with `create` and `upload` takes `description` and `tags` (checked before anything is made); the welcome's
  `imported` says `described`. `Hub.describe` and `SealedDocuments.describe` keep them for a document just made.

### Changed
- The entries of the document list have two more keys, `description` and `tags`.

## [0.34.0] - 2026-11-14

Search and replace in composes and creates (E9.28, E10.19).

### Added
- `search_find`, `search_preview` and `search_replace` in composes and in creates, with the same parameters and
  answers as in computes; each app words its own kinds (`text`, `heading`, `remark`, `object`, `description` in a
  text; `text`, `label`, `notes`, `description` in a presentation), scopes (a section or a selection; one slide) and
  places (`{block}`, `{object, source}`; `{slide, object, source}`, `{slide, source: "notes"}`). In composes the
  assistant may look but not replace.
- `leave` items may carry `said`, what the match said when the person saw it: a text typed into since is skipped
  with the reason `changed` instead of being replaced on stale numbers. Also in computes.
- `claudia_server.search_methods` (`SearchApp`): the three methods once for every app; `computes_search`,
  `composes_search` and `creates_search` are the apps' parts.

### Changed
- The deadline of a search is `claudia_server.search_methods.SEARCH_SECONDS` (it was in `computes_search`).

## [0.33.0] - 2026-11-14

### Added
- `change_password` (`old_password`, `new_password`): a person chooses a new password for the document, their own
  only, whatever their role (D448). `{changed: true}`; `unauthorized` for a wrong current password; `command_error`
  with a sentence for a weak new one. `PasswordDirectory`; `ScryptDirectory.change_password`,
  `SealedDocuments.change_password` (the container's `change_password`: the keys sealed again under the new one).

## [0.32.0] - 2026-11-14

The desktop apps on the one server (D444, D445).

### Added
- `/api/health` answers `apps` (the apps the server serves) to everyone, and `version` to a request from this
  computer to this computer's address (`127.0.0.1`, `localhost`, `[::1]`), so a desktop app that finds a running
  server can tell whether it is its own.

## [0.31.0] - 2026-11-14

Opening files from the computer (D438-D442).

### Added
- `POST /api/uploads` (body: the file; `X-Claudia-Name`: its name, percent-encoded) answers `{upload, name, format,
  app, size, hosted}` and `suggested_id`/`kind`, or for a Claudia file `id`, `title`, `exists`. `UploadDesk`,
  `formats.sniff`, `formats.import_state`.
- `hello` takes `upload` (with `create: true`) and `keep_original` (default true): the new document is the file's
  content as one `core.Import` entry, read in the worker pool, and the file is kept in it. The welcome then has
  `imported: {name, format, kept, losses}`.
- `POST /api/uploads/{token}/place`: a Claudia file goes into its app's folder as it is (`Hub.place`,
  `SealedDocuments.place`); 409 when that id is there, 422 on a server that keeps documents in memory.
- `export_office` in the imported format patches the edits into the kept file and says `patched: true`; when that
  cannot be done the new file's losses say `not-patched`. `Context.original`, `Hub.original`, `Hub.keep_original`,
  `keep_original`/`original` on `MemoryProvider` and `SealedDocuments`.

## [0.30.0] - 2026-11-14

One server for all three apps (D430-D437). The rest of this section is the work that was unreleased before it.

### Added
- `Suite` and `Module` (`claudia_server.suite`): one server hosts several apps, each with its own `Hub` and
  `UserDirectory`. `APP_MODELS` names the apps and their document models. `create_app` takes a `Suite` (a single
  `Hub` with its directory still works and is a suite of one).
- Addresses with the app (D431): `/api/<app>/docs/<id>/ws`, `/api/<app>/docs`, `/api/<app>/protocol`. `/api/docs`
  answers `apps` as well and lists the documents of every app; its `app` is `null` on a server with several.
- `/api/presence`: a socket that carries nothing and keeps a server in use while a page without a document is open.
- `--exit-when-idle SECONDS` and `IdleWatch`: the server stops by itself, gracefully, once nothing has used it for
  that long (D434). `main` runs uvicorn through `uvicorn.Server` so that it can be asked to stop.
- `--apps computes,composes,creates` (all by default). `--model` still starts a server of one app with its documents
  directly in `--dir` (D433); the two cannot be given together.
- `FolderLock`/`FolderLocked` (`claudia_server.folder_lock`): a server refuses to start on a document folder another
  process uses (D435).
- `Room`: the document cap shared by the hubs of one server (`Hub.share_room`, `Hub.count_known`).

### Changed
- **Breaking** (storage): with `--apps` (the default) each app keeps its documents in `DIR/<app>/` (D431). Nothing
  is migrated (D437).
- **Breaking**: `Gateway(suite, allowed, ...)` replaces `Gateway(hub, directory, allowed, ...)`; `admin_router` and
  `AiRuntime.apply` take the `Suite`; `AiRuntime(models=...)` replaces `AiRuntime(model=...)`. One language model
  serves every app that has a lens; the others keep their stand-in (D432).
- `max_documents` counts the documents of every app together (D432); the hubs of a suite share one worker pool.
- A sealed store lists and opens only its own app's files.
- The old address `/api/docs/<id>/ws` opens the first app that has the id, and makes a new document in the app
  `hello.app` names, else in the first app (D431).

Describing objects (BITV 1.1.1), in creates and computes (composes has no object methods yet).

### Added
- Creates methods `set_slide_notes(slide, notes, base?)` and `set_slide_time(slide, seconds, base?)` (D342, D343).
  `slides` answers each slide as `{id, objects, seconds, has_notes}` and `slide` adds `notes` and `seconds`. The AI
  may write notes (`set_slide_notes`) but not planned times.
- `describe_object(id, description, decorative?, base?)`: say what an object is to someone who cannot see it, or that it is
  only decoration (then no description). A picture needs one or the other. One history step, "Describe object" or "Mark
  as decorative".
- `add_image` takes `decorative` (optional). A decorative picture has an empty `alt`; any other still needs words, and a
  picture given both is refused.
- The objects of a slide or a sheet are listed with `description` and `decorative`.
- `number_formats` (computes): the workbook's named number formats, `{id, name, code, to_name}` each (D378). A style's
  data has `number_format` when it names one.

### Changed
- **Breaking** (network): search and replace in a workbook name every place as `at` = `{sheet, row, col}`: a match is
  `{at, kind, number, …}`, a left-out cell `{at, kind, why}`, a change `{at, kind, before, after}`, a skipped cell
  `{at, kind, reason, by}`; `leave` takes `{at, match}` (was `{sheet, row, col, match}`, now refused). The same shape
  will serve composes and creates (CODE-18). The methods moved to `claudia_server.computes_search`.
- The search runs on `claudia_search` (`regex`): one request searches for `SEARCH_SECONDS` (2 s) at most, inside a
  pattern too, and then answers `timed_out` with what it had found (SEC-18; before, the 2 s were checked only between
  cells, and one pattern on one cell could hold the server for minutes). `search_preview` answers `timed_out` as
  well; `search_replace` refuses (`command_error`) rather than replace part of what was asked (PERF-11).
- A pattern that "could backtrack without end" is no longer refused as an `error`: it runs until the deadline.
- `leave` holds at most 10000 items.

### Changed (UX-33)
- When `hello` creates a document, the server runs the app's `setup_commands` once, as one `core.Setup` entry by the
  maker: a new workbook has `Sheet1`, a new text or presentation the language of the `locale` the maker's client sent
  (or the default). None of it is an undo step. A client no longer adds the first sheet or sets the language itself.

### Fixed
- `GET /api/fonts/{sha256}` and `/api/fonts/{sha256}.woff2` no longer run on the event loop (PERF-09). Making a WOFF2
  file takes seconds (2.4 s for an ordinary 740 KB font), and every other request of every document waited for it the
  first time a page asked for a font.

## [0.29.0] - 2026-11-13

Rendered text containers on the wire (D390-D396).

### Added
- Methods `rendering_types` and `renderings` in every app; `add_rendering` and `set_rendering_source` in creates
  and computes (composes cannot place objects yet).
- The hub makes pictures in the background (`RENDER_DELAY`, `Hub(renderings=...)`, `HostedDocument.stop_rendering`)
  and sends the event `render_result` `{id, ok, diagnostics, message, unavailable}`.
- Settings `render.tools` and `render.plugins_dir`; the start-up lines say which container types are on offer and why
  one is not.
- `export_office` draws rendered pictures as PNG with `rsvg-convert` when it is installed, and returns losses for
  pptx too.
- The help library includes `claudia_render` (topic `render.configure-tools`, English and German).

## [0.28.0] - 2026-11-13

Help and function documentation in German (E13.8, D323).

### Added
- `set_locale(locale)`: the person chose another interface language in this window; what the server says to it from
  then on (errors, help, function descriptions) is in it. Any role may call it; answers `{locale}` as understood. The
  web app sends it when the language changes and after a reconnect. `Context.set_locale` is the callback behind it.
- Help topics can be translated: `<topic>.<language>.md` next to the English file, with the same `id`, its own
  `language` and a `source-hash` (the `fingerprint` of the English file it was made from). `HelpLibrary.get(id,
  language)` and `search(query, language=)` give the translation where there is one and English where not
  (`help_search` and `help_topic` use the connection's locale; `help_topic` says which `language` it answered in);
  `HelpLibrary.stale()` lists translations older than their source and `check()` refuses one without its source. A
  test fails on a stale translation. `Topic` gained `source_hash` and `fingerprint`.
- `functions` and `function_help` say the descriptions and the words of the worked examples in the connection's
  language (German first), the formulas, results and signatures unchanged.

## [0.27.0] - 2026-11-13

The server's own messages are said in the language of the connection (E5.7, D31, D322).

### Changed
- A `RequestError`'s message may be a `claudia_server.i18n.Message` (`msg("{what}: at most {limit} cells at a time",
  limit=500)`): it reads as its English text and `RequestError.to_dict(locale)` says it in the language of the
  connection it is sent to (the `locale` of `hello`, `Context.locale`). The server's own request errors, the refusals of
  `hello` and `HubError` are written that way, with German as the first catalog
  (`claudia_server/locale/<language>/LC_MESSAGES/claudia.mo`, built from `po/<language>.po`). What the document packages
  raise (`str(exc)`) and the assistant's own chat texts stay English until they carry templates too (E5.17). The wire
  protocol is unchanged: `message` is still one string, and a client that sends no `locale` gets English.

### Security
- Every HTTP answer carries a `Content-Security-Policy` (scripts from this server and the start page's inline scripts
  by hash, connections to this server and its WebSocket, `object-src 'none'`, `base-uri 'none'`, framing only by the
  server itself or a page on this computer for the desktop shells, D251), `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer` and a `Permissions-Policy` (`claudia_server.security_headers`, SEC-13).

### Fixed
- `chat` without `ai_mode` gets *act* (`ai_mode.UNSAID_MODE`), as the method's own description and E7.7 say; it had got
  *suggest*, so with no client sending a mode yet the AI in computes changed nothing and pointed at a switch that no
  client had (QA 2026-11-12, UX-20). A client still starts with *suggest* (`DEFAULT_MODE`, D262) once it has the switch.

### Added
- Random numbers, alternatives and following a computation in the computes app (E6.21–E6.23): `random_state`,
  `resample` (F9, steps 1–1000), `set_random_seed`, `outcome_table` (`sheet, row, col, combine`: all or paired
  combinations) and `trace` (`sheet, row, col, reach, window`: the lit cells of a window). `cells` carries `alts`
  (the alternatives of an input) and `out` (the median and spread of an outcome). `export_office` answers `losses`
  for xlsx too. The protocol version stays 2: only methods and fields were added.
- `random_preview` (`distribution, params, low, high, draws`): what the Random generator dialog shows — the formula to
  type, the text an Excel file would hold, and up to 1000 draws of the distribution itself (E6.22).
- Lists in the text app (E9.21, `claudia_server.composes_lists`): `make_list(blocks, scheme)` (bullets, numbers or, with
  a null scheme, none; asking for what the paragraphs are takes them out, the other kind of a whole list changes its
  scheme, anything else starts a new list), `indent_item(blocks, by)` (answers how many items moved), `continue_list(block)`
  and `list_start(list, start)`; each is one history step and the assistant has no access (D63). `blocks` also
  answers `lists` and `schemes`, and gives every list item an `item` and a derived `label` (`{marker, path}`). The
  events `item`, `labels` and `lists` follow the document.
- Search and replace in workbooks (E6.20, D284-D286): `search_find`, `search_preview` and `search_replace` look in text,
  formulas and values on every sheet, one sheet or a selection; show what a replacement would change; and replace in
  one history step, skipping and naming the cells somebody else holds. A mistake in a person's pattern, or a pattern
  that could run without end, is answered as `error: {message, field, position}`, not as a failed request. A search
  stops after two seconds (`computes.SEARCH_SECONDS`; the answer says `timed_out`) and a replacement may change
  10000 cells. The AI user may call `search_replace` (`apps.MODEL_METHODS`). New methods of an app do not change
  `PROTOCOL_VERSION`.
- One style API for all three apps (`claudia_server.style_targets`, the styling-suite plan step 1.5):
  `style_model` (facets, kinds, slots with the kinds each takes, and the target keys this app accepts),
  `apply_style(targets, style, slot?)`, `deviate(parent, targets, slot?, set|text)` and `style_uses`. A target is
  `{"object": id}` in every app, `{"block": id}` in composes (and `{"sheet": id, "range": [...]}` in computes);
  without a `slot`, a style fills every slot it fits (D309, D311, D316) and a deviation every slot that held the
  parent. `add_style_methods` takes the app's `targets`; a later kind of thing is a row of the slot table and an
  adapter (D315). The narrower methods stay until every client uses these.
- computes: cells are a style target, `{"sheet": id, "range": [r0, c0, r1, c1]}` (D307, D311); a whole column,
  row or sheet goes into the layer of its shape. `cell_styles(sheet, row0, row1, col0, col1)` returns the style
  ranges of a window, cut to it, for a client to paint; `cell_style_at(sheet, row, col)` says where a cell's look
  comes from, slot by slot.
- computes: styling cells lets the last action win (D317); `clear_cell_style(sheet, range, slot?)` takes the
  cells' own style away so that the row's, column's or sheet's style shows through.
- `export_office` also writes `"odt"` for the text app (D401), and its answer then has `losses`: what the file could
  not hold, as a list of `{kind, detail, count}` codes (nothing yet puts them into words; the screen is designed
  first). A format that cannot say has no `losses` in the answer. The error for an unknown format names both.
- `export_office` of the presentation app also writes `"odp"` (D412), with `losses`, and the file says in its metadata
  when the deck was made and last changed and by whom, read from the log (D411).
- `export_office` of the spreadsheet app also writes `"ods"` (D413), with `losses` and the metadata from the log (D411).
- The text app's `export_office` takes `tracked_changes` (default `false`, a clean copy, D212): the open suggestions
  that propose a replacement are written as tracked changes, dated with when they were proposed and signed by their
  author (docx and odt); an odt's metadata is filled from the log (D411).
- computes: `names`, `define_name`, `rename_name`, `remove_name`, `sql_preview`, `define_sql` (D600–D609), and a pushed
  `names` event; `diagrams`/`define_diagram` accept a chart that reads a named `source`. They are not yet in the AI's allow-list.

### Changed
- `set_paragraph_style` is one of the shared style methods (`add_style_methods`), so computes and composes have it
  as creates did: the objects of a sheet or a text can have their words restyled too.
- A new text box's own style is `plain-box`, the box slot (D310); its words stay `body-text`.
- `set_object_style` and `set_paragraph_style` refuse, as `command_error`, a style that does not fit the slot
  (D316): a paragraph style on a shape's outline, an outline style on its words.
- A new shape's words start under `shape-label`, not under the shape's own style: a shape's outline and its words
  are two styles of two kinds (D310). A text box's words stay under `body-text`.
- `deviate_style` and `deviate_object_style` make a style of the parent's kind (D305), and refuse, as
  `command_error`, a property the kind cannot hold (changing the font of an outline, say).
- `styles` answers each style's `kind` (D305).
- The built web app is served with `Cache-Control` (D248): pages and every file not named by its content are
  revalidated on each load (`no-cache`, a cheap `304` when nothing changed), the content-hashed files under `_nuxt/`
  are kept for good (`public, max-age=31536000, immutable`). Before, a client that kept its cache between runs (the
  WebKit view of the Linux client) could show the previous web app for a long time after the server was updated.

## [0.26.0] - 2026-11-13

Printing slides (D917).

### Added
- creates: `print_setup` and `set_print_setup(setup)` (a viewer cannot change it), and `language` and
  `set_language`, as composes has them.
- `claudia_server.printing`: what the apps that print share — `add_language_methods(table)` and `people_only(ctx)`.
  composes' `language` and `set_language` are made by it now; their answers are unchanged.

## [0.25.0] - 2026-11-12

Hyphenation and SVG in the client's pages (D912–D915): the server hands out the patterns.

### Added
- `GET /api/hyphenation` and `GET /api/hyphenation/{sha256}` (`claudia_server.hyphenation`, D913): the languages the
  server can hyphenate (BCP 47 tag, other tags they stand for, name, licence, the hash and size of the pattern file
  and of the exceptions), and the files themselves under their hash, cached for good.
- `--hyphenation DIR` (default `STATE_DIR/hyphenation`) and `create_app(hyphenation=...)`; the start-up banner names
  the languages, or says that pages are not hyphenated.
- `python -m claudia_server.hyphenation fetch DIR`: the TeX hyphenation patterns of hyph-utf8 for German (1996
  spelling) and British and American English, pinned at one commit with every file's SHA-256
  (`hyphenation.lock.json`).
- composes: `language` and `set_language` (D915), the language of a text.

## [0.24.0] - 2026-11-12

Print preview and PDF in the client (D901–D907): the server hands out what the client lays out with.

### Added
- `GET /api/fonts`, `GET /api/fonts/{sha256}` and `GET /api/fonts/{sha256}.woff2` (`claudia_server.fonts`, D905): the
  font catalogue as data (family, style, weight, slant, variation axes, outline kind, hash, licence, substitutions)
  and the font files themselves under their hash, cached for good; only fonts whose collection may be redistributed.
- `--fonts DIR` (repeatable; default `STATE_DIR/fonts`) and `create_app(fonts=...)`: where those fonts come from.
- composes: `page` and `set_page` (D904), the page a text is printed on; `objects`, `images` and `shapes` (D907),
  the floating objects of a text and what they are drawn with, for the print preview.

### Security
- The Content-Security-Policy allows `'wasm-unsafe-eval'` (WebAssembly compiled from bytes the page fetched from this
  server: HarfBuzz, D903; no JavaScript `eval`) and `frame-src 'self' blob:` (the PDF a page made, handed to the
  browser's print dialog, D906).

## [0.23.0] - 2026-11-11

The AI looks, acts, checks and corrects (E7.5), and a request that names no mode is a *suggest* request (D262).

### Added
- The model's loop (`ModelEngine`): a question takes rounds on the shared runner. The model asks to look at the document
  or change it; the server makes the requests as the asker's AI under the question's account and sends back what came of
  them: what it saw, and after a change the effect report (every cell that changed, recalculated dependents included,
  and which of them show an error); the model carries on until it answers without requests. `Budget` (rounds, requests,
  characters shown) ends a model that never answers, and the asker is told what was done before it stopped.
- The lens, an app's side of the loop (`lens.Lens`, `lens.fence`, `lens.cut`): the orientation the model starts with, the
  read requests written for a model (`B2: 24 (=B1*2)`, errors marked) and the effect report. `WorkbookLens` is the one
  for computes. Everything that comes out of a document is handed to the model fenced as data.
- `Task.call`: an engine can make requests as the AI under the question's account while it plans.

### Changed
- **Breaking:** a `chat` that sends no `ai_mode` is a *suggest* request (0.22.0 treated it as *act*): `ai_mode.LEGACY_MODE`
  is gone, `DEFAULT_MODE` is what it means. A client that wants the AI to change the document must say `"act"`.
- **Breaking:** `ModelEngine(runner, tools, lens, ...)` takes a lens, not a function describing the workbook;
  `steps_of` is gone (the model's answers are no longer turned into steps once, the loop makes the requests itself);
  `tools_of(..., kind=)` and `model_assistant_for(..., budget=)` are new. `model_assistant_for` knows the apps that
  have a lens (computes); for composes it returns `None`, so `--ai` on a composes server now says so at start-up
  instead of starting an AI that failed on its first question.

## [0.22.0] - 2026-11-11

The AI works under the account of the person who asked, in the mode she chose (D261, D262; E7.4, E7.7).

### Added
- `chat` takes an optional `ai_mode` (`"act"` or `"suggest"`): how the sender wants the AI to treat this request. It is
  not stored; a client that sends none gets `"act"` (it is an older one and could not choose). Anything else is a
  `bad_request` and nothing is posted. The mode a client starts with is *suggest* (`ai_mode.DEFAULT_MODE`).
- `Account.acting_for(asker_role, writes)`: the account the AI answers one question under: the weaker of its role and
  the asker's, with the allow-list narrowed to `writes`. `Assistant.account_for(asker, mode)` builds it per question;
  `Assistant(suggest_methods=...)` is what it may write for *suggest*; `apps.SUGGEST_METHODS` lists that per app (only
  composes' `suggest` today, since computes and creates cannot propose before E7.8).
- `Task.mode` and `Task.writes`: what an engine is told about the question. `ModelEngine` offers the model only the
  tools in `writes`, and leaves the example request out of the prompt when there is none.
- `HostedDocument.role_of`, `note_ai_mode`, `ai_mode_of`.

### Changed
- In *suggest* mode in computes the AI writes nothing and says so (a chosen mode, not an error). Clients that do not send
  `ai_mode` are unaffected.

## [0.21.0] - 2026-11-10

Word, Excel and PowerPoint export, one method per app (D212).

### Added
- `export_office(format)` in composes (`"docx"`), computes (`"xlsx"`) and creates (`"pptx"`): the document as it
  stands now — no history, no chat, no open suggestions — as `{format, content_type, data}`, `data` base64. Any
  other format is `bad_request`.
- `office_export.office_export(fmt, data)`: the one place that wraps those bytes for the wire.

### Changed
- `claudia-server` now depends on `claudia-composes-io`, `claudia-computes-io` and `claudia-creates-io`.

## [0.20.0] - 2026-11-09

What the style menus in all three apps needed from the protocol (D203).

### Added
- `deviate_object_style`: "change this shape only". Makes a new style from the one an object has, differing in the
  CSS given, and points the objects at it in one step — with a provisional name, marked `to_name` until somebody
  names it (D75). The mirror of composes' `deviate_style`, which names paragraphs; this one names objects, and all
  three apps have it.
- `palette` now also answers `builtin`: the palette a document starts with, so a client can offer "the colours it
  started with" without keeping a copy of the nine roles that could drift from the server's.

## [0.19.0] - 2026-11-09

Fixes `help_search` leaking one app's topics into another's (UX-13): a topic meant for `claudia_computes` was
showing up in `claudia_composes`' Help tab and the reverse, because nothing read the `apps` front matter the topic
files already carried.

### Changed
- **`HelpLibrary.search(query, *, app=None)`**: new optional keyword. When given, keeps only topics that name `app`
  in their own `apps` front matter, or that name no app at all (shared topics still show everywhere). `query=""`
  with an `app` given now means "every topic for this app", not "every topic".
- **`core_methods.help_search`** now passes the asking document's own app (`ctx.document.model.app`) to `search`,
  so each app only ever sees its own topics plus any shared ones. `help_topic` is unchanged: an id already names
  one exact topic, the same way a direct link would from anywhere.

claudia-composes gained its own first two help topics (`composes.editing-a-style`, `composes.asking-ai-to-review`),
so its Help tab is no longer empty now that it is correctly scoped.

## [0.18.0] - 2026-11-08

A first, cross-app help system (E13): searchable help topics and, for `claudia_computes`, a searchable catalog of
every cell function, both read-only and open to every role including the `ai` user.

### Added
- **`help.py`**: `Topic` — a help topic's id, title, apps, language, tags, `explains` and body. `parse_topic(text,
  source=...)` reads the Markdown-with-frontmatter shape already drafted for `claudia_typeset` (D99/E13.1), raising
  `HelpContentError` with the source for anything malformed. `HelpLibrary` holds topics loaded from a folder
  (`load_folder`) or added directly (`add`), and answers `get(id)` and `search(query)`. `default_library()` is the
  lazy, server-wide library, loaded once from every installed package's own `help/` folder (`claudia_typeset`,
  `claudia_computes`, `claudia_composes`, `claudia_creates` — a package with no such folder, or that isn't
  installed, is skipped).
- **`core_methods.help_search`** (read, `query:str=""`): topic summaries (id/title/apps/tags) whose title, tags or
  `explains` mention `query`, or every topic if `query` is blank. Inherited by `composes_methods`, `computes_methods`
  and `creates_methods`, so any app gets it for free the moment it has a `help/` folder of its own.
- **`core_methods.help_topic`** (read, `id:str`): one topic in full. `command_error` if `id` is unknown.
- **`computes_methods.functions`** (read, `query:str=""`): the function catalog (library and core forms together,
  via `claudia_computes.search_functions`), as name/signature/tooltip/source summaries.
- **`computes_methods.function_help`** (read, `name:str`): one function's signature, tooltip and full help text, by
  name, case-insensitively. `command_error` if `name` is unknown.

claudia-computes (unversioned) gained the generating side of the function catalog: `FunctionHelp`, `function_catalog
()`, `search_functions(query)` and `get_function(name)`, unifying the library functions' existing `Bound.get_tooltip`
/`get_help` with the core forms' own docstrings — no new content was written for this; both halves already carried
everything needed.


Colour roles over the protocol, and the style methods shared by every app (D200–D203).

### Added
- `claudia_server.styles.add_style_methods(table, guard=None)`: registers `styles`, `palette`, `set_role`,
  `replace_palette`, `set_object_style`, `change_style`, `rename_style` and `check_css` into an app's table. All
  three apps call it, so a presentation and a workbook can now change their styles and not only read them.
- `palette` returns `{roles, readings}`: a role is `{id, name, purpose, colour}`, a reading is
  `{foreground, background, ratio, floor, ok, words}`. A reading carries **no verdict text** — each client says
  what a failure means in its own words, and never shows the ratio to a reader.
- `set_role` gives one role another colour; everything in the document that meant that role follows. Nothing is
  refused for contrast: `palette` reports what a colour costs, it does not prevent it.
- `replace_palette` puts a whole palette in place of the one the document has, which is what "replace palette" and,
  later, a template will use. Refused while a style names a role the new palette has not.
- `set_object_style` puts an object under another style of its own (`fill`, `stroke`, `stroke-width`), beside the
  `set_paragraph_style` that already pointed its words elsewhere.

### Changed
- **Breaking:** every style in `styles` (and in composes' `blocks`) now carries a third form of its CSS,
  `resolved`, with the palette's roles replaced by literal colours. **A client must draw from `resolved`**;
  `computed` still names the roles, which is what a style menu shows. The role grammar deliberately stays on the
  server, so what reaches a browser is always a literal colour.
- `composes_methods` keeps only `set_style` and `deviate_style` of its style methods — the two that name
  paragraphs. The rest are the shared ones, and composes passes `_people_only` as their guard, so in a text the
  assistant still suggests and does not write (D63, SEC-10).

## [0.17.0] - 2026-11-07

The grid, and snapping to it (E10.15), on top of `claudia_creates`'s new `SetSnap` command.

### Added
- **`creates.set_snap`**: a write method taking an object's id and a `snap` boolean. Holds the object to the grid
  or releases it; the grid itself is a view-only helper and has no method of its own here. `creates.slide`'s
  objects each carry the new `snap` field.

## [0.16.0] - 2026-11-07

Who may configure the server, as a question separate from any document's own users (D20/D35): server-side identity,
sessions and a REST API for the settings pages. The pages themselves (Nuxt) are a later patch; this one is the
backend they will call.

### Added
- **`admin.py`**: `AdminAccount`, `AdminDirectory` — a server's administrators, scrypt-hashed the same way a
  document's own users are (`auth.ScryptDirectory`), but kept once for the server, never inside a document.
  `needs_administrator(exposed, admin_count)` is the "exposure gate": a server that only answers to this computer
  never needs one; the moment it is told to listen beyond that, it needs exactly one before its settings do
  anything but offer to make one, and never asks again once it has one.
- **`admin_sessions.py`**: `AdminSession`, `AdminSessions` — short-lived bearer tokens for signed-in administrators,
  in memory only (a restart signs everyone out, same as it drops every open document connection).
- **`admin_api.py`**: `AdminContext`, `AiRuntime`, `admin_router` — the `/api/admin/*` routes: `status`, `setup`,
  `login`, `logout`, `me`, `admins` (list/add/remove/change password) and `settings` (`max-documents`,
  `access-secret` with reveal and rotate, `ai`, `typeset`). Mounted by `create_app`'s new `admin` parameter
  (`None` by default: every existing caller is unaffected). Changing the AI model restarts just the model, in
  process (`AiRuntime.apply`); a changed `max_documents` or access secret takes effect on the next request.
- **`server_settings.py`**: `ServerSettings`, `AiSettings`, `TypesetSettings`, `Changed` and
  `load_settings`/`save_settings`/`load_admins`/`save_admins` — what an administrator has configured, who last
  changed each part of it, and how it is written under `<state dir>/admin/` (next to the TLS certificate).
- `Gateway.set_secret`: changes the access secret while the server runs.
- `create_app`'s new keyword-only `admin: AdminContext | None = None` parameter.
- `python3 -m claudia_server`: `--max-documents` now defaults to whatever was last saved through the settings
  pages (or the built-in default if nothing was ever saved) rather than always to a fixed number; given on the
  command line, it pins the cap for that run only and leaves what is saved untouched. `--access-secret-file` and
  `CLAUDIA_ACCESS_SECRET` follow the same operator-override rule against a secret saved through the settings
  pages. `--ai`/`--ai-device` likewise override an AI model saved through the settings pages; without `--ai`, a
  saved model is loaded instead of (and survives a restart unlike) the stand-in. The start-up banner reports the
  server's administrators, or that it needs one.

### Changed
- `claudia-typeset` is now a dependency (`resolve_program`/`EngineUnavailable`, for the typeset settings' "is this
  program where I said it is" check — no typesetting itself is wired into the server by this release).

## [0.15.0] - 2026-11-07

The groundwork for E5.7 (D31/D148): no interface string has moved into a catalog yet, by design — the plumbing is
proven first, with an (almost) empty catalog, so moving real strings later is mechanical.

### Added
- `hello`'s optional `"locale"` parameter and the matching field on `welcome` and on every live connection
  (`Connection.locale`, normalized by `protocol.normalize_locale`, never trusted raw). Nothing reads it yet — no
  interface string has moved into `_()`/`t()` — but every app gets it for free through the shared handshake.
  `Connection.__init__` and `HostedDocument.connect` take an additional optional `locale` parameter (additive,
  default `DEFAULT_LOCALE`: no behaviour change for a caller that does not pass one).
- `PROTOCOL_VERSION` bumped to **2** for the new field; documented in `docs/server.md`.
- `RequestError.detail` (optional): the finer-grained `claudia_core` error `code` (D148's kernel-side addition)
  behind a wire-level `code` (`"locked"`, `"stale"`, `"conflict"`...), included in `to_dict()`/the wire response
  only when given. `message` stays the English sentence for anyone not yet rendering from `code`/`detail`.
  `MethodTable.dispatch` passes it for `StaleEdit`, `RegionHeld`/`UndoRefused`, `UndoConflict` and any other
  `KernelError`.

## [0.14.0] - 2026-11-07

Importing a picture from disk and putting it on a slide (E10.8), built on `claudia_core`'s new image decoding and
`claudia_creates`'s new image object. Clipboard and drag-and-drop import are deliberately not built yet.

### Added
- **`creates.add_image`**: a write method taking a slide id, a frame (`x y w h`), the file's bytes as base64
  (`data`), a required short `alt` description, the file name the client has (`source_name`), and its full path if
  the client could supply one (`source_path`, nullable — a plain web browser cannot, for its own security). Decodes
  the bytes with `claudia_core.decode_image`, shares the asset across objects that import the same picture exactly
  (byte-for-byte), and adds the image object in the same step of the history. An image keeps its own proportions,
  like a circle.
- **`creates.images`**: the decoded image assets this document has taken in, each as `{id, format, width, height,
  animated, data, first_frame}`.
- **The `"image"` parameter kind** (`images.py`, new module): base64 text decoded to raw bytes, capped at
  `claudia_core.MAX_IMAGE_BYTES`. App-agnostic on purpose — composes and computes register the same kind on their
  own extended table (`table.kind("image")(image_bytes)`), rather than each app writing its own base64/size check.
- **Per-connection event masking**: `hub.py`'s `HostedDocument._on_event` now calls an event's own
  `to_data_for(viewer)` when it has one, instead of the one shared `to_data()` every event used before. This is how
  `creates.slide`/the `objects` event hide an imported image's `source_path` from everyone but the person who
  imported it (the path is unmasked in `imported_by`/`source`/`source_name`, matching the decision that an import
  is attributed, only its local disk path is private). The hook is app-agnostic — `hub.py` imports nothing from
  `claudia_creates` — so any future app's event can opt in the same way.
- `creates.add_object` now refuses `kind="image"` with a pointer to `add_image`, instead of failing deeper inside
  the kernel model with a less specific error.
- `creates.slide`'s object shape documents the new `image`/`imported` fields and the `source_path` masking rule.

### Notes for implementers
- Redaction (`AddObject.redacted()`) does not yet touch an image's `alt`/`source_name`/`source_path`; see
  `claudia_creates`'s 0.2.0 changelog entry. Carried over here unchanged — not addressed by this release.
- A plain web browser's file input/drag-and-drop APIs cannot supply a full filesystem path (only the file's name),
  so a web client should send `source_path: null`. A desktop client that reads the real path can send it, and it
  will be masked correctly for every other viewer.

## [0.13.0] - 2026-11-06

Go back to a checkpoint, with everybody's consent (E3.7), and a read-only preview of any line before anybody is
asked (E3.8). Restoring or switching the line is no longer a bare request: an owner or editor suggests it, and it
happens once everybody connected now as an owner or editor has agreed — unless the one suggesting it is the only
one, in which case it happens at once, same as it always has.

### Added
- `peek_line(line:str)`: a read-only look at any line (active or hidden), without switching to it. On `core_methods`,
  so every app gets it the way it already gets `lines`, `log` and `chat`.
- `restore_policy` / `set_restore_policy(policy:str)`: an owner's choice of `consensus` (silence at the deadline is
  a decline) or `veto` (silence is agreement), for the whole document. Session state, not stored in the document.
- `propose_restore(checkpoint:int)` and `propose_switch(line:str)`: suggest it (E3.7). `command_error` for an
  unknown checkpoint or line, or if a suggestion is already open — at most one at a time.
- `answer_restore(agree:bool)`: agree or decline the open suggestion; resolves it the moment everybody has agreed,
  or the moment anybody declines. `withdraw_restore()`: take it back (the proposer, or an owner).
- `discard_side_history()`: owners only, the wire method `Document.discard_side_history` was missing — forgets
  every hidden line for good. `command_error` while a suggestion is open.
- Events `restore_proposed` (opened, or its answers changed) and `restore_resolved` (`{outcome: agreed|declined|
  withdrawn}`); `agreed` is followed by the usual `branch` and `rebuilt`. A client's welcome now also carries
  `lines`, the open `proposal` if any, and a one-time `returned` notice for whoever was away when one resolved.
- `HostedDocument.editors()`: who is connected now and may write (owners and editors, not viewers or the
  assistant) — who must be asked before a restore or a switch happens.
- `RestoreCoordinator`, `Proposal`, `Resolution`, `RestoreError` (`restore.py`): the consent itself, kept apart
  from the kernel and from the wire protocol on purpose — session state, not a document's stored state.
- The assistant may never propose, answer or withdraw (`forbidden`, SEC-10): going back is a decision of people.

## [0.12.0] - 2026-11-06

Row heights and column widths (E6.13/E6.16, D135): sheet layout, not a cell style.

### Added
- `sizes(sheet)`: the rows and columns of a sheet that were given a size away from the default.
- `resize_lines(sheet, axis, sizes, base:revision?)`, write: sets or clears (`size: null`) the size of up to
  `MAX_RESIZED_LINES` (1,000) rows or columns in one call, each checked against the allowed range. On the AI's
  method allow-list alongside `set_cells`/`add_sheet`/`structure`.

## [0.11.0] - 2026-11-06

Leaving a document, handing over its ownership, deleting it, and exporting its content (E2.3, E2.9; "Manage" in
every app's File menu).

### Added
- `roster`, `leave`, `propose_owner`, `accept_owner`, `delete_document`, `export_content`: the new wire methods
  behind the File ▸ Manage submenu (assign new owner, leave, export, delete). Handing over ownership is a
  propose/accept pair, because a role lives inside its own password-sealed slot (D102): the current owner proposes
  with their own password, and the new owner (who must already be an editor) accepts with theirs, each confirming
  their own identity. `export_content` returns the document's current content as Claudia's own JSON format only
  — not Word, Excel or PowerPoint, and not yet the history or the chat (both stay open, E2.9).
- `RosterDirectory`, `LeavableDirectory`, `TransferableDirectory`, `DeletableDirectory` (`claudia_server.auth`):
  optional directory capabilities for the above, checked with `isinstance` and implemented by `SealedDocuments`
  only — like `RecoverableDirectory`, a server using the lightweight in-memory or file-backed directory does not
  offer them yet, and says so (`unavailable`) rather than failing oddly.
- `SealedDocuments.list_people`, `.leave`, `.propose_owner_transfer`, `.accept_owner_transfer`, `.delete_document`.
- Three new `ephemeral` event kinds: `person_left`, `owner_changed`, `document_deleted` — so everybody still
  connected finds out without having to poll.

## [0.10.0] - 2026-11-06

The worker pool D37 specified and left unbuilt: `Connection.handle` runs synchronously on the event loop, so slow
work in one request used to stall every document the server holds (QA review 2026-11-06, PERF-02; D134).

### Added
- **`WorkerPool`** (`workers.py`): runs a function in a separate OS process and awaits its result —
  `await pool.submit(fn, *args, **kwargs)`. Generic on purpose: knows nothing about cells, formulas or typesetting.
  `fn` and its arguments must be importable at module level and picklable. A worker process dying outright (killed, a
  segfault in a C extension) breaks only the task that caused it: the pool replaces itself transparently on the next
  `submit`, so neither the server nor another document's pending work is affected. `pool.stop()` lets the worker
  processes go; safe before anything was submitted and safe to call more than once. `DEFAULT_WORKERS` (4).
- **`Hub.workers`**: one `WorkerPool` per `Hub` (one process per `--model`, D134 — not a pool shared across process
  boundaries), sized by the new `Hub(..., max_workers=...)` constructor argument. `Hub.stop()` now also calls
  `workers.stop()`.

## [0.9.0] - 2026-11-06

Security release: the second QA review's first recommendation (SEC-10).

### Added
- **The AI's allow-list is enforced at dispatch, not only in the model's output parser (SEC-10, E7.6, E9.9).**
  `Account.allowed_methods` (set by `Account.assistant(allowed_methods=...)`): the write methods this account may
  call, checked by `MethodTable.dispatch` before the method runs — the one place every path goes through
  (`Assistant._call`, the wire, and any future remote AI connection). `Assistant(allowed_methods=...)` passes it on
  when the account is made; `apps.stand_in_assistant_for` and `apps.model_assistant_for` both set it from
  `apps.MODEL_METHODS` of the document's app, so the scripted stand-in is held to the same guarantee as a real
  model, not only the engine `claudia_ai.Agent._take_calls` happens to filter for. `apps.MODEL_METHODS` gained a
  `"composes"` entry: `("suggest",)`, so a composes assistant is refused by name, not only by an empty allowed set.
- `protocol._apply` refuses `account.system` unconditionally: the assistant cannot use the generic `apply` as a
  tunnel around an app's own wrapper checks (`composes._people_only` and the like), whatever its allow-list says.

### Changed
- `Account.__init__` and `Account.assistant()` take an additional optional `allowed_methods` parameter (additive,
  default `None`: no behaviour change for an account nobody restricts). `Assistant.__init__` takes an additional
  optional `allowed_methods` parameter (additive, default `()`: an assistant made without passing it writes
  nothing, which is the safe default rather than a convenience).

## [0.8.0] - 2026-11-03

Sealed documents are packed into blocks with a snapshot, and the recovery key is shown (E2.1, E2.5, E2.2).

### Added
- **Packing.** `SealedDocuments` folds the journal of a document into the blocks of its file and leaves a snapshot when
  the document is let go, when one is opened with unpacked work left over from a crash, and every `pack_every` (500)
  changes while it is open. Opening uses the snapshot and replays only what follows it. A failed packing is logged and
  loses nothing: the journal still has it. A removed, changed or reordered block is refused when the document is
  opened.
- **Recovery key.** The wire method `new_recovery_key` (owners only; `{recovery_key}` as 13 groups of 4 letters and
  digits, shown once, never stored by the server, a key made before stops working). `hello` accepts `recovery_key`
  together with `user` and a *new* `password`: if the key is the document's, the person gets that password, keeps their
  role (somebody new becomes an owner) and is in. A wrong key, a missing document and a server without recovery keys
  look alike. `auth.RecoverableDirectory`; `SealedDocuments.new_recovery_key` and `.recover`.
- `hello` answers `created` (true if this very `hello` made the document), so that a client can show the recovery key
  at once.
- Error code `sealed` (close code 4423): the document is stored but nobody who holds all its keys has opened it since
  the server started. A viewer is told to try again later; before, this was `bad_request`. `DocumentSealed`.
- `Hub.housekeeping()`: idle documents are let go in a thread, under the lock that opening takes, so packing neither
  stops the server nor races with opening the same document again. `Hub.stop()` lets go of every open document, so a
  server that is shut down gracefully leaves packed files.

### Changed
- **Breaking:** a viewer who reaches a sealed document gets the error code `sealed` and close code 4423 instead of
  `bad_request` and 4400.
- Opening a document from a snapshot does not restore undo steps made before the snapshot (they start again).

### Fixed
- Two people logging in at the same moment could hang the server for ever (see claudia-container 0.3.0).

## [0.7.0] - 2026-11-03

### Added
- Styles in texts (E9.7, E1.10): `composes_methods` offers `styles`, `change_style`, `deviate_style`, `rename_style` and
  `check_css`. A style is CSS (the allow-list of `claudia-core`, `CSS_VERSION` 1). `change_style` changes a style for
  every paragraph that has it, by properties (`set`, `unset`) or by the complete CSS `text`; `deviate_style` makes a new
  style from a parent for given paragraphs in one history step, with a provisional name (`Heading 1 (changed)`) and
  `to_name` set until `rename_style` names it; `check_css` reads CSS text and reports every problem with its line,
  without changing anything.
- The `styles` event (the whole style book, with each style's `computed` CSS) comes just before the command event of a
  change of a style.

### Changed
- **Breaking:** `blocks` answers `styles` as `{id, name, purpose, based_on, css, computed, to_name}`; the `next` field
  is gone (what follows a style is decided by the server from the style a deviation is based on).
- A text document's state has `state_schema` 3 (it holds its styles); older states get the built-in styles.

## [0.6.0] - 2026-11-03

Security release: three findings of the first QA review (SEC-01, SEC-02, SEC-07).

### Added
- **The server answers only to its own names (SEC-01).** `create_app(allowed_hosts=...)`, `--allow-host NAME` (repeatable)
  and the module `claudia_server.hosts` (`AllowedHosts`, `HostGuard`, `host_name`, `is_loopback`, `machine_names`; internal for now, not in `__all__`). A request whose
  `Host` header is not `localhost`, an IP address (not `0.0.0.0` or `::`) or a configured name is refused: 403 for HTTP,
  close code 4403 for a WebSocket, before any other part of the application sees it. Before, the Origin check trusted
  the `Host` the page itself sent, so a page that had pointed its own name at 127.0.0.1 (DNS rebinding) could list,
  create and try passwords on the documents of a server on its visitor's computer. `--tls-name`, the name given with
  `--host` and this computer's host name are answered without further options; the start-up report lists the names.
- **Limits against abuse (SEC-02).** `Hub(max_documents=1000)` / `--max-documents N`: past it nobody can make a document
  (`HubError('unavailable')`, close code 1013) and nothing is hashed or written for the refused one. `Hub.ensure_room()`.
  `create_app(max_waiting=256, max_waiting_per_address=64)` / `--max-waiting`, `--max-waiting-per-address`: only so many
  connections may wait to be let in (they are turned away with 1013), so a flood of `hello` frames no longer queues behind
  the password hashing without end.
- **Access secret (SEC-02, optional).** `create_app(access_secret=...)` / `--access-secret-file FILE` or the environment
  variable `CLAUDIA_ACCESS_SECRET` (at least 16 characters): only those who know it can make documents (`"access"` in
  `hello`) or read `GET /api/docs` (`Authorization: Bearer ...`). A refused creation is answered like a missing document
  and costs nothing (D50, SEC-04). Without a secret nothing changes. `Gateway.accepts_secret()`.
- `--behind-proxy` (SEC-07), see below.

### Changed
- **Breaking:** a server only answers to the names above. A server that was reached by another name (a proxy that passes
  the name people typed, a name in DNS, `http://myserver:8765` from another computer) now answers 403 until the name is
  added with `--allow-host` (or `allowed_hosts=`). The 403 page and the log (once per name) say so.
- **Breaking:** `--no-tls` on any address other than this computer's (`127.0.0.0/8`, `::1`, `localhost`) is refused,
  because the passwords would cross the network in clear text (SEC-07). Behind a proxy that encrypts, add
  `--behind-proxy`. The Docker image is not affected (it encrypts by default).
- `Gateway.admit(..., access=None)` takes the access secret the person gave. `Gateway(max_waiting=..., max_waiting_per_address=...,
  access_secret=...)`.
- CORS answers `Authorization` as an allowed header (the Bearer token of the access secret) for the configured origins.
- `scripts/start.py` refuses `--host` with an address other than this computer's unless `--tls` is given.

## [0.5.0] - 2026-11-03

### Added
- Presentations (E10.1): `claudia_server.creates.creates_methods` offers `slides`, `slide`, `shapes`, `styles`,
  `add_slide`, `add_object`, `move_object`, `resize_object`, `set_text` and `remove_object` besides the core methods.
  `creates_methods_with(library)` makes the table for a server with more shapes than the built-in ones. A shape comes
  from the library by its id and is copied into the document with the first object that uses it, in one history step.
- `python3 -m claudia_server --shapes DIR` (repeatable) adds the shape files (JSON) in DIR to a presentation server; the
  start-up report names the shapes and every file that was skipped, with the reason.
- `GET /api/docs` also tells which `app` the server hosts, so that a client knows what kind of document to create.
- `Hub.app`; `DocumentProvider.app` (a provider tells which kind of documents it holds; `MemoryProvider`, `FileProvider` and `SealedDocuments` do).
- `scripts/start.py --app creates` starts the presentation server (documents in `docs-creates`).

### Changed
- `methods_for(model_cls, *, shapes=None)` picks the presentation table for `creates` documents.
- claudia-server now depends on claudia-creates.
- **Breaking for custom providers:** a `DocumentProvider` must have an `app` property.

## [0.4.0] - 2026-11-02

### Added
- `SealedDocuments`: documents and their people in the encrypted container (`claudia-container`). It is the
  `DocumentProvider` and the `UserDirectory` in one, because the people of a document are the key slots in its file. A
  document is `docs/<id>.claudia` and a sealed journal next to it; the names, roles, passwords and content are not in
  any file in readable form. Keys live in memory only: a login by an owner or editor leaves them waiting for `open`
  (`key_ttl`, 60 s), and they are forgotten when the hub unloads the document. A viewer holds only the content key, so a
  viewer who logs in first after a restart is told that the document is sealed and an editor has to open it.
- `--plain-dir DIR`: the old unencrypted store of the early demos, by name, with a banner that says so.
- `replay(items, model_cls)` in `claudia_server.filestore`: rebuilds log and chat from journal items, shared by the plain
  and the sealed store.
- `Gateway(max_hashing=2)`: at most two password hashings run at once.

### Changed
- **Breaking:** `--dir DIR` now keeps sealed documents. Folders made by earlier versions are not read (use
  `--plain-dir` to keep using them).
- **Breaking:** `DocumentProvider` has a new method `release(doc_id)`, called when the hub unloads a document from
  memory. A provider of your own must have it (it may do nothing).
- Passwords are checked in a thread and not on the event loop (SEC-03), and an unknown document costs as much time as a
  wrong password (SEC-04). Creating a document adds its owner in a thread too.
- A password must have 8 characters, a capital letter, a small letter and a digit (in the sealed store).
- claudia-server now depends on claudia-container, and on `cryptography>=44`.
- The text app (composes): `claudia_server.composes.composes_methods` adds `blocks`, `suggestions`, `replace_text`
  (one request, one step in the history; a line break starts a paragraph), `set_style`, `look`, `hold` (locks the
  ± n words around the cursor, D11), `suggest` (assistant only), `accept_suggestion` and `reject_suggestion` (D63).
  The assistant has no direct write path into the text: `replace_text` and `set_style` refuse it.
- `TextEngine` (`claudia_server.standin_text`): the scripted stand-in assistant for texts. It reviews and only suggests.
- `methods_for` and `stand_in_assistant_for` know the text app; `--model claudia_composes:TextModel` serves texts.

### Changed
- claudia-server now depends on claudia-composes.
- The AI user can answer with a language model (E7.1): `python3 -m claudia_server --ai MODEL_DIR` loads a model converted
  for OpenVINO (`--ai-device`, default GPU; `--ai-max-tokens`; `--ai-timeout`) before the server starts listening.
  `ModelEngine` asks the shared `claudia_ai.ModelRunner` (one model for the server, one question at a time, off the event
  loop) and turns the answer into something to say and requests to make (`set_cells`, `add_sheet`, `structure`); the
  assistant makes them like anybody, so roles, limits and locks apply. `model_assistant_for` makes such assistants.
- `AsyncEngine`: an engine that is awaited (`plan_async`), for anything slow. `Assistant(max_waiting=...)` refuses
  questions that would wait behind too many others.
- Optional dependency `claudia-server[openvino]` (installs `openvino-genai`).

### Changed
- claudia-server now depends on claudia-ai.
- `Assistant` accepts an `AsyncEngine` as well as an `Engine`.

## [0.3.0] - 2026-11-02

### Added
- `chat_log` method: the chat an account may read. `log` method: the newest entries of the visible history with a sentence for each (`summary`).
- `claudia_server.computes.computes_methods`: `sheets`, `cells` (a window), `set_cells` (what people type),
  `add_sheet` and `structure` for workbooks; `claudia_server.apps.methods_for` picks the table of a model, and the
  command line uses it.
- The `command` event has a `summary`.
- `add_user` method: the owner of a document lets a person in with a name and a password (editor or viewer). `Hub(directory=...)`
  (`create_app` fills it in), `Context.directory` and `Context.doc_id`.
- The AI as a participant: `Assistant` (a connection named `ai`, one per document, in the colour Iris) with a pluggable
  `Engine` (`Task`, `Say`, `Call`); it answers `@ai` messages to the asker and edits through the same methods as
  everybody, so locks and roles apply. `ScriptedEngine` is a stand-in for a real model; `Hub(assistant=...)`,
  `stand_in_assistant_for` and `--no-assistant`.

### Changed
- claudia-server now depends on claudia-computes.

## [0.2.0] - 2026-11-02

### Added
- `GET /api/docs` and `Hub.listing()`: the documents on the server (`id`, `app`, `modified`, `online`), most recently
  changed first; no names, no content. `create_app(..., list_documents=False)` and `--no-list` switch it off.
- `DocumentProvider.documents()` and `StoredInfo`.
- `FileProvider` and `FileDirectory`: documents (a journal per document) and users (`users.json`, hashes only) in a
  folder, for a demo server (`--dir DIR`). Not encrypted; the container (E2) replaces it.
- `ScryptDirectory.dump()` and `load()`.

### Changed
- `MemoryProvider.open` now also restores the chat of the document.

## [0.1.0] - 2026-11-02

First version (E3.1).

### Added
- The protocol (version 1): JSON frames over one WebSocket per person and document; `MethodTable` (extensible per
  app), `core_methods` (ping, snapshot, lines, changes_since, history, checkpoints, users, apply, undo, redo,
  save_checkpoint, presence, lock, unlock, chat), error codes including `locked`, `conflict` and `stale`.
- `Hub`, `HostedDocument`, `Connection` over a `DocumentProvider` (`MemoryProvider` for now): who receives which event,
  lock sweeping, idle unloading, connection limits.
- `create_app`: the WebSocket `/api/docs/{doc}/ws` with a `hello` handshake (name and password per document, creating
  a document makes its creator the owner), `/api/health`, `/api/protocol`, the web app and a landing page.
- `ScryptDirectory` (users per document; stand-in for the directory in the document file, E2.3).
- TLS by default: `ensure_certificate` makes and keeps a self-signed certificate; an optional plain-HTTP port redirects
  to https.
- `python3 -m claudia_server` (see `claudia_server.cli`).
