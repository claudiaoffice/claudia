---
id: D1922
title: "How heavy jobs run is a server setting: how many at once, their time limits, the wait and the idle end"
status: current
applies-to: all
date: 2026-12-05
round: "E3.15 S5 the DocumentExecutor (grilling with the owner, 2026-12-05, rounds 1 and 2 of #739; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1922 · How heavy jobs run is a server setting: how many at once, their time limits, the wait and the idle end

**`ServerSettings.jobs` (`JobSettings`) holds how many heavy jobs run at once on the server (`heavy_jobs`: one for
each CPU, at least 2), the longest a job of each kind may run (a heavy formula 30 s, an import and an export 120 s;
past it the worker is stopped and the job fails), how long a view request waits for further changes (0.3 s) and how
long a worker without work is kept (60 s). An administrator changes them (`PUT /api/admin/settings/jobs`, later on
S8's page), `--heavy-jobs` overrides the number at the start; the code keeps only the defaults. The main process holds
the tokens of every document process and sends each of them the rest. A token is taken when a job is handed to its
document's executor, so waiting behind the document's own jobs counts.**

**Notes.** Owner, 2026-12-05: round 1 Q3 (the number of CPUs; refused at once), Q7 ("the limits go into a configuration
file, not the code").
