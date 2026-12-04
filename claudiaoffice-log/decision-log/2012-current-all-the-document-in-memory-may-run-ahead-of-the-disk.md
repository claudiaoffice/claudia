---
id: D2012
title: "The document in memory may run ahead of the disk; the gate holds frames per connection, after shaping"
status: current
applies-to: all
date: 2026-11-30
round: "Bug eater, architecture track A1 (branch perf-02-journal-writer): PERF-02"
supersedes: []
superseded-by: []
---

# D2012 · The document in memory may run ahead of the disk; the gate holds frames per connection, after shaping

**Decided 2026-11-30** by the owner (PERF-02).

**Rule.** An edit is applied in memory at once and its record queued (D2011); the next request sees it. What keeps
D2010 is the gate: every connection has one first-in-first-out list of held frames, each stamped with the queue's
position when it was built. A frame is sent when the durable mark reaches its stamp. A frame is held as the text
already shaped for its connection: role shaping (D1261) and the check whether its person was removed (D1263) happen
before it is held, so a held `person_removed` still reaches the person it removed.

**Notes.** Built in `Connection.deliver` and `Connection.release`; `HostedDocument` listens to the queue's
durable mark.
