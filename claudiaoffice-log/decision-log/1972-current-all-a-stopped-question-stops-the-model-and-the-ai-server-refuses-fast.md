---
id: D1972
title: "A stopped question stops the model across both hops; the AI server refuses fast past 8 waiting"
status: current
applies-to: all
date: 2026-12-07
round: "E3.15 S7, the AI server (grilling with the owner, 2026-12-07; #710; branch e3-15-s7-ai-server)"
supersedes: []
superseded-by: []
---

# D1972 · A stopped question stops the model across both hops; the AI server refuses fast past 8 waiting

**When a document stops a question (the person stops it, its time limit is reached, the document closes), the
document process tells the main process (`ai_cancel`) and the main process tells the AI server (`DELETE
/v1/questions/{id}`), whose model stops at its next token. When a document process dies, the main process cancels its
questions. The AI server holds at most 8 waiting questions for the whole server (a server setting); one more is refused
at once with "The ai is busy; try again in a moment." The 4 per document (`Ai.max_waiting`) stay. Fairness between
documents and a visible queue position are E7.1.**

**Notes.** Owner, 2026-12-07 (#710, Q12, Q13). Found while preparing S7: a question cancelled in a document process
did not stop the main process's `answer_ai`, so the model generated on for nobody until it finished or ran out of
time, holding up every other document. In one process the cancel did stop it (`ModelRunner.answer`). Refusing fast is
what D1889 asked for until E7.1.
