---
id: D1439
title: "The proposal slice of E1.18: composes' Suggestion is a Proposal, the ai's mode is propose, and the restore and what-if mechanisms keep names of their own"
status: current
applies-to: all
date: 2026-11-30
round: "The remaining renames of E1.18 (branch e1-18-remaining-names)"
supersedes: []
superseded-by: []
---

# D1439 · The proposal slice of E1.18

D1430 names the code's `Proposal` for composes' `Suggestion`; D1433 asks that the full list of renames beyond D1430 is
shown to the owner and agreed before each slice. This is that list. Names only, no change of behaviour, with the one
exception under "Assumptions". Stored names change outright, without upcasters (D1430, E1.16).

**Decided by the owner on 2026-11-30**, the table agreed as a whole (the seven defaults of the proposal, except the scope): the three proposal
mechanisms get three names (1); the wire says propose (2); the web follows (3); the German is unchanged, "Vorschlag" and
"vorschlagen" already fit (4); a tracked change in Word or LibreOffice stays "tracked change" (5); branch and ids as
below (7). **The scope is the proposal only (6):** tag → keyword and "line" → branch in the history messages are left for
a later round of E1.18. **Remarks stay inside `Proposal`** (D1430). **`claudia_ai.agent` keeps its name.**

**The rule of the words.** `suggestion` → `proposal`, `suggest` → `propose`, `suggests` → `proposes`, `suggested` →
`proposed`, `suggesting` → `proposing`, `SUGGEST` → `PROPOSE`, in the capitalisation they were written in. The rule is
applied only where the word names the notion (the table below); the other uses of the English word stay (last table).

## 1. Three mechanisms, three names

| Mechanism | Today | After |
|---|---|---|
| Composes: changes the ai offers in the text, accepted or rejected by a person | `claudia_composes.Suggestion` | `Proposal` |
| Server: going back to a checkpoint or step, or switching branch, which owners and editors must agree to | `claudia_server.restore.Proposal` | `RestoreProposal` (the web's type already has this name) |
| Core: a private what-if kept as plain data | `claudia_core.what_if.Proposal`, its error `ProposalOutdated` | `WhatIfProposal` (D1430), `WhatIfProposalOutdated` |

`Document.apply_proposal` and `Document.footprint(proposal)` keep their names; they take a `WhatIfProposal`. The
owner-transfer mechanism (`propose_owner`, `propose_owner_transfer`) already says what it is and does not change.

## 2. Composes (`claudia-composes`, `claudia-composes-io`)

| Before | After |
|---|---|
| `Suggestion`, `TextModel.suggestions`, `suggestion_data`, `_suggestion_from_data`, `put_suggestion`, `add_suggestion`, `move_suggestions`, `visible_suggestions`, `fresh_suggestion_id`, `suggestion_id`, `MAX_SUGGESTIONS` | `Proposal`, `proposals`, `proposal_data`, `_proposal_from_data`, `put_proposal`, `add_proposal`, `move_proposals`, `visible_proposals`, `fresh_proposal_id`, `proposal_id`, `MAX_PROPOSALS` |
| commands `ProposeSuggestion`, `AcceptSuggestion`, `ResolveSuggestion`; the field `suggested_by` (stored and in the data) | `Propose`, `AcceptProposal`, `ResolveProposal` (D1430); `proposed_by` |
| event `SuggestionsChanged`, its wire type `suggestions`, the state key `suggestions` | `ProposalsChanged`, `proposals`, `proposals` |
| composes-io: `_suggestions.py`, `track_suggestions` (the export option), the anchor kind `suggestion-anchor`, the lists of what a text-only file leaves unwritten | `_proposals.py`, `track_proposals`, `proposal-anchor`, and the same lists with `proposals` |
| the ai's skill file and help: "suggest mode", "suggestions" (`ai/skills.md`, `help/asking-ai-to-review.md`) | "propose mode", "proposals" |

## 3. Server

| Before | After |
|---|---|
| wire methods `suggest`, `suggest_words`, `suggestions`, `accept_suggestion`, `reject_suggestion` | `propose`, `propose_words`, `proposals`, `accept_proposal`, `reject_proposal` |
| `ai_mode` value `"suggest"`; `ai_mode.SUGGEST`, `AiMode = Literal["act", "suggest"]`, the default mode | `"propose"`, `PROPOSE`, `Literal["act", "propose"]`; the default stays what it was (D262), now `PROPOSE` |
| `apps.SUGGEST_METHODS`, `Ai(suggest_methods=…)`, `self.suggest_methods` | `PROPOSE_METHODS`, `propose_methods` |
| `SUGGEST_REFUSAL`, `SUGGEST_EXAMPLE`, `describe_suggestion`, `_open_suggestions`, `_suggest_words`, `_suggested` | `PROPOSE_REFUSAL`, `PROPOSE_EXAMPLE`, `describe_proposal`, `_open_proposals`, `_propose_words`, `_proposed` |
| the replay's and the audience's lists of methods that name `suggestions` | `proposals` |
| the stand-in's rule that answers with suggestions, its messages ("I made {n} suggestions…", "I found nothing to suggest.") | "proposals", "I found nothing to propose." |
| the model's prompts: "Propose a rewrite" recipe, "suggest mode" | "propose mode" |
| the ai's refusal in act-only apps: "…cannot prepare a proposal in this app yet…Switch to act mode" | the same text with "propose mode" |
| `protocol.py`, `restore.py`: "suggest going back…", "suggesting", "the person who suggested this" (docstrings, help and messages) | "propose going back…", "proposing", "the person who proposed this" |
| the event text `restore_proposed` in the protocol help ("a suggestion to restore…") | "a proposal to restore…" |

## 4. Web, clients, tests and specs

| Before | After |
|---|---|
| `SuggestionPopover.vue`, `SuggestionInfo`, `state.suggestions`, `openSuggestions`, `closeSuggestion`, `scrollToSuggestion`, `suggestionInUnits`, `selectSuggestion`, `getSuggestions`, `renderSuggestion` | `ProposalPopover.vue`, `ProposalInfo`, `state.proposals`, `openProposals`, `closeProposal`, `scrollToProposal`, `proposalInUnits`, `selectProposal`, `getProposals`, `renderProposal` |
| `suggestRestore`, `suggestRestoreStep`, `suggestSwitch` (the history panel's handlers, which call the session's `proposeRestore`, `proposeRestoreStep`, `proposeSwitch`) | `restoreHere`, `restoreStepHere`, `switchHere`: the session already owns the `propose…` names, so the panel's handlers say what the button does |
| the AI mode value `'suggest'`, `ai-mode.ts` | `'propose'` |
| `data-sug`, `data-testid` `open-suggestions`, `suggestions`, `suggestion`, `next-suggestion`, `b-suggestion-card`, the CSS class `suggest` on the history buttons | `data-proposal`, `open-proposals`, `proposals`, `proposal`, `next-proposal`, `b-proposal-card`, `propose` |
| the mocks' and tests' helpers and names: `test_suggestions.py`, `test_*suggestion*`, `suggestions` in `web/tests/support` and the 19 web tests that mention it | the same with `proposal` |
| the Gherkin steps and scenarios that say "suggest" mode or "Suggest first" (`tables.feature`, `ai-skills-and-persona.feature`, `claude-answers.feature`, `what-a-file-does-not-hold.feature`) and the step code that runs them | "propose" mode, "Propose first", "open proposals" |
| `web/e2e/composes.cjs`, `demo.cjs` | the same words |
| the docs: `docs/server.md` (the method list), the README line | the same words |
| the generated API snapshots (`tests/api/*.json`), the method-reads table (`method_reads.json`) | regenerated |

**Fixtures and the Word and LibreOffice side.** `test-documents/docx/tracked-change-suggestion` and
`odt/tracked-change-suggestion` become `tracked-change-proposal` (the folder, `spec.py`, the catalogue's id and feature,
and the builders `build_tracked_change_suggestion`, `build_odt_tracked_change_suggestion`). The words of Word's and
LibreOffice's own markup stay as the formats write them; what claudia says about them is "tracked change" (5).

## 5. The strings a person reads

All in `po/de.po`, the pseudo-locale and the web catalogues; the German is unchanged because "Vorschlag" and
"vorschlagen" already fit, so each German text keeps its translation by hand, as in D1438.

| English before | English after |
|---|---|
| Suggest first (the AI mode switch) | Propose first |
| Suggest going back to the document as it was after this step | Propose going back to the document as it was after this step |
| Suggest going back to this checkpoint | Propose going back to this checkpoint |
| suggest switching here | propose switching here |
| {who} suggests going to {line}. | {who} proposes going to {line}. |
| The suggestion to go to {label} was declined. / …was withdrawn. | The proposal to go to {label} was declined. / …was withdrawn. |
| Suggestion; suggestion; suggestions (card and bar) | Proposal; proposal; proposals |
| Open the first suggestion | Open the first proposal |
| Open suggestions are not in the file | Open proposals are not in the file |
| Suggestions that no longer match their words | Proposals that no longer match their words |
| What silence at a suggestion's deadline means | What silence at a proposal's deadline means |
| Open a text, or start a new one. … the ai: it suggests, you decide. | … the ai: it proposes, you decide. |
| a remark suggests no change; dismiss it instead | a remark proposes no change; dismiss it instead |
| a suggestion stays inside its paragraph; remark on new paragraphs instead | a proposal stays inside its paragraph; remark on new paragraphs instead |
| only an open suggestion that proposes a change can be accepted | only an open proposal that proposes a change can be accepted |
| only the ai makes suggestions | only the ai makes proposals |
| the ai does not suggest restoring a checkpoint / a step / switching branches | the ai does not propose restoring a checkpoint / a step / switching branches |
| the text changed since this was suggested; look at it again | the text changed since this was proposed; look at it again |
| The text under it changed. It cannot be accepted any more. | unchanged (no word to change) |

The help article on asking the ai to review is rewritten sentence by sentence (it says "suggest" or "suggestion" in eight
lines); its German twin follows and its `source-hash` follows the English text.

## 6. What keeps the word "suggest"

These are the English word in its ordinary sense, not the notion:

- `suggested_id` and "suggested document id" of an import (`uploads.py`, `docs/server.md`, `ImportDialog.vue`): the id the
  server suggests for a file. `suggested` in the style deletion (`styles.py`, `DeleteStyleDialog.vue`): the plain style
  the dialog suggests.
- `suggestName` (pivots), `suggestedLicence` (fonts), the file name a page or a Save dialog suggests
  (`safe_download_name`, `suggested_filename` of Playwright, the Neutralino tests), "suggested from what the place
  already uses" for keywords.
- The stand-in's pattern of words a person may type to ask for a review (`suggest` among `review|check|proofread…`): it
  keeps `suggest` and gains `propose`, so both ways of asking work.
- `claudiaoffice-log/.obsidian` (the plugins are not ours), the history (decisions, changelogs, notes, stories,
  mockups, the file names of D63, D71, D262, D640, E7.7, E9.9) and `claudia_ai.agent`.

## 7. The guard

`tests/test_glossary_words.py` gets the word in two entries, committed red first, as for the references (D1438):

- everywhere that is not history, `suggestion` and `suggestions` (any case, any compound) name nothing; the allowed
  uses of section 6 are listed by phrase;
- in the files about composes' proposals, the ai's modes and the restore mechanism, any word that starts with
  `suggest` is refused; elsewhere only what only the notion says (`suggest mode`, `Suggest first`, `suggest_words`,
  `SUGGEST`, `suggest going`, `suggest switching`, `suggest restoring`).

## Assumptions (said in the patch)

- The stand-in's review pattern gains `propose` (the one change of behaviour: both words ask for a review).
- The stored `ai_mode` and the wire names change outright; a client older than the server is not supported (pre-release).
- An exception message's English wording may change freely (as in D1434); the German is unchanged.
- The backlog's stories keep their titles (E7.7 "ai act and suggest modes", E9.9 "ai edits as suggestions"); the
  story file of E1.18 gets a status line.
- D63 "AI edits are suggestions" and the other decisions keep their wording: history.
