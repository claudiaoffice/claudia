---
id: D1436
title: "How the ai is written: lowercase ai for the user, AI in AI mode and AI provider, die KI in German"
status: current
applies-to: all
date: 2026-11-28
round: "The remaining renames of E1.18 (branch e1-18-remaining-names)"
supersedes: []
superseded-by: []
---

# D1436 · How the ai is written

The glossary spells the user **ai** and two of its terms **AI mode** and **AI provider**. The interface mixed "the AI",
"AI…", "Ask ai" and, in German, "die KI", "der Assistent" and "KI-Assistent". The owner decided, on 2026-11-28:

- **English.** The user is written in lowercase, as a name is: "the ai", "Ask ai", "@ai". "AI mode" and "AI provider"
  are written as the glossary writes them, and the Preferences entry stays "AI…" (it is about the technology, not the
  user).
- **German.** "die KI" in running text, "KI" in compounds ("KI fragen…", "KI-Anbieter", "KI-Modus"); never
  "Assistent", never "KI-Benutzer". The user's name stays `@ai`.
- **The strings of ai and proposal are reworded together.** The code is renamed in two slices, ai first (D1435), but
  each string, help text and translation is changed once for both words, so that no msgid is reworded and translated
  twice. The proposal and keyword wording is shown to the owner before it is applied.

The spelling holds for comments, docstrings and docs as well, so that one file does not say "the AI" and "the ai".
Messages are reworded by hand and not by a rule: a sentence that began "The assistant" now begins "The ai", and the
German gender follows (die KI … sie).
