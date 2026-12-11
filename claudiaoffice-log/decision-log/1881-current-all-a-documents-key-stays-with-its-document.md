---
id: D1881
title: "A document's key never leaves its document process and that process's own helper"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1881 · A document's key never leaves its document process and that process's own helper

**A document's key never leaves the process of that document and the helper that process started (D1882): never the
main process, never another document's process. The password of a person who logs in is checked in the document's
process; the main process passes the hello on and reads from it only what it needs to route it and to slow down failed
logins (D1266).**

**Notes.** Owner, 2026-12-04 (Q14). D436 said "logins happen inside the worker that owns the document, so document keys
never cross a process boundary"; that was written against the main process, which carries everybody's sockets. The
helper serves only its own document and is started by it, so it shares that document's trust, and packing (PERF-06) can
run there in full, sealing included. Turned down: sealing on the document's loop with only serialising and compressing in
the helper, which saves less of the time.
