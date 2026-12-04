---
id: D1892
title: "A document's AI engine runs in its document process; only the model's answers and who answers cross to the main process"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation, S3 (#707; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1892 · A document's AI engine runs in its document process; only the model's answers and who answers cross to the main process

**The engine of a document's ai (`ai.Ai` with its `AiRouter`: it reads the whole document and acts while it thinks)
runs in the document's process. What crosses the link to the main process is the model's answer to one request
(`ModelRunner.answer`) and the question who answers, given the owners' consent (the server's `ProviderDesk`): the
desk's state is sent to every document process when an administrator changes it, and each decides from it as the desk
would (`document_calls.LinkedDesk`); a provider's failure is told back for the AI page. This is also where S7 cuts: the
model moves into the AI host (D1889), the engine stays with its document.**

**Notes.** Owner, 2026-12-04, Q3 of #707. A request crosses as JSON and the answer as the main process's own object
(`document_link`: the main process never unpickles what a document process sends). A runner that the administrator
replaced answers no more: a question running on it stops at its next round, as in one process.
