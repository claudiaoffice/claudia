---
id: D1435
title: "The ai in the code: Ai, Account.for_ai and Account.ai, HostedDocument.ai, ai_for, --no-ai; Engine stays a code word"
status: current
applies-to: all
date: 2026-11-28
round: "The remaining renames of E1.18 (branch e1-18-remaining-names)"
supersedes: []
superseded-by: []
---

# D1435 · The ai in the code

> The names of the ai's parts in the server (`Account.ai`, `Hub(ai=)`, `ai_for`, `AdminContext.ai`, `--ai`) were refined
> the next day by [D1437](1437-current-all-the-parts-of-the-ai-say-what-they-are.md); the table below is what D1435 decided.

The glossary calls the one non-human user of a document the **ai** (_avoid_: assistant, bot, agent, AI user). D1430 had
one line for it (`assistant`, `Account.system` → `ai`); by the rule of D1433 the full list was shown to the owner and
agreed on 2026-11-28 (the two groups marked "owner's choice" were asked).

| Before | After |
|---|---|
| module `claudia_server.assistant`, class `Assistant` | `claudia_server.ai`, `Ai` |
| `Account.assistant()` | `Account.for_ai()` |
| `Account.system` (every use meant "this is the ai") | `Account.ai` |
| `HostedDocument.assistant`, `Hub(assistant=)` | `.ai`, `ai=` |
| `model_assistant_for`, `stand_in_assistant_for`, `routed_assistant_for` | `model_ai_for`, `stand_in_ai_for`, `routed_ai_for` |
| `admin_api.assistants_for` (a map from app to the maker of its ai) | `ai_for`; in `cli.py` the map is `ai_by_app` |
| `--no-assistant`; the example action id `assistant.ask` in `clients/contract/README.md` (the real id is `tools.ask`) | `--no-ai`; `ai.ask` |
| the `AiRuntime` that `cli.py` held in a local called `ai` | `runtime` (`AdminContext.ai` keeps its name: it is the ai's runtime) |
| tests: `test_server_assistant.py`, `…_the_assistant_…` | `test_server_ai.py`, `…_the_ai_…` |
| "AI user", "the AI assistant", "assistant" in docstrings, comments, help, docs, the desktop entries and the metainfo | "ai" |

**Kept.**

- The word `Engine` and its family (`AsyncEngine`, `ScriptedEngine`, `ModelEngine`, `TextEngine`,
  `EngineUnavailable`, `model_engine.py`) is a word of the code and stays out of the glossary (owner's choice,
  2026-11-28): an engine turns one question into steps, and `AiRouter` is an engine that chooses among AI providers, so
  an engine is not a provider. The glossary's "avoid: engine" is for what people say about the provider.
- `"role": "assistant"` in the messages sent to a language model, and the `|assistant:` that a chat template puts where
  the model's turn begins: that is the chat format's own name for its side, not ours. `tests/test_glossary_words.py` allows exactly these uses.
- `claudia_ai`, the package of the language model's side, and the changelogs, decisions, notes and stories (history).

**Guarded.** `tests/test_glossary_words.py` fails for any use of `assistant`, `Assistent` or `AI user` outside the
history and the allowed uses, in names, contents and translations. Each later slice of E1.18 adds its words to the
guard.

**Open, not changed here:** the module `claudia_ai.agent` (the prompt and the loop that lets the model act while it
thinks) uses "agent", which the glossary also lists as a word to avoid for the ai. It names a technical part, not the
user; the owner is asked whether it should be renamed.

**One line the model reads changed.** The identity line of the prompt said `You are "ai", an assistant working inside a
shared document…`; it says `You are "ai", working inside a shared document…`. That is the only change a model can
see; no document, wire message or setting changes.

**Stored names.** Nothing in a document file or on the wire carried `assistant`; the change is names in code, messages
and the command line only. Claudia is pre-release: the server's public API changes without a shim (0.47.0, **Breaking**
in its changelog).
