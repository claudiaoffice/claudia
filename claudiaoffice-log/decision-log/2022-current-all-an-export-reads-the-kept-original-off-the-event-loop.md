---
id: D2022
title: "An export takes its job at once and reads the kept original off the event loop"
status: current
applies-to: all
date: 2026-12-04
round: "Bug eater, batch 8 (branch batch-8)"
supersedes: []
superseded-by: []
---

# D2022 · An export takes its job at once and reads the kept original off the event loop

**Agreed with the owner (2026-12-04, "fine with the fix suggestions"); built in batch 8 (PERF-17). Refines D1822.**

**Rule.** An export to an office format still takes its job at once on the event loop (D1822): the state, revision,
info, fonts and whether an original is kept, with the state and hash it was imported as. Only the original's bytes are
read later, in a thread, just before the file is made in the worker pool (`office_export.KeptToRead`). Reading a kept
original from a document file unpacks only that entry (and the format and manifest), never the document's kept fonts or
its other parts.

**Why.** The sealed store decrypts the original from the document file. It took about 1 ms per MiB of the whole file,
because every entry was unpacked, and it ran on the event loop, so a large kept file held everybody's answers.

**Why a thread is safe.** The sealed store copies the keys under its lock. Every write of the document file replaces it
atomically (`atomic_file`), so a read sees the old file or the new one, never a mixture. The journal is a file of its
own.

**What follows.** The original is read after the job was taken. If it is gone by then (the document was let go, or the
original was removed), the file is made anew and says why (`not-patched`, as for an original that is not the kept
file). The state of the export is the one asked for, as before.
