# Review of `language-packages.feature` (draft of 2026-12-06)

Story E17.9, decision D1846, architecture note `notes/e17-9-architecture.md`. How to answer: "ok" accepts my proposal;
anything else replaces it. When all are answered I move the answers into the feature file (and the decision log),
remove `@draft` and delete this file.

| File | Scenarios | `@core` | `@extended` | `@needs-decision` |
|---|---|---|---|---|
| `server/language-packages.feature` | 17 | 8 | 9 | 0 |

No step code exists yet and the file is `@draft`, so `tests/test_specs_are_bound.py` ignores it. Nothing in it was run.

## A. Questions about behaviour (proposal first)

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 1 | Where does the server find its packages? | Like the hyphenation patterns: a folder given with `--languages DIR`, by default `STATE_DIR/languages`, one subfolder per package named by its tag (`de`, `en`). Read at start; a change needs a restart for now. | |
| 2 | The hyphenation patterns are "shared with the layout". Does a package copy them? | No. A package names the hyphenation language it uses (`de` → `hyph-de-1996`), and the server takes the patterns it already has (D913). One copy, so layout and syllable counts never disagree. | |
| 3 | Where does the build get its sources? | A lock file `languages.lock.json` pins every source by URL and SHA-256, as `hyphenation.lock.json` and the font locks do. `python -m claudia_server.languages build DIR` fetches, checks and builds. The tests run it on a folder of small pinned copies, without network. | |
| 4 | Which English? | One English package with `en-GB` and `en-US` dictionaries (SCOWL builds both), one thesaurus and one frequency list. A plain `en` document is checked with `en-GB` *(or `en-US`? your call)*. | |
| 5 | German spelling variants (Swiss "ss" for "ß", Austrian words)? | Only `de-DE` (1996 spelling) now; `de-CH` and `de-AT` are later packages or dictionaries in the same package, no new code. Not a scenario. | |
| 6 | "Removing a package hides glasses for that language" (acceptance). Glasses exist only from E17.3 on. | E17.9 checks what the server says: the language is gone from its list, and a question about it is answered "no language package", not an error. E17.6/E17.3 then hide the glasses by that list. | |
| 7 | Who sees "Data and licences"? | Everyone, in Help ▸ About of all three apps, as a section that opens; sources of the packages this server has, plus a link to the published list of libraries. | |
| 8 | The published list of libraries: where? | A page `docs/third-party.md`, generated from `uv.lock` and `package-lock.json` by a script and checked by a test so it cannot go stale; About links to it on GitHub. | |
| 9 | The example words (Klimaticket, alright, colour/color, Auto/Wagen, car/automobile). | They show the behaviour; the step code checks them against the real pinned data and I change a word if the data says otherwise, without asking again. | |

## B. What I assumed (please correct)

1. spylls reads the merged dictionary on start; if loading German takes too long the build writes the merged
   dictionary once and the server loads that (an implementation choice, no scenario).
2. The word lists from Wiktionary (conjunctions, relative pronouns, participles, auxiliaries) are made once by a script
   and kept in the repo as data with their notice, not fetched at every build; the hand-written ones (fillers,
   verb-noun phrases) start small and grow with E17.5.
3. Which installers carry which packages is asked separately (Taiga task "Which language packages ship with which
   installer"); these scenarios only need a server that has them.
