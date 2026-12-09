# E3.15 · Crash isolation: one process per open document

Branch `e3-15-crash-isolation`. Taiga: story #563 (E3.15), umbrella task #617, the DocumentExecutor of #683.
**Status: S1–S5 built (#705, #706, #707, #708, #709); S6 under way (#744, #616 built); S7 built (#710); S8 built (#711).** Decisions
D1880–D1898, D1960–D1973.

**One architecture (D1965).** Every product runs each open document in a process of its own: a server with a folder
on any system, the Windows service, and the desktop apps' own server (GTK, Neutralino) on Linux, macOS and Windows.
Where Python has a forkserver (Linux, macOS) a document process is forked from it; on Windows it is spawned, with one
started ahead (D1890). That is the only difference. One process (`--in-process-documents`, or a server of documents in
memory) is the test and development mode, not a product.

## The goal, and the two halves of it

One person's document must not stop another's. Two different things get in the way, and the design needs both:

- **The process boundary** decides how much a crash takes with it: a segfault in a C extension (lxml, Pillow,
  openvino), an out-of-memory kill, a hang. Today it is everything: every app and every document runs in one process
  (D430). With D1880 it is one document.
- **Work off the loop** (the DocumentExecutor, D1882) decides whether the people *in the same document* go on typing
  while a pack, an export, a render, outcomes or a heavy formula run.

What is already isolated: an exception in a method (`Connection.handle` answers `internal`), and a dying worker of the
pool (`WorkerPool` replaces the broken executor, D134).

## The picture

```
                       windows (web, desktop)
                                 |
  +------------------------- main process ---------------------------+
  | gateway (sockets, frames)  supervisor (restart, watchdog)         |
  | shared services (web app, admin, fonts, hyphenation)  room (cap)  |
  +----------+--------------------+--------------------+--------------+
             | socket pair        |                    |
     document A (computes)  document B (computes)  document C (composes) ---> AI server (spawned; E7.1: serves several later)
     hub, journal, keys     hub, journal, keys     hub, journal, keys
             |                    |                    |
          helper A             helper B             helper C      (started on demand; tokens from the main process)
```

## What was decided (D1880–D1898, D1960–D1973)

| | Decision |
|---|---|
| D1880 | One process per open document on a server; supersedes D436 |
| D1881 | A document's key stays in its process and its helper; the password is checked there |
| D1882 | One helper per document runs its heavy jobs in order; tokens from the main process bound them (D134 in part) |
| D1883 | Results: a snapshot (pack, export) always lands; a view (heavy formula, outcomes, render) only with unchanged inputs, newest only |
| D1884 | A formula that defers is computed whole, off the loop (D1314 in part) |
| D1885 | Commands stay on the document's loop unless they meet a heavy function; PERF-07 to be measured |
| D1886 | Supervisor: close 4512 (not final), watchdog 5 s log / 120 s kill, three deaths in five minutes, memory cap on every process (as D2017 caps an import) |
| D1887 | One socket pair per document process; frames pass unread; small JSON for control |
| D1888 | `--document-processes` / `--in-process-documents`; most open documents, default 50 (its desktop in one process superseded by D1965) |
| D1889 | The model runs in an AI host; documents hold a remote engine |
| D1890 | On Windows a document process is spawned, from a server that imports little, with a warm spare |
| D1891 | Document processes only for a server with a folder; one process the default until the supervisor (S4) |
| D1892 | A document's AI engine runs in its process; only the model's answers and who answers cross |
| D1893 | The main process answers what the store knows; a document process starts from a plan and asks for the server's fonts |
| D1894 | The systems part ways in one place: whether Python offers a forkserver |
| D1895 | A dead document comes back when its windows do (4512); every end the server did not ask for is a death |
| D1896 | A document held closed after three deaths stays closed on disk until an administrator opens it (4513) |
| D1897 | The watchdog (a beat a second, 5 s logged with the stack, 120 s killed) and the memory cap (4 GiB, Linux) are settings |
| D1898 | Document processes by default for a server with a folder (its desktop apps and Windows service in one process superseded by D1965) |
| D1960 | A document's executor is a thin layer around a worker pool of its own, in both kinds of server |
| D1961 | A view is compared by the values it read; only the newest request of a kind runs (after 0.3 s), and a change stops it |
| D1962 | How heavy jobs run is a server setting: how many at once, their time limits, the wait and the idle end |
| D1963 | The main process never waits on a document process |
| D1964 | A document's worker starts from its own forkserver for now; in S6 it is forked from the server's (#744); stands for Windows only since D1966 |
| D1966 | The main process starts every document's worker from the server's forkserver, and owns it (#744, #815) |
| D1967 | Large what-if outcomes are computed in the document's worker, from their component alone, and land as a view (#616, #857) |
| D1968 | A container's render runs in the document's worker as a view, with a token, and is never dropped for want of one (#614, #857) |
| D1969 | Packing a sealed document runs in a thread of its process, and its writes wait in a queue meanwhile (#615, #857) |
| D1970 | The AI server: a program of its own with a REST API; a claudia server spawns its own (D1889 in part) |
| D1971 | The AI server keeps no conversation; a small model's window is met in the document's engine (an E7 story) |
| D1972 | A stopped question stops the model across both hops; the AI server refuses fast past 8 waiting |
| D1973 | The main process watches the AI server: restart, held down after three deaths, a hang killed, no memory cap |
| D1965 | One architecture for every server and desktop; fork or spawn is the only difference; one process only for tests (#746-#749) |

## Measured on 2026-12-04

| What | Time | Memory |
|---|---|---|
| `import claudia_core` | 0.14 s | 26 MB |
| `import claudia_computes.model` | 0.29 s | 32 MB |
| `import claudia_composes` / `claudia_creates` | 0.17 s / 0.16 s | 27 MB / 26 MB |
| `import claudia_server.hub` (loads all apps, FastAPI, the readers and writers) | 1.49 s | 117 MB |
| a bare `spawn` | 0.06 s | — |

So a document process must not import `claudia_server` as it is. Budgets for the first slice: at most 60 MB for an idle
document process and at most 150 ms to open a document, with a forkserver that has the kernel loaded.

## S1: what a document process costs (#705, 2026-12-04)

Measured with `document_process.document_processes` (a forkserver that loads the hub, every app's method table and
model, then freezes the garbage collector) and a stand-in document process that opens a new document and runs a full
collection (`tests/document_child.py`). Own memory is the process's private pages (`/proc/<pid>/smaps_rollup`): what
ending it gives back.

| Started by | Opens in | Own memory |
|---|---|---|
| `spawn` (imports everything itself) | 1,520–1,560 ms | 91–92 MB |
| forkserver, no `gc.freeze`, after a full collection | 10–25 ms | 55–56 MB |
| forkserver with `gc.freeze`: composes | 13–18 ms | 7.8 MB |
| forkserver with `gc.freeze`: computes | 28–32 ms | 10.9 MB |
| forkserver with `gc.freeze`: creates | 11–13 ms | 7.5 MB |

The forkserver itself starts once in 1.6–2.9 s and holds about 100 MB, which every document process shares.

**Findings.**

- **Both budgets hold on Linux without an import diet.** What a fork shares costs it nothing, so loading every app in
  the forkserver costs one copy, not one per document. The diet is still built (round 1, below): Windows has no
  forkserver, and every job helper there is spawned too.
- **`gc.freeze` is what makes it work.** A collection writes to every object it looks at, and without the freeze one
  full collection made 48 MB of shared pages a process's own. The guard
  (`tests/test_document_process_performance.py`, one of the performance guards) sets its tripwire at 25 MB, below
  the budget, because that loss (56 MB) would still pass a 60 MB check.
- **For S3: the parent's main module runs again in every child.** Python skips that for a package's `__main__`, so
  `python -m claudia_server` is safe. But a launcher that is a file (a console script, the desktop shells, the
  Windows installer's executable) is imported again by each document process, and whatever it imports at the top
  level is then that process's own: a measuring script that imported pytest that way took 300 ms and 26 MB. Each
  launcher is to be checked.
- **For S3: the preload is global to the process.** On Linux a `ProcessPoolExecutor` forks from the same forkserver,
  so the preload has to be set at the server's start, before anything starts a process, or it is silently ignored.
- Not measured: a large document (its own data is its own whatever the process), a sealed store (the key derivation
  is a login's cost, not a process's), macOS (forkserver exists, no `/proc`) and Windows (no forkserver: `spawn` only,
  1.5 s and 90 MB per document before the import diet, about 0.5 s and 47 MB after it, with a spare started ahead).

### Per operating system (owner's questions, 2026-12-04)

| Where | Server started as | Documents (D1965) | A child process (document or job helper) |
|---|---|---|---|
| Linux desktop (GTK), Linux server (Debian package, Docker) | `python -m claudia_server` | a process each | forkserver: 10–12 MB, 12–44 ms (measured) |
| macOS desktop (Neutralino) | `python -m claudia_server` | a process each | forkserver: 25–28 MB, 10–17 ms (measured on the owner's MacBook Air M1, with round 1 of the diet) |
| Windows desktop (installer) and Windows server (service `ClaudiaServer`, D743) | `claudia-server.exe` (PyInstaller, D740) | a process each, spawned, one started ahead | spawn only: 1.37–1.41 s and 92 MB before the diet (GitHub's `windows-latest`, with and without Defender; Defender adds about 3 s to the very first start only) |

Windows has no `fork()`: `CreateProcess` always starts a program fresh, so a child cannot share what its parent loaded.
macOS has `fork()`, but Python starts with spawn there because a fork of a process that loaded Apple's frameworks can
crash; the forkserver avoids most of that (it has no threads and loads only Claudia's modules).

**macOS, measured** (owner's MacBook Air, M1, 8 GB, macOS 27.2, spike `e3-15-spike-document-processes` with round 1 of
the diet; memory is the physical footprint, as macOS lets psutil read USS only with root):

| Started by | Opens in | Own memory |
|---|---|---|
| spawn | 272–291 ms | 48 MB |
| forkserver, no `gc.freeze` | 26–37 ms | 45 MB |
| forkserver + `gc.freeze`: composes / computes / creates | 10–11 / 17 / 9.5 ms | 25 / 28 / 25 MB |
| 20 at once (forkserver + `gc.freeze`) | all open in 105 ms, none failed | 504 MB together |

The forkserver works on macOS: no crash, no warning about `fork()`, all twenty up. Each process holds about three
times as much of its own as on Linux. Two reasons, neither separated by this spike: the footprint is not USS, and
Apple Silicon's pages are 16 KB instead of 4 KB, so one write copies four times as much. It is within the budget of
60 MB, above the guard's tripwire of 25 MB (the guard runs on Linux only).

### Import diet, round 1 (owner's yes, 2026-12-04)

What a process loads, measured in a fresh interpreter (best of ten, before and after alternating; memory and modules
are the same every run):

| What | Before | After |
|---|---|---|
| the main server (`claudia_server.cli`) | 1.55 s, 119 MB, 1,377 modules | 1.02 s, 90 MB, 868 modules |
| a document process: hub and composes | 1.54 s, 119 MB, 1,374 modules | 0.48 s, 64 MB, 531 modules |
| hub and computes | as above | 0.86 s, 69 MB, 602 modules |
| hub and creates | as above | 0.66 s, 64 MB, 516 modules |

The cuts: the package's names load when first used (`__init__.__getattr__`); the office files' readers and writers
load when a file is read or made (`imported`, `office_export`, `formats` with its own table `FORMAT_APPS`, `uploads`,
the app method modules, `composes_annotations`); fonts are changed through `font_changes`, not through the settings
page's module; the hub loads computes for a workbook only. `tests/test_document_process_imports.py` holds it: a
document process loads neither the web server nor a file format, the hub no app, the main server no file format.

On Windows (GitHub's `windows-latest`, spawn, spike run 47316328164) a document process went from 1.37–1.41 s and
92 MB to 0.69–0.72 s and 49 MB, and twenty at once from 11.0 s and 1.7 GB to 5.3 s and 0.9 GB; Defender only slows
the very first start. That meets the memory budget and still misses the one for opening (150 ms) about fivefold.

### Import diet, round 2 (owner's choice of option 3, 2026-12-04)

Windows servers get document processes with a warm spare, and the diet goes one round further. What a document still
loaded beyond its app was looked at piece by piece:

- **Rendering** (`claudia_render`, which loads its renderers and their font tools): the hub needed only its two error
  classes, `containers` an annotation and `default_alt`. Loaded now when a picture is made.
- **Search patterns** (`regex`, 40 ms): loaded by `claudia_search.engine` when a search compiles. The search engine
  itself stays: its methods are registered with each app's table, and splitting them would buy some 30 ms.
- **Fonts** stay: a document attaches them on opening, and its first styled edit looks the family up in the server's
  catalogue (D1043). Deferring them would move their 0.1 s onto the first keystroke.

Round 2 takes 6–7 MB and about 0.07 s off round 1 (composes 64 → 58 MB, computes 69 → 62 MB, creates 64 → 58 MB, the
main server 90 → 88 MB): less than the estimate of 45–50 MB, because the renderers' share was mostly the fonts. The
guard holds it (`ON_DEMAND` in `tests/test_document_process_imports.py`).

On Windows (spike run 47319884384) a document process took 0.50–0.72 s (medians 0.51–0.59 s) and 47 MB after round
2, twenty at once 3.8 s and 0.86 GB; after round 1 it was 0.69–0.72 s, 49 MB and 5.3 s. Part of the time is a faster
runner: Linux's spawn row of the same run went from 0.41 to 0.29 s.

**S1's answer.** D1880 holds: Linux and macOS start a document process from the frozen forkserver within both budgets,
Windows by spawn from the dieted imports with a warm spare (D1890).

## S2: the seam in one process (#706, 2026-12-04)

`app_host.py` says what the main process may ask of an app (`AppHost`, D1887) and what a window is to the socket
(`Session`). `suite.Module` answers it in this process; S3 puts a document process behind the same calls.

| Stays in the main process (`app.py`) | Behind the seam |
|---|---|
| the origin, the waiting queue, the hello read and checked, the throttle of failed logins, the access secret (as `Hello.may_create`), the upload desk, the socket's queue and its refusals | the login, a recovery key, making the document, reading and taking in an import, the setup of a new document (`AppHost.enter`, `app_host.enter_here`), hashing ahead before a request (`LocalSession.handle`) |
| the routes: list, lookup, upload, place, protocol | `exists`, `find`, `listing`, `place`, `describe_methods` |
| the settings pages | `use_ai`, `tell_open_documents`, `use_server_fonts`, `open_documents_asking_for` |

What every app's logins share on one server (the cap on hashing, one new document at a time, letting go of an upload)
is `app_host.Guards`, made once by the gateway. The throttle is told of a good login at the same moment as before,
right after the password check and before the document opens (`enter`'s `on_admitted`).

`tests/test_server_app_host.py` holds the seam: entering (a new document, a wrong password, no leave to make one),
and that `app.py` and `admin_api.py` reach no module's `hub` or `directory`. The one way left to a hub is
`Suite.hub_in_this_process` (`app.state.hub`), for tests and tools in the server's own process; S3 decides what it
becomes when there is no hub in the main process.

Not changed: what any client sees. Every existing test runs unchanged but one, which builds the socket's `_Live` by
hand and now gives it what entering returns.

## S3: a process per open document (#707, 2026-12-04)

The owner's answers to S3's eight questions (all yes to the recommendation): document processes only for a server with
a folder, one process the default until S4 (D1891); the AI engine in the document process, only the model's answers and
who answers crossing (D1892); a pool of one worker per document process until S5, the main process answering what the
store knows, a picklable plan and calls for the fonts (D1893); the spare on Windows only, and the one place the systems
part ways documented as such (D1894). Tests as Q8 said.

| Module | Side | What it is |
|---|---|---|
| `document_link` | both | one socket pair (`multiprocessing.Pipe`), read in a thread of each end and handed to its event loop; frames pass unread with a window's number; small messages; calls with answers, and `call_blocking` for a method of the document that is not `late` |
| `document_side` | document | `DocumentSide`: builds the hub from the plan, answers `enter` with a ticket, opens and greets a window on `connect`, ends when its document is unloaded, nobody came in, or the main process is gone (after letting go of the document) |
| `document_plan` | both | `DocumentPlan` (what a process starts from), `RenderPlan`, `Shared` (what it holds of the server's own, sent again on change) |
| `document_calls` | both | `LinkedDesk`, `LinkedRunner` (the AI), `LinkedServerFonts`, `LinkedFontGetter` (the fonts) in a document process; the answers of the main process |
| `document_host` | main | `ProcessHost` (the `AppHost` of an app with document processes), `DocumentProcesses` (a server's: start, the limit, the spare), `RunningDocument`, `RemoteSession` |
| `document_process` | main | `start_method` (forkserver or spawn, by what Python offers), `context_for`, `start`, `describe` |

What stays in the main process: the sockets and what lets a connection in (S2), one new document at a time, the room
for it (`max_documents` over every app, checked before a process is asked to make one), the cap on hashing passwords
(SEC-03: a document process asks for a slot and gives it back), the uploads, the settings pages, the font service, the
AI's runners and their health.

**What a document process never sends.** The two directions of the link are not alike: the main process sends
pickles (the plan, a hello with its file, the font catalogue, a model's answer), a document process sends JSON. The
main process never unpickles: a document process reads people's files with C libraries, and code that takes one over
must not reach the main process through a pickle. `tests/test_document_link.py` holds it.

**A window's welcome is one step** (`Session.greet`). In one process the welcome and the answer to the hello were
sent together, with nothing between; across processes an edit by someone else could fall between them. The document
process now opens the window and greets it in one step, on the main process's `connect`.

**Ending.** A document process ends after its document is unloaded (the hub's idle time, or `end` to make room), after
letting go of it (a sealed document is packed into its file), and says `ending`; the main process starts the next
process for the same document only once the last is gone. A process that dies closes its windows with 1011 (S4 makes
it 4512 and restarts it); the next login starts a new one. Ctrl+C reaches every process of a server's terminal: a
document process ignores it, and the main process ends them in order as it stops.

**The most open documents** (D1888): `ServerSettings.most_open_documents`, default 50, `PUT
/api/admin/settings/most-open-documents`, `--most-open-documents`. Past it the idle document unused longest is
unloaded first; one start at a time passes the check; if none is idle, `unavailable` (1013). The settings page shows it
with S8.

**Fonts and the AI across.** `add_font_to_server` is a method that is not `late`, so its two questions to the main
process (the administrator of a sign-in, adding the files) are `call_blocking`: the document's loop waits, as it waited
for the same work in one process. The answers of `font_add` and `font_get` carry the font catalogue after the change:
the step that pins the font right after looks it up there. A change of the server's fonts sends the catalogue to every
process before the event that makes the windows ask again. The AI's desk is sent again whenever an administrator
installs a provider; a runner that stays the same stays the same object in the document process, so a question
running on Claude is not stopped by the desk being sent again.

**Windows** (D1894, D1890). The table of D1894 says what differs. Tested on Linux by spawning: the spare is taken over
and refilled, and none is left when the server stops. Every launcher starts the server as `python -m claudia_server`
or as `claudia-server.exe`, whose entry calls `freeze_support()` first behind a `__main__` guard: a file launched
without that guard would start a whole server in each document process (seen with a scratch script).

**What the settings pages change reaches open documents.** Found by the browser specs run with document processes: a
server's name taken away on the settings pages was still in the history line of a font added from a document that was
open, because its process held the name it was started with. Every change through `/api/admin` (anything but a read)
now sends every document process what it holds of the server's own again, before the change is answered
(`app._settings_shared`, `Suite.share_settings`).

**Verified** (2026-12-04, Linux):

- The server's suite, with the new tests in real processes (`tests/test_document_*.py`); coverage now follows the
  processes a test starts (`concurrency = ["thread", "multiprocessing"]`), so a document process's own code is measured.
- The browser regression suite (`./run-e2e.sh regression`) with every server that keeps its documents in a folder
  switched to document processes: 33 of 34 parts green at once, the specs 501 passed and one failed, the stale name
  above; after the fix the font specs pass.
- A running server, over real sockets, in both modes: making a document, a request, a wrong password (4401), logging
  in again with what was said still there, importing an xlsx, the list; Ctrl+C ends it with every document packed and
  no process left.

**Not in S3.** The supervisor (S4, built since); the helper with tokens (S5; until then a pool of one worker per document
process); the settings page's field for the most open documents and a page of the document processes (S8); a run on a
real Windows server.

## S4: the supervisor (#708, 2026-12-04)

The owner's answers to S4's eight questions: the recommendation each time but Q3, where being held closed is kept on
disk ("Why not on disk? Looks more reliable to me"). Written up as D1895-D1898.

| Where | What |
|---|---|
| `supervisor` | `Supervisor`: counts each document's deaths in memory, holds one closed after three in five minutes and keeps that in `supervisor/held.json` of the state folder; `reopen` |
| `document_host` | `RunningDocument`: a death is a link that closes before the process said it let go of its document (and not while the server stops); its windows get 4512; the process is reaped and counted before the next one of the document may start; `watch` (the beat), `kill`, `how`; `letting_go` gives packing its own 60 s. `DocumentProcesses.start` runs the watchdog, `refuse_if_held` refuses a hello with `held` (4513). A death while somebody comes in answers `restarted` (4512) |
| `document_side` | answers the beat from its loop; `faulthandler` writes every thread's stack on a crash, and once when the loop has not put off its alarm for `log_after` seconds; holds the process to its memory before it opens the document (`memory_cap.cap_process`) |
| `server_settings` | `ProcessSettings` (`stall_log_seconds`, `stall_kill_seconds`, `memory_mib`), `PUT /api/admin/settings/processes`, `--watchdog-log`, `--watchdog-kill`, `--document-memory` |
| `admin_api` | `GET /api/admin/documents/held`, `POST /api/admin/documents/held/{app}/{id}/reopen` |
| `cli` | document processes are the default with `--dir` or `--plain-dir` (D1898), which the desktop launchers and the Windows service template give (D1965) |
| web | 4512 is not final: a notice, and the window connects again; `restarted` on a hello is tried again; 4513 is final |

**The test that must not break** (`tests/test_document_crash.py`): a server in uvicorn on a port, a plain WebSocket
client; 300 `set_cells` sent at once to a spreadsheet, SIGSEGV to its process after 40 are acknowledged; another
document's `ping` answers within 100 ms, the window is closed with 4512, and once it is in again every acknowledged
edit is in the cells. The browser spec `specs/server/document-restarted.feature` does the same from a page.

**Measured** (2026-12-04, Linux): a document process maps about 420 MB of address space with nothing open (the
forkserver's pages, its threads' stacks), so the cap is on address space with room: 4 GiB.

**Not in S4.** The page for document processes and the documents held closed (S8); a job object for the memory on
Windows (once document processes run there, D1898); a run on a real Windows server.

## S5: every document's heavy jobs in a worker of its own (#709, 2026-12-05)

Two rounds of questions (#739): the first from a session that had proposed to replace `WorkerPool`, the second with the
owner after a review of what S1-S4 had built. What the owner meant by the DocumentExecutor was always only this: every
document is isolated from the others, and its heavy work leaves its loop so that its people can go on. So the pool
stays; the executor is a thin layer around a pool of one per document (D1960), and a document may get more workers
later. Written up as D1960-D1963.

| Where | What |
|---|---|
| `document_link`, `document_host`, `document_calls` | the main process never waits on a document (D1963): the main end of a link writes from a thread through a queue of at most 32 MB (`LinkFull`); making room stops an idle document that has not ended within 10 s (`END_WAIT`); the fonts a document adds are written in a thread |
| `document_executor` | `DocumentExecutor`: `snapshot()` (always lands) and `view()` (lands only if `inputs()` is unchanged; newest request of a kind and cell only, after `wait_seconds`; `changed()` stops a running one with its worker); one job at a time per worker, the time limit of its kind counted from its start; an idle end. `Tokens`, `LocalTokens`, `HeldTokens` (what one document process holds, all given back when it ends) |
| `hub` | the shared pool goes: `Hub.executor_for(doc_id)` (an import's executor comes before the document), `forget_executor`, `use_jobs`, `tokens` (every hub of a server shares them), `make_pool` (a test's own pool) |
| `office_export`, `app_host`, `heavy_dispatch` | export and import are snapshots; a heavy formula is a view of the whole formula (`claudia_computes.heavy`, D1884), whose inputs are compared by value |
| `claudia_computes.heavy` | `heavy_job` (the formula and a frozen copy of the cells it reads, sparse), `compute_heavy` (in the worker, heavy calls inline), `heavy_inputs` (the fingerprint); `Calculator.landed` keeps an answer for equal inputs, so that a dynamic formula does not send a new job after every landing |
| `server_settings`, `admin_api`, `cli`, `suite` | `JobSettings` (`heavy_jobs`, `wait_seconds`, `idle_seconds`, `limits`), `PUT /api/admin/settings/jobs`, `--heavy-jobs`, `Suite.use_jobs`: the main process holds the tokens, every document process is sent the rest (`Shared.jobs`) |
| `document_side` | its hub takes its tokens from the main process over the link (`LinkedTokens`) |
| `workers` | `WorkerPool.kill()`, `pids()`; `submit()` hands a job over in a thread, because a pool starts its processes there: on the loop that held a document's people up for 80-150 ms on its first heavy job |

**The tests that must not break** (`tests/test_document_heavy_jobs.py`, a server of document processes over real
sockets, with a workbook that knows a slow heavy function): an edit to a document is answered within 100 ms while its
heavy formula runs in its worker, and the formula's answer lands afterwards, computed whole; a worker killed with
SIGKILL during a heavy job fails only that job, the formula is computed again in a new worker, and the document goes
on editing and exporting. That an export answers `internal` when its own worker dies is `test_server_export_offload.py`.
(Round 1 Q10 asked for SIGKILL during an export; an export is too short to be killed reliably in a test, so the heavy
job stands in for it.)

**How the worker starts inside a document process (round 2 Q4, measured 2026-12-05 on Linux; the owner: "Keep a, b in S6", D1964, #744).**
A `ProcessPoolExecutor` in a document process does not use the server's forkserver: it starts a forkserver of the
document's own, a fresh Python, and forks the worker from that. Option (a) was to preload what the jobs need into that
forkserver. Measured with a stand-in document process:

| Case | First job | Next job | Document | Its forkserver | Worker (own) |
|---|---|---|---|---|---|
| export, nothing preloaded | 0.91-0.93 s | 1 ms | 5.8 MB | 17 MB resident | 55 MB |
| export, office formats preloaded, frozen | 0.94 s | 1 ms | 5.9 MB | 76 MB resident, shared with the worker | 5.9 MB |
| heavy formula, nothing preloaded | 0.33-0.35 s | 1 ms | 5.8 MB | 17 MB resident | 23 MB |
| heavy formula, computes preloaded, frozen | 0.34 s | 1 ms | 5.8 MB | 35 MB resident, shared with the worker | 7 MB |

So the preload only moves the imports from the worker to its forkserver: the first job costs the same (about a third of
a second for a formula, one second for an export, again after each idle end), and so does the memory of the pair (about
70-90 MB while a document has a worker). The other way, option (b), forks the worker from the server's forkserver,
which has the hub and every app loaded already (10-40 ms, 8-12 MB of its own) and needs the main process to start it
and hand its pipe to the document process. Built as it stands: (a) without a preload, the Python default. Since
`submit` runs in a thread, the start no longer holds up the document's people; it delays only the first job.

**Not in S5.** Packing, render and what-if outcomes move in S6; a "calculating" mark (D1314) needs its own round; a
heavy formula that keeps failing is tried again on every change; `NOW()` in a heavy formula reads the worker's clock
and moves only when its inputs change; `INDIRECT`/`OFFSET` after a heavy call in a formula give `#REF!` (their reads are
not known when the job is made); a run on Windows and macOS.

## #746: document processes on Windows (2026-12-06)

Every server test runs on GitHub's `windows-latest` in the gate, and the tests of document processes have a job of their
own there (`Document processes on Windows`, about 13 minutes): spawned with a warm spare, killed with
`TerminateProcess`, stopped with `NtSuspendProcess` and found through `Win32_Process` (`tests/process_tools.py`). What
it found:

- A process that ended without ending its document processes hung at exit: `multiprocessing` joins its children then,
  and a document process waits for its link to close. On Linux the forkserver hid it. `document_process` now ends them
  at exit, from a hook registered after `multiprocessing`'s own, so that it runs first (D1963).
- A presentation in its own process found none of the server's templates (E10.4 came to `main` with the templates in
  the main process only): it now asks the main process for the one chosen (`document_calls.LinkedTemplates`).

Opening a document on Windows costs what the S1 spike measured (0.50-0.72 s, 47 MB). Still open: a job object for the
memory cap, and a run on a real Windows server.

## #747: the desktop apps and the Windows service on document processes (2026-12-06)

The GTK and Neutralino launchers and the Windows service template no longer say `--in-process-documents` (D1965). The
installer workflow builds the frozen `claudia-server.exe` and runs it with document processes on `windows-2022` and
`windows-2025` (spawn through `freeze_support`, `packaging/windows/server_entry.py`). On Linux the server, started with
the GTK launcher's own command line, reports document processes, and a killed document's window gets 4512 and comes
back.

`scripts/measure_document_processes.py` measures a server as the desktop starts it: one document of each app, made,
then exported twice. It runs in the Windows job of CI. Each document's own memory:

| | Linux (forkserver, 22 CPUs, busy) | Windows (spawn, GitHub's `windows-latest`, 4 CPUs) |
|---|---|---|
| server answers | 2.4-3.2 s | 1.3 s (with the spare: 47 MB) |
| a document made and opened (its password hashed) | 0.7-0.8 s (the first 2.2 s: the forkserver starts) | 1.1-1.2 s |
| a document process, open | 19-21 MB | 48-50 MB |
| the first export (its worker starts) / the second | 2.3-3.2 s / 0.01-0.1 s | 0.9-1.0 s / 0.02-0.09 s |
| a document process after an export | 53 MB (22-24 MB since the fix below) | 76 MB (51-52 MB since the fix below) |
| its worker (ends after a minute without a job) | 59-61 MB, and 5 MB for its forkserver | 63-73 MB |

The worker costs as much as a process of its own because it starts from a forkserver of the document's own (D1964),
which S6 replaces with the server's (#744, D1966: see below).

### Why a document process grew after its first export (owner's yes, 2026-12-06)

The export runs in the worker, but the document process imported the writers too: `office_export` named
`office_formats.export_file` to send it and read the media type from `office_formats.FORMATS`, which loads every app's
readers and writers (26.3 MB, 516 modules); the text app's `export_office` and `export_options` also imported
`claudia_composes_io`, whose `__init__` loaded python-docx and the OpenDocument writer for `TextOptions`, `export_info`
and `Annotations` (17 MB more). Now the document process sends `office_export.export_in_worker`, which imports the
formats in the worker; the media types are `formats.CONTENT_TYPES` (a test holds them to `FORMATS`); and
`claudia_composes_io` loads its names when they are first used, `TextOptions` in a module of its own. Measured with the
script on Linux: a document process keeps 2.4-3.6 MB more after its first export instead of 26-33 MB (22-24 MB after
it, not 53); on Windows 1-2 MB more (51-52 MB after it, not 76), and the first export takes 0.6-0.7 s instead of
0.9-1.0 s, since the document process no longer imports the writers first. `test_document_process_imports.py`
holds both.

Still loading the formats in a document process: `imported.original_may_go`, which reads the fonts of a kept original
when a copy of an imported document is made. It is rare and is left as it is.

## S6 #744: a document's worker from the server's forkserver (2026-12-06)

The owner's answers are on #815 (D1966). Where document processes are forked (Linux, macOS), the main process starts a
document's workers from the server's forkserver, and the forkserver's key stays in the main process:

1. `document_worker.LinkedWorkerPool` (what `DocumentExecutor` asks of a `WorkerPool`) listens on a socket of its own,
   in a folder only this user may reach, and calls `worker` over the link with the socket's address and a key it made.
2. `RunningDocument._start_worker` forks `document_worker.run` from the forkserver (`document_process.start_worker`),
   keeps it in `workers`, and answers its pid.
3. The worker sets the document's memory cap, connects with the key (the challenge of
   `multiprocessing.connection`), and runs the jobs it is sent, pickled both ways. One thread runs them; the other
   only listens, so that the worker ends (`os._exit`) the moment its connection closes, even in the middle of a job.
4. The document process tells `worker_end` when it lets a worker go: an idle end, a time limit, a stale view, or a
   worker it found dead. The main process kills and reaps it; it kills every worker of a process whose link closed.
   A worker that dies before it connects is noticed within 0.1 s (`_accept` looks whether it still runs).

The plan says `workers_from_server` when the server forks document processes; otherwise (Windows, a test's spawn)
the document process keeps the `WorkerPool` of D1964. One process keeps its `WorkerPool` per document, too.
`WorkerPool`'s workers now watch their parent's sentinel (`workers.end_with_parent`), so on Windows too a worker
ends with its killed document process (Q2).

**Measured** (Linux, `scripts/measure_document_processes.py`, three documents each after two exports): each worker
holds 43-50 MB of its own and there is no forkserver per document (before: 64-67 MB and 5 MB); the server's processes
hold 302 MB together instead of 384 MB. The worker's start costs about 10 ms instead of 0.3 s (the prototype of #815);
an export's first job still loads the office formats in the worker (Q4: not preloaded), 0.6 s.

**Tests.** `test_document_worker.py` (the pool without a server: answers and errors, a killed worker, `kill` during a
job, a worker that dies before it connects); `test_document_heavy_jobs.py`: the worker is the forkserver's child with
the document's cap, and a worker running a job ends with its killed document process (must not break). The tests find
a document's workers through the main process (`process_tools.worker_of`).

## S6 #616: what-if outcomes off the loop (2026-12-06, D1967)

The owner's answers are on #857.

- **The kernel (`claudia_computes`).** `Outcomes.defer_above` is unset by default, so every component is computed
  with the edit, as before. The server's `HeavyDispatcher` sets it to `INLINE_WORK` (11,000 combinations run x cells:
  about 50 ms at PERF-10's 4.5 us each). A fresh component above it waits in `Outcomes.deferred` and keeps its last
  summaries; so does one that once took longer than `slow_after` (50 ms) with an edit. `outcome_jobs` makes the job:
  the component's formulas by their text, the functions they call, and a frozen copy of what they read from outside
  it (`heavy._rects` and `heavy._freeze`, as for a heavy formula). `compute_outcomes` builds a workbook of exactly
  that in the worker and runs the same `Outcomes` there, so the summaries are the document's own: the same sample by
  the seed, the same random numbers by seed and draw. `Outcomes.land` keeps them only while `job_inputs` is what the
  job was made from.
- **The server.** `HeavyDispatcher` sends each deferred component as a view of kind `outcomes` (time limit 60 s) and
  emits what landed as an ordinary `CellsChanged` on the document's bus: no step, no history, no new event for the web
  app. A stale answer is sent again at once; with no token, past the limit or with a dead worker it waits for the next
  change, as a heavy formula does. `outcome_table` takes the job at once and is answered later from the worker
  (`compute_outcome_table`); the document fills in the inputs' labels (`Outcomes.table_of`), which may be the text
  beside an input that no formula reads.
- **Measured** (Linux, PERF-10's model: three inputs of 30 alternatives, 1,000 formulas reading them; a loaded
  machine): an edit was answered after 12.7-16.7 s, now after 15-65 ms; the outcomes land 13.8-18.3 s later, the
  same work done in the worker. `MAX_WORK` (2 million cell computations) keeps one component within the 60 s limit.
- **Not done:** opening a document still computes its outcomes with the opening (in a thread, before a worker exists).
  No "calculating" mark yet (D1314).
- **Tests.** `claudia-computes/tests/test_outcome_jobs.py` (a job gives the document's summaries, sampled and across
  sheets too; deferring, landing, a stale answer; the table); `claudia-server/tests/test_server_outcomes_off_loop.py`
  (the edit answered at once and the outcomes landing as a `cells` event without a step; PERF-10's model with the real
  worker, an edit under 200 ms); `test_server_computes.py` (the table from the worker, a refusal from there too).

## S6 #614: a container's picture in the worker (2026-12-07, D1968)

The owner's answers are on #857 (Q6, Q7).

- **What moved.** `RenderDesk.render_into` asks the document's executor for the picture as a view of kind `render`
  (time limit 120 s; each tool keeps its own 60 s cap from `RenderPolicy`). `render_in_worker` runs the whole render
  in the worker: `RenderService.render` (the tool, the cache) and `decode_image` (checking and measuring the SVG). The
  worker builds the service from a `RenderRecipe` once and keeps it with an event loop of its own, so a tool is looked
  for and tried once; the tools and the font catalogue travel with every render, so a change on the settings pages
  reaches the next one. On the loop stay the "Render" step and the description and size of the frame, as before.
- **Tokens.** A render takes one of `heavy_jobs`; `RenderPolicy.concurrency` (two per document, no bound across the
  server) no longer bounds anything in practice, since a document's worker runs one job at a time. With no token free
  the render tries again every `RENDER_RETRY` (1 s) until one is free or a newer change of the container cancels it.
- **Where.** `cli._renderings` gives the one-process server its recipe; `DocumentPlan.renderings` gives a document
  process one from its `RenderPlan` and `Shared`. A desk without a recipe (a stand-in service in the tests) renders
  on the loop.
- **Pictures on disk (SEC-42, merged from main 2026-12-07).** A server of sealed documents keeps no picture on disk:
  `RenderRecipe.keep_results` carries that to the worker's service (`cli._renderings`: not sealed;
  `DocumentPlan.renderings`: as the process's own service). Without it the merge would have brought the pictures back.
- **Rasterising and PDF.** Rasterising SVG to PNG runs inside an export, which already runs in the worker; the server
  makes no PDF (D901). Nothing else of #614 was left on the loop.
- **Seen, not changed.** A document process holds its memory cap as a hard limit (`cap_process`), and so does its
  worker; a tool's own limit (`Limits.memory_mb`, 2 GiB for xelatex) above it could not be set and the tool would not
  start. With the default cap (4 GiB) this does not happen; it did not change with this move.
- **Tests.** `claudia-server/tests/test_server_render_off_loop.py` (the real service with a fake tool: the picture
  made by the worker and landed, waiting for a token, a newer change replacing a waiting render, the time limit);
  `test_document_heavy_jobs.py` (a presentation in its own process: the tool started by its worker);
  `claudia-render/tests/test_render_service.py` (the two failures survive pickling).

## S6 #615: packing in a thread behind the queue of the writes (2026-12-07, D1969)

The owner's answers are on #857 (Q9 "Thread", Q10-Q12).

- **Turns.** `JournalQueue.in_turn(job)` runs a job on the queue's writing thread (the journal pool), after every
  record queued before it; records queued meanwhile wait and are written after it, in order. It answers with a
  `concurrent.futures.Future`. Inline (no pool or no running loop) it runs where it is asked for, as the queue's only
  writer, so `release` from `housekeeping`'s thread, a store used on its own and the tests behave as before. A failed
  sync refuses the turns that wait behind it (`NotSaved`), as it refuses the records.
- **Sealed when written.** A journal record is sealed with the journal's generation and number, and a pack starts a
  journal of the next generation. So `SealedStore` queues `_Unsealed(part, payload)` and seals in `write_synced`, on
  the journal thread, with the writer as it is then; the keys stay in the process (D2011's point). The size limit of a
  record (`MAX_RECORD_BYTES`) is checked when the change is queued, so a record too large is refused with its change
  and does not fail the queue.
- **What runs in a turn.** The pack every `pack_every` changes (`_after_change` does not wait for it), the pack before
  a sealed copy (`sealed_copy_later`, the copy itself in a thread of its own) and the renewal of the keys
  (`set_role_in_turn`, `remove_person_in_turn`). The snapshot is taken on the loop, when the turn is asked for: the
  document is not read from another thread. A turn's writes of the file hold `SealedDocuments._lock` ("the one lock
  of that process"). The synchronous `_pack`, `sealed_copy`, `set_role` and `remove_person` wait for their turn.
- **The protocol.** `download_claudia`, `change_role` and `remove_person` answer late (`Later`). A change of the people
  is checked and published at once, so a person removed or lowered is cut off at once as before; the answer comes once
  the renewal is done. If the renewal fails, the person was cut off but stays in the file, and the owner is refused
  and can try again.
- **What it costs.** A change that comes while a pack runs is answered when the pack is done, and so is a read by
  anybody after that change (the gate, D2012). D1969's limit stands: should that wait reach about a second for
  documents of a realistic size, changes going on into a journal of the next generation become a task of their own.
  The snapshot is still serialised on the loop.
- **Tests.** `claudia-server/tests/test_server_pack_in_thread.py` (a turn in order on a journal thread, inline, refused
  after a failed sync; the pack every few changes, the pack of a sealed copy and a renewal in a journal thread while
  another person's ping is answered, with what came meanwhile opening again from disk). The barriers of
  `test_server_journal_writer.py` (pack, redaction, renewal) and its removed person, cut off at once, pass unchanged.

## Merging main: the glasses in document processes (2026-12-06, the owner's choice of option a)

Main brought E17.6's glasses, built for one process: `create_app` gave each app's hub the language service
(`module.hub.languages`), so a text in a process of its own had none and its glasses read nothing. Since D1965 every
product runs document processes, so the glasses would have read nothing anywhere.

- **Measured** with the German and English packages built from their pinned sources: a process that reads them for
  its glasses takes 1.3 s and 140 MB of its own at its first reading (a German word's suggestions: 3.4-4 s and 30 MB
  more). Read once in a forkserver that then freezes, and shared by a forked child: the child's first reading takes
  15 ms and 3 MB of its own.
- **Built (option a).** `Suite.use_languages()` and each module's `use_languages()`. `Shared` carries the packages'
  folder, the detectors' folder and the writing settings; it is sent again when Server settings ▸ Writing tools change
  (`suite.share_settings()`). Where processes are forked, `DocumentProcesses.share_languages()` has the forkserver load
  `_shared_languages` before it freezes, which reads the packages lazily as the server does and warms a reading in
  each language. A text takes them from there (`DocumentSide._serve_languages`); on Windows, or when the forkserver
  ran before the server knew its packages, the text's process reads them itself when its glasses first read.
- **Measured on a server** started as the product starts it: a text open with its glasses on holds what one without
  languages holds, plus 2 MB once it read German, and its reading answers in 10 ms. An eager read of the packages in
  the forkserver would have mapped 400 MB into every text; the lazy read maps about 166 MB, shared.
- **The import diet holds:** `glasses` and `languages` load `claudia_language` and FastAPI only when used.
- **Option b,** a language process of the server's own for every system, is #868.

## S7: the AI server (#710, 2026-12-07)

The owner's answers are on #710 (D1970-D1973). What is built, in order:

1. **The AI server** (`claudia_ai.server`, extra `claudia-ai[server]`): FastAPI around today's `ModelRunner` and
   `OpenVinoModel`; `PUT /v1/questions/{id}`, `DELETE /v1/questions/{id}`, `GET /v1/health`, `GET /v1/model` (the window
   in tokens), `POST /v1/tokens`; the key in a header; loopback only when spawned; at most 8 waiting, then `busy`.
   JSON both ways: the request as `document_calls._request_data` writes it, the `Turn` and the error kinds of
   `model_error`. The API goes into `docs/`.
2. **The main process's runner of the AI server** (in `claudia-server`): spawns it on every system (the frozen
   `claudia-server.exe` with a hidden entry), reads its port, asks it, cancels, watches health, kills a hang at the time
   limit + 30 s, restarts after a death and holds it down after three in five minutes (as `Supervisor`). It stands where
   `ProviderDesk.local` stands; `AiRuntime.apply` and `_start_saved_provider` make it instead of loading the model when
   documents run in processes.
3. **Cancelling across the link**: `ai_cancel` from the document process (a cancelled `LinkedRunner.answer`), the main
   process cancelling its `_answer` task and the questions of a dead document process.
4. **Tests**: the protocol against a real AI server with `FakeModel` (answer, error kinds, cancel, busy, health while
   loading); the test that must not break (D1973); the one-process mode unchanged.

**Built so far.**

- **S7.1 (#886):** `claudia_ai.server` and `claudia_ai.wire`, `Counting` (claudia-ai 0.6.0). A question is `PUT`
  under an id the asker chooses, so that it can be cancelled while it waits; an asker that closes its connection
  cancels it too. The health tells how long the model has worked on its present answer (`answering`), which the
  watchdog reads.
- **S7.2 (#887):** `claudia_server.ai_server_runner.AiServerRunner` (claudia-server 0.51.0). `AiRuntime(ai_server=)`
  is set from `--document-processes`; `AiRuntime.local_runner` makes either kind of runner and waits until the model
  is loaded, so a wrong folder is still refused where the administrator saves the AI page, and still stops a server
  started with `--ai-model-dir`. The desk holds an `ai_desk.Runner`. The frozen `claudia-server.exe` is an AI server
  when its first argument is `--ai-server`. Deaths are found when a question fails to reach the AI server or when the
  next question finds its process ended; each is told to the AI page in its own sentence (`_ai_state` shows a local
  failure's detail, not Anthropic's words).
- **S7.3 (#888):** a cancelled `Link.call` sends `cancel`; the answering end stops the calls it names `cancellable`
  (the main process: `ai_answer`), on that message or when the link ends, so a dead document process stops its
  questions too. Other calls (adding a font, a token) still run to their end and their answer is dropped: stopping
  them half done would be worse than the wasted work. `answer_ai` tells the AI server's runner which document asks
  (`app/doc`, a context variable read in `AiServerRunner.answer`).
- **S7.4 (#889):** the test that must not break, `test_ai_server_crash.py` (D1973): over real sockets, with document
  processes and a real AI server, the AI server is killed (SIGKILL) while it answers a text's question; a workbook
  answers `ping` within 100 ms, the person reads "The model stopped; try again.", the AI page shows the failure, and
  the next question is answered by a new AI server, which clears it. Beside it: the protocol tests of S7.1, the
  runner's of S7.2, the link's of S7.3, and the one-process mode keeping the model in the server's process.

**Verified** (Linux): every test file of `claudia-ai` and `claudia-server`, one by one with hang timeouts. **Not
run:** a real OpenVINO model; Windows (spawning `claudia-server.exe --ai-server` and the pipe that ends it); the
browser regression suite.

**Not in S7:** fitting a request to the model's window in the engines (a new E7 story, D1971), fairness between
documents and a queue position (E7.1), an AI server listening beyond this machine (E7.1).

## S8: the Documents page (#711, 2026-12-09)

Branch `e3-15-s8-document-processes`, from `e3-15-s7-ai-server`. Screens first: two mocks agreed with the owner
(`notes/mockups/e3-15-s8-documents-1-page.svg`, `e3-15-s8-documents-2-ai-server-states.svg`), then the scenarios
(`specs/server/documents-page.feature`, a draft for the owner's review), then four slices.

**One page, two parts (the owner's Q1).** Server settings ▸ Documents says what the server keeps and what runs now.
*Kept*: `documents_view.kept` counts each app's documents with the bytes they take on disk (`Hub.sizes`: a sealed
document is its file and its journal, a plain one its folder) and the last change, names the three largest, and reads
the free disk (`Hub.disk`); Maximum documents moved here from Access & documents, which is now *Access*. *In use*:
`documents_view.in_use` lists each open document's process with its people, its state (running, starting, idle with
seconds), its memory and its deaths in the last five minutes (`Supervisor.deaths`); the documents held closed come
on top with Open again…; the limits (most open at once, memory per document, the two watchdog times) are saved with one
button through the routes S3 and S4 already had. The page reads what runs every 5 s while it is shown, and the
sidebar's Documents item counts the documents held closed.

**Memory is what a process holds, not what it may take.** `process_memory.resident_bytes` reads the resident set from
`/proc/<pid>/statm` (the document process and its workers together). The cap of S4 limits address space, which is far
larger; a bar against the cap is a guide, not a promise. Without `/proc` (macOS, Windows) the page says the memory is
not known rather than guess: psutil would read it there, and this one figure does not yet justify the dependency.

**The AI server's states (Q7).** `AiServerRunner.status` says not started, starting (seconds so far), ready (questions
and how long the present answer runs; the window), failed, stopped or held; the AI page shows it under "Answering
now" and offers Start again when it is held down (`start_again`: its ends are forgotten, D1973). The AI server's
health gained `questions` for "answering 1, 2 waiting".

**Left open (Q4).** A Stop button for a stuck document is possible: everybody in it would lose the window and connect
again. The watchdog stops a document that has not answered for 120 s anyway; the owner decides later.

**Not done.** Names: a row shows the document's id, since the server keeps no title outside the sealed file. The
scenarios are not bound yet (the file is a draft until the owner approves it). No browser run.

## Slices, in order

| # | Slice | Taiga |
|---|---|---|
| S1 | Import diet and forkserver; measure the budgets. If they fail, D1880 is reopened | new task |
| S2 | The seam in one process: the gateway and the administration reach a document only through `enter` → session (no change in behaviour) | new task |
| S3 | Document processes: the socket pair (D1887), the switch and the open-document limit (D1888), idle exit, settings sent down | new task |
| S4 | Supervisor (D1886) and the test that must not break: kill a computes document with SIGSEGV during an edit; another document's `ping` answers within 100 ms, the window reconnects, every acknowledged edit is there | new task |
| S5 | DocumentExecutor: the helper and its tokens (D1882), results (D1883); export and import move from the pool to it; whole formulas (D1884) | replaces #683; #613 moves onto it |
| S6 | Jobs onto the helper: render and rasterise (#614), packing with D1881 (#615), outcomes (#616) | existing tasks |
| S7 | The AI server (D1889, D1970-D1973) | #710 |
| S8 | The administrator's page for document processes, screens first | #711 (#892–#895) |

S5 can start as soon as S2 is in `main`, beside S3 and S4: the helper works in one process too. #618 was closed by the
owner on 2026-12-04: SEC-19 is fixed (D2017, `memory_cap.py`, 2 GiB for reading a file); CODE-19 is still open in the
tracker and goes with S5, since it lives in the journal's file writing.

## Open, on purpose

- The "calculating" mark for a deferred cell (D1314) needs its own round, screens first.
- Whether PERF-07 is enough for long commands is to be measured (D1885).
- Capacity and queueing of AI questions are E7.1.
