---
id: D1965
title: "One architecture for every server and desktop: a process per open document; the only difference is fork or spawn"
status: current
applies-to: all
date: 2026-12-05
round: "E3.15 S5 the DocumentExecutor (with the owner, 2026-12-05, after comparing the two figures of the design document; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1965 · One architecture for every server and desktop: a process per open document; the only difference is fork or spawn

**Every product runs each open document in a process of its own: a server with a folder on any system, the Windows
service, and the desktop apps' own server (GTK, Neutralino) on Linux, macOS and Windows. Where Python offers a
forkserver a document process is forked from it; where it does not (Windows) it is spawned, with one started ahead
(D1890). That is the only difference between them. The desktop apps on Linux and macOS switch at once; the Windows
service and the Windows desktop switch once the tests of document processes, the must-not-break ones included, run
green on a Windows runner. One process stays only as the test and development mode of a server whose documents are in
memory, where a document process would have no storage to come back from (D1891); it is not a product mode. The path the
products run is proved by the browser tests, whose every server runs document processes: `./run-e2e.sh` sets
`CLAUDIA_REQUIRE_DOCUMENT_PROCESSES=1`, and a server that would keep its documents in one process does not start under
it. The tests of document processes, the must-not-break ones included, run on Linux and on Windows.**

**Notes.** Owner, 2026-12-05: "All use cases (all OSes, desktop clients, and servers) could use the same architecture
and the only difference would be spawn vs fork." The review found no reason the desktop should differ: a crash in a C
library that reads a file, a hang or a runaway formula on a desktop takes every open document with it too, and a
desktop opens few documents (a document process holds 8-12 MB of its own on Linux, 25-28 MB on macOS, about 47 MB on
Windows, plus the spare there). The Windows service's one process (D1898) was caution, not design. What one process
costs in code is small, because a document process runs the same hub, entering and sessions inside it (about 120 lines:
`Module`'s own `AppHost` methods, `Suite`'s branches, `app.state.hub`, the switch in `cli.py`); what it cost was that
most tests proved a path no product would run. Supersedes in part D1888 (the desktop shells' local server keeps one
process) and D1898 (the desktop apps and the Windows service keep one process).

Amended the same day (owner, #748): the plan to run the server's unit tests with document processes as well
(`CLAUDIA_TEST_DOCUMENT_PROCESSES=1`) was dropped. Of the 42 test files that build a server, 31 use a test model
(`ListModel`) or method tables of their own, which a document process cannot load: it starts from an app's model by
name. The browser suite already runs every server with `--dir`, hence document processes; the guard keeps it so.
