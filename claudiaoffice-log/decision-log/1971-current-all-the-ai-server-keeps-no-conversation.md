---
id: D1971
title: "The AI server keeps no conversation: every question carries its document's history"
status: current
applies-to: all
date: 2026-12-07
round: "E3.15 S7, the AI server (grilling with the owner, 2026-12-07; #710; branch e3-15-s7-ai-server)"
supersedes: []
superseded-by: []
---

# D1971 · The AI server keeps no conversation: every question carries its document's history

**The conversation of a person with the ai of a document stays in the document's engine (`ConversationMemory`,
D1892), and every question sent to the AI server carries what the model may know of it. The AI server keeps nothing
between two questions; the document's id travels with a question for fairness and, later, a queue position (E7.1),
never as memory. So no document sees another's conversation however many documents or servers one model serves, and an
AI server that dies loses none. A cache of what the model already read, kept by document and person, may come later
as a speed-up, never as the record.**

**The cost of a long history on a small model's window is met in the document's engine, not in the AI server: the AI
server tells its window (`GET /v1/model`) and counts tokens (`POST /v1/tokens`) from S7 on, and a story of E7 builds
the request to fit the window (the history newest first, the rounds of the exchange compacted once used, a fresh start
when a person's topic ends).**

**Notes.** Owner, 2026-12-07 (#710, Q11, Q11′, Q17): "the longer the session context / history, the worse the answers
of a local ai will get, which has a very limited context window." Today the history is the last 6 question-and-answer
pairs per person and the exchange of one question up to 8 rounds of 9,000 characters, in characters and the same for
every model. A session kept in the AI server would have to fit the same window: it would save the time of reading the
history again, not the quality of the answers.
