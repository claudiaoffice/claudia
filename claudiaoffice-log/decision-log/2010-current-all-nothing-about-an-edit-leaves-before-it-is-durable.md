---
id: D2010
title: "Nothing that carries an edit's content leaves the server before the edit is durable"
status: current
applies-to: all
date: 2026-11-30
round: "Bug eater, architecture track A1 (branch perf-02-journal-writer): PERF-02"
supersedes: []
superseded-by: []
---

# D2010 · Nothing that carries an edit's content leaves the server before the edit is durable

**Decided 2026-11-30** by the owner (PERF-02, Q1–Q15 of the design note).

D106 promised that an edit is acknowledged only once it is on disk. With the journal written off the event loop
(D2011) that promise has to hold for everything an edit reaches, not only the author's answer.

**Rule.** An edit is *durable* once `fsync` has returned for the journal file it is in. No frame that carries an
edit's content is sent before every edit queued ahead of it is durable: not the author's answer, not an event to
another person, not an answer to a read (a `ping` too, it tells the revision), not the welcome of a new window.
Ephemeral frames, which carry nothing of an edit, pass at once: presence, typing, `joined`, `left`.

**Notes.** Built in `claudia_server/hub.py` (`Connection.deliver`, `is_ephemeral`) and `app.py` (the welcome goes
through the gate). Every answer waits, an error too, so a window's answers keep the order of its requests.
