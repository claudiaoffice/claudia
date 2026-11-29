---
id: D1437
title: "The parts of the ai in the server say what they are: Account.is_ai, Hub.ai_factory, AdminContext.ai_runtime, --ai-model-dir"
status: current
applies-to: all
date: 2026-11-29
round: "The remaining renames of E1.18 (branch e1-18-remaining-names)"
supersedes: []
superseded-by: []
---

# D1437 · The parts of the ai say what they are

D1435 named the ai `ai` in the code. Six different things then carried the attribute name `ai`: a flag, the participant, its
maker, the runtime behind it, the saved settings and a command-line option. The owner chose (2026-11-29) that a name
says what kind of thing it is, so only the thing that *is* the ai keeps the bare word.

| Before (D1435) | After | Kind of thing |
|---|---|---|
| `Account.ai` | `Account.is_ai` | a yes/no: this is the ai's own account |
| `HostedDocument.ai` | **kept** | the ai itself, the participant of one document |
| `Hub.ai`, `Hub(ai=)` | `Hub.ai_factory`, `Hub(ai_factory=)` | the maker of an ai for each document |
| `admin_api.ai_for` | `ai_factories_for` | a map from app to such a maker |
| `ai_by_app` (in `cli.py`) | `ai_factory_by_app` | the same map |
| `AdminContext.ai` and the local `runtime` in `cli.py` | `AdminContext.ai_runtime`, `ai_runtime` | what loads and runs the models |
| `--ai MODEL_DIR` (`args.ai`) | `--ai-model-dir MODEL_DIR` (`args.ai_model_dir`) | a folder; it now sits with `--ai-device`, `--ai-max-tokens` and `--ai-timeout` |

**Kept: `ServerSettings.ai`** (the owner agreed with the objection). Its siblings in the same dataclass are named by
topic, not by type (`typeset`, `render`, `security`), and the container already says "settings". The key `"ai"` in the
settings file and in the admin view (the web page `AdminAi.vue` reads it) stays whatever the attribute is called, so no
saved setting needs a migration. If the owner later wants the type in every name (`ai_settings`, `typeset_settings`, …)
that is one decision for the whole family.

**`--ai` is refused.** With `--ai-model-dir` next to `--ai-device`, argparse reads a bare `--ai` as an ambiguous
abbreviation and stops with an error, so an operator's old script fails at start, loudly, and not by quietly doing
something else. The server's changelog says so (0.47.0, **Breaking**; the version was not released yet, so the entry
of D1435 is extended and no new version is made).

**Not changed: the launcher's `./start.sh --ai`.** It is a switch of the launcher (with or without a folder; without
one it looks in `ai-models/`), not the server's option, and it forwards the folder as `--ai-model-dir`. It has no
`--ai-model-dir` of its own because the launcher is the place where people type the short form.

**Code words, not glossary words.** `ai_factory` and `ai_runtime` name parts of the server's code, so they are not
entered in the glossary; the glossary's word for the user is still just **ai**.

**Guarded.** `packages/claudia-server/tests/test_server_ai_names.py` fails for a return of the old names: an account
without `is_ai`, a hub without `ai_factory`, an `AdminContext` without `ai_runtime`, no `ai_factories_for`, no
`--ai-model-dir`, a `--ai` that is accepted, and a `ServerSettings` that lost its group `ai`.
