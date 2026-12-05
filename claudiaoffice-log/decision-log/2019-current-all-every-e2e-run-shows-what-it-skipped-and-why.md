---
id: D2019
title: "Every end-to-end run shows what it skipped and why, also when it passed"
status: current
applies-to: all
date: 2026-12-04
round: "PROC-79 and PROC-80 (branch proc-79-80-e2e-reporting)"
supersedes: []
superseded-by: []
---

# D2019 · Every end-to-end run shows what it skipped and why, also when it passed

**Decided 2026-12-04** by the owner ("fix both bugs") on the report of which spec scenarios run in CI.

**Rule.** After a pytest run that passed, `./run-e2e.sh` shows the reasons it skipped tests for, one line for each
reason with how many tests, most first. The specs run asks pytest for the same summary as the regression run
(`pytest_command`: `-rfEs`).

**Why.** A skip is a promise the tests do not keep yet: a step without code, a decision not taken, a tool the machine
lacks. CI keeps a job's logs only when it fails, so on a green run the list was nowhere to be seen, and 188 scenarios
"not automated yet" went unnoticed. One line per reason (not per test) keeps the list readable: a step that blocks
14 scenarios shows once, with 14.

**Consequences.** CI's end-to-end logs are longer, by about 160 lines in Chromium and 60 in Firefox. The logs are still
uploaded only on failure; nothing else in them is needed on a green run.
