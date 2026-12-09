---
id: D1973
title: "The main process watches the AI server: restart after a death, held down after three, a hang killed, no memory cap"
status: current
applies-to: all
date: 2026-12-07
round: "E3.15 S7, the AI server (grilling with the owner, 2026-12-07; #710; branch e3-15-s7-ai-server)"
supersedes: []
superseded-by: []
---

# D1973 · The main process watches the AI server: restart after a death, held down after three, a hang killed, no memory cap

**A question running when the AI server dies (a crash, an out-of-memory kill) fails with a readable `ModelError`
("the model stopped; try again"), and the AI page shows the failure as the provider's health. The main process starts
the AI server again for the next question. After three deaths in five minutes (as D1886) it stays down until an
administrator saves the AI page again, and the page says so. A question that runs 30 seconds past its time limit
without an answer (generation hung inside the model's library, which never asks whether to stop) gets the AI server
killed, and that counts as a death. The AI server has no memory cap: an out-of-memory kill now takes it alone.**

**The test that must not break: with a real AI server and `FakeModel`, the AI server is killed with SIGKILL in the
middle of a question; the asking document gets a readable error, another document answers `ping` within 100 ms, the
next question starts a new AI server and is answered, and the AI page showed the failure.**

**Notes.** Owner, 2026-12-07 (#710, Q5, Q14, Q16). No memory cap: OpenVINO maps far more address space than it uses, so
the Linux cap of `memory_cap` (an address-space limit) would break it, and the memory of a GPU or NPU is not counted
anyway.
