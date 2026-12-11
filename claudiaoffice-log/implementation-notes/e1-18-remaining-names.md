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

## References in the chat (D1438), 2026-11-29

- **Test first.** The guard was committed red (`45e34e2`). It is path-scoped because "tag" has many right uses (see
  D1438): the 17 files that are only about references refuse any word that starts with "tag"; elsewhere a phrase and
  identifier list refuses only what says the notion. The first draft of the global guard missed "write a tag for it" in
  the translation catalogues, which have no "chat" next to it; that phrase is in the list now.
- **Order of the rename.** web code and its tests and e2e scripts (`4e2791a`), live specs with their step code, the
  Python comments and menu texts with the catalogues. The specs are bound to the step code by their exact text
  (`tests/e2e/specs/test_names.py`), so both changed in one commit.
- **A collision found by ruff, not by a test.** The step helper that types "See #name" was `tag_in_chat`; the helper
  that uses the menu key was `reference_in_chat` already. The first is now `reference_from_list` (it picks from the `#`
  list), the second keeps its name.
- **Mechanical text replacement made bad English** in a few places ("writes a reference for it", "the message references
  the paragraph"): read through and fixed by hand in the specs, the step code and the e2e script.
- **Catalogues.** `extract_i18n.py` needs the package sources on `PYTHONPATH` (`claudia_computes` is imported); a changed
  English text loses its German in `update_po.py`, so the five German texts were put back by hand. `po_to_json.py` and
  `compile_mo.py` take the file and the locale. Both `.mo` files and the neutralino menus are checked and current.
- **Workbook.** The two cells were changed inside `xl/worksheets/sheet4.xml` and the file rezipped with the same entries
  in the same order; `openpyxl` reads both cells back.
- **Updated:** the code names in `implementation-notes/dock-names.md` (they point at live code).
- **Left as history:** `notes/e9-composes-outline-references-toc.md` ("chat tag"), decision log entries and mockups (`dock-05-reference-tag-jump.svg`, file name included), the
  backlog's story "E5.20 tags in the chat" and its file name, the changelog entries before this one.

**Assumptions** (said in the patch): the stored text of a chat message is unchanged, so `[#name](thing:id)` still
reads as before; the German word is "Verweis" (already used for it); the names `ChatReference…` are not entered in the
glossary because they are code words.

## The proposal (D1439), 2026-11-30

- **The owner's answers.** The full table agreed as a whole (D1439); the scope is the proposal only (tag → keyword and
  "line" → branch in the history messages wait for a later round); remarks stay inside `Proposal` (D1430);
  `claudia_ai.agent` keeps its name; branch `e1-18-remaining-names` again, which had been merged into `main` and was
  started anew from it.
- **Three mechanisms, three names.** Before composes' `Suggestion` could be `Proposal`, the two classes that already
  had the name moved aside: the what-if's became `WhatIfProposal` (with `WhatIfProposalOutdated`; its wire code
  `proposal_outdated` stays), the restore's `RestoreProposal`, the name the web's type already had. The web's history
  panel called the session's `proposeRestore`, `proposeRestoreStep` and `proposeSwitch` through handlers named
  `suggest…`; those are `restoreHere`, `restoreStepHere` and `switchHere`, since the session owns the `propose…` names.
- **Test first.** The guard was committed red (`f350046`): 511 uses in the files about proposals, 1,058 elsewhere, and
  the three scoped files not there yet. Two entries, as for the references (D1438): in the files that are only about
  proposals any word that starts with "suggest"; everywhere else "suggestion" in any form and what only the notion
  says of "suggest" (`suggest mode`, `Suggest first`, `suggest going/switching/restoring`, a quoted `'suggest'`,
  `suggest_words`, `SUGGEST…`).
- **How the rename was done.** A script (`ProposeSuggestion` → `Propose` first, then the six forms of the word in the
  capitalisation found: suggest, suggests, suggested, suggesting, suggestion, suggestions) over the live tracked files,
  leaving out the history, the files where "suggest" is only the English word, and every line that names a suggested
  id, name, licence or file name. By hand: the stand-in's review words (`suggest` stays and `propose` joins it), the
  text editor's `sug` (the mark's field, its CSS class and `data-sug`: `proposal`, `data-proposal`), the bottom bar's
  `.sugs`, and the proposal card's `data-suggestion`, which nothing read: `data-proposal-card`, so that a card and a
  mark in the text are not found by one selector. One sentence of the help read "in propose mode it proposes the same
  changes as proposals" and says "offers" now.
- **The word in its ordinary sense** was reworded where the global guard would read it as the notion: the keywords a
  place offers while one types (`OpenDialog.vue`, `DetailsFields.vue`: "to offer while typing") and the spike's
  spelling check ("offer corrections"). The other uses stay (D1439 §6) and the guard does not read them.
- **Catalogues.** `extract_i18n.py` (with the package sources on `PYTHONPATH`), then `update_po.py`: the German texts
  were kept, because the script had changed the `msgid`s of `de.po` too, so every one still matched (one untranslated
  string before and after). Then the pseudo-locale, the web catalogues and both `.mo` files (the GTK client's and the
  server's). The German help article's `source-hash` follows the English text.
- **Generated:** the API snapshots and the protocol description of the web tests' fake server.
- **Updated as live:** the four Gherkin specs and their step code, the e2e scripts, the mockup generator's texts in
  `penpot/` (the words of the design), `scripts/start.py`'s description of composes.
- **Left as history:** decisions (D63, D71, D262, D640 and their file names), the stories E7.7 and E9.9 and their
  file names, the mockup `notes/mockups/ai-suggest-mode.svg`, the changelog entries before this one, the
  `.obsidian` plugins.

**Assumptions** (said in the patch): the stand-in's review pattern gains `propose` (the one change of behaviour); a
browser that stored `"suggest"` as its AI mode reads it as no choice, which is *propose* anyway (`readAiMode` takes
only `"act"`); the stored `ai_mode`, the state key and the wire names change outright (pre-release); an exception's
English wording may change freely; the server's entries go into a new `[Unreleased]` section, and the core, composes
and composes-io entries into theirs, without raising a version (as the other unreleased entries).

**Review of the proposal slice** (`/code-review`, both axes, 2026-11-30) found and fixed: the side panel's list of
things the `#` picker offers had been called `suggestions` (the English word: what matches what one types) and the
script made it `proposals`; it is `matching` now. The cause was the scoped guard, which read files that are also about
other things (the side panel, the text editor and workspace, both sessions, the server's ai and composes modules): it
reads only the files that are about nothing but proposals now, and the others are read by the guard of the phrases.
Reworded: the text model's docstring ("proposals are proposals…"), the document lens' docstring, and the author line
of a stretch that came through a proposal ("from a proposal by {via}", the German unchanged). Not in the table but
following "the wire says propose": `propose` and `propose_words` answer `{"proposal": …}`. Three rows of the table
(`selectSuggestion`, `getSuggestions`, `renderSuggestion`) named things that did not exist; `b-suggestion-card` was a
screenshot's file name. The guard of the phrases needs no list of allowed uses (D1439 §7 foresaw one): none of the
kept uses of §6 says "suggestion" or one of the phrases, and a test shows it. Not changed: the bottom bar's plural
by `=== 1` (coding standards: "use … plural forms"; older than this slice, reported as a bug below), the one-letter `(s) =>` of the proposal filters.

**After the merge (2026-11-30):** the web's base session had `state.proposal` (the one open restore proposal) next
to the text session's `state.proposals`; the owner chose `state.restoreProposal` (D1440, test first: the session test's
four expectations, red at the first commit). The welcome's wire key `proposal` is unchanged. The plural found in the
review is CODE-114, logged by the owner's choice; it is wider than the bottom bar (about 35 places, size 2).
