# Implementation notes: the remaining renames of E1.18

Branch `e1-18-remaining-names`, decisions from D1434 (range D1430–D1449). The owner's order, 2026-11-22: the parts of
a document, then a deep dive into chart and diagram, then ai, then proposal. This file keeps what the code does not say.
The earlier slices are in `architecture-improvements.md`.

## The parts of a document (D1434), 2026-11-22

- **Two meanings of `domain` were found.** One holds a part (typed `Domain`): it became `part`. The other is the name of
  a chain of blocks (`str`), which is a part's value, `"audit"` or `"private/<id>"`; calling it a part would call the
  exit record and private notes parts, which the glossary does not. The owner chose `stream`, the word `_STREAMS` and
  `_STREAM_BYTE` already used. Before the general rename, the `domain` locals of `blocks._aad`, `_private_entries`,
  `read_private`, `_load_chains`, `_extend` and `_sealed_chain` were renamed by position in the syntax tree (so no
  string and no attribute could be hit), and `Place.domain` by hand; then every remaining word `domain` was a part.
- **No name collided.** A syntax-tree check found no function that already had a `part` or `parts` beside its `domain`
  or `domains`.
- **Prose about the private domain was written sentence by sentence**, not by a rule, because "private notes" takes the
  verb in the plural ("the private notes do not open"). The exception messages change wording; none is translated or
  shown in the UI.
- `audit.PARTS` is `tuple(part.value for part in Part)`; `audit.py` now imports `slots` (no cycle: `slots` imports only
  `crypto`).
- `claudia_core.messages`' table column "key domain" is "part".
- **Left as history:** the changelog entries before this one, `notes/e2-document-sec-architecture.md` (a record of
  slices A to C, which also still names `container.py`), and the stories E2.4 "Key domains and visibility", E1.6, E2.2,
  E2.9 and E16.8, whose wording is the owner's.

**Assumptions** (said in the patch): an exception's English wording may change freely (no test, client or translation
reads it); the backlog's story titles are not renamed by this slice.

## CI of `main` after the merge of `architecture-improvements` (PROC-45)

The job "Linux client (Python 3.12, GTK 4)" was red: the GTK client's end-to-end test asked the page for
`[data-block]`, which the paragraph slice had renamed. Fixed on `main` (`31fe94a9`). The agent's environment now has
GTK 4, libadwaita and WebKitGTK from the distribution, as in CI, so the GTK client's tests run before delivery:
`cd clients/linux && xvfb-run -a /usr/bin/python3.12 -m pytest` (the distribution's `python3-gi` is built for 3.12,
and the web frontend must be built first: `cd web && npm run build`).

## The ai (D1435, D1436), 2026-11-28

- **The owner's four answers.** `Engine` stays a code word; the ai is "ai" in English running text and "die KI" in German;
  the strings of ai and proposal are reworded once, together (D1436); the branch is `e1-18-remaining-names` again, ids
  D1435 to D1449.
- **Test first.** `tests/test_glossary_words.py` was committed red (567 uses of "assistant" in the tracked files) and
  went green with the rename. It reads every tracked text file that is not history, by content and by file name, and
  allows only the language-model chat format's own `"role": "assistant"` (and the role lists and pairs that name it).
  The next slices add their words to `GUARDED`.
- **How the rename was done.** Python names by the sweep of the compound identifiers and the plain word, then by hand
  where the plain word cannot be right: the plural (`assistants` was a map from app to the maker of its ai: `ai_by_app`),
  the `AiRuntime` that `cli.py` kept in a local called `ai`, and `Account.system` (checked use by use: every one meant
  "is the ai"). The sweep also changed the model role in four places (docstring and three assertions); the tests found
  one, a look at the diff the rest, and they are back.
- **Strings.** The 17 translated strings that named the assistant were found by comparing the old and the new template;
  the German twins are reworded by hand (`po/de.po`), the pseudo-locale, the web catalogues and both `.mo` files are
  regenerated. The German help article is rewritten for "die KI" (it spoke of "der KI-Benutzer … er") and its
  `source-hash` follows the English text.
- **"AI user".** The glossary lists it too under _avoid_; about twenty places said it (README, docs, help, docstrings,
  help of the command line) and say "ai" now.
- **Found, not changed.** `claudia_ai.agent` (the prompt and the loop that lets the model act): the glossary also lists
  "agent" as a word to avoid for the ai. Asked of the owner. The menu workbook's diagnosis rows about "Ask the
  Assistant…" are history: the menus already say "Ask ai".

**Assumptions** (said in the patch): the desktop entries, the metainfo and the .deb description now read "…with an ai
that runs on your own computer" (the lowercase spelling of D1436 applied to the marketing text as well); an exception
message's English wording may change freely (as in D1434); the German of the desktop entries is not translated and is
unchanged.

**Review of the ai slice** (`/code-review`, both axes, 2026-11-28) found and fixed: the chat template's `|assistant:`
marker, which the first sweep and the narrow guard had pushed into `|ai:`; holes in the guard (the live Gherkin specs
were skipped as history, "KI-Benutzer" was not caught, the allowed uses were fitted to single lines); the model's identity
line ("an ai working…"); "the AI" for the user in comments, docs and one UI string (`When I ask the ai, …`); two German
pronouns that read as the polite "Sie"; two trailing comments the formatter had moved; and a test local `ai` that was an
`Account`. **Not changed in that slice, decided on 2026-11-29 in D1437:** `Account.ai` against `is_ai`; `ai_for` returns a map by app
(`ai_by_app_for` would say so); six different things are now called `ai` in the server (`Account.ai`, `HostedDocument.ai`,
`Hub.ai`, `AdminContext.ai`, `settings.ai`, `args.ai`, the last one the model folder of `--ai`).

## The parts of the ai say what they are (D1437, 2026-11-29)

The owner asked which six things were called `ai`, and chose names that say what kind of thing each is: `Account.is_ai`
(a yes/no), `Hub.ai_factory` (with `ai_factories_for` and `ai_factory_by_app`), `AdminContext.ai_runtime` (and the local
`ai_runtime` in `cli.py`), `--ai-model-dir` (`args.ai_model_dir`). `HostedDocument.ai` is the ai and keeps the word.
`ServerSettings.ai` keeps its name too: its siblings are `typeset`, `render` and `security`, and the settings file's
key `"ai"` is stored data. The server's changelog entry of 0.47.0 (not released) was extended; the API snapshot was
regenerated.

**Work.** A test first (`packages/claudia-server/tests/test_server_ai_names.py`, red by import error), then the
rename by script over `packages/`, `tests/` and `scripts/` and by hand where a name also meant something else
(`hosted.ai` against `account.ai`; `ai=` of `Hub`, `AdminContext` and `ServerSettings`, of which only the first two
changed), then README, Dockerfile, the container entrypoint, `docs/server.md`, `pyproject.toml` and the module
docstrings.

**Assumptions** (said in the patch): the launcher's `./start.sh --ai` keeps its form and passes `--ai-model-dir` on;
the message the ai gives when the server has no model (`NO_MODEL`) names `--ai-model-dir` for the server and `--ai` for
the launcher; a bare `--ai` on the server is refused by argparse as ambiguous and gets no alias; the history (decision
log, changelogs, older notes) keeps the old names.

**Still open for the owner:** `claudia_ai.agent` (rename or leave), and the proposal slice.
