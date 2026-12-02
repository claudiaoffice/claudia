---
id: D1824
title: "One export at a time per person and document; closing the Export dialog does not stop it, and the dialog says so"
status: current
applies-to: all
date: 2026-12-02
round: "One office format interface; import and export on the worker pool (E3.17, branch e3-17-office-formats)"
supersedes: []
superseded-by: []
---

# D1824 · One export at a time per person and document; closing the Export dialog does not stop it, and the dialog says so

**Settled by the owner on 2026-12-01 (grilling Q14, Q17, Q18).**

* **One at a time.** While a person's file of a document is being made, another export of it by her is refused
  (`busy`, "Your export is still being made."), from any of her windows. The pool every document shares (D1316) is
  then not filled by one person's clicks; the dialog's busy button alone did not stop that, since Cancel and Esc
  (D128) close it while it waits.
* **Closing does not cancel.** The file is still saved when it is ready, and recorded (D1823); the dialog says
  "The file is being made. It will be saved when it is ready, even if you close this window." in its status region
  (BITV 4.1.3). Turned down: a cancel request (a new method, and an exit record that would have to be taken back).
* **A progress bar** is not part of E3.17: UX-113.
