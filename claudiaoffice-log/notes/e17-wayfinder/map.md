# Map: E17 Writing tools

Label: wayfinder:map
Epic: [[e17-writing-tools|E17 Writing tools]]
Charted: 2026-12-01 · branch `e17-wayfinder`

Tickets live in `issues/` next to this file, one file per ticket, with `Type:`, `Status:` (open / claimed /
resolved / out-of-scope) and `Blocked by:` lines at the top. A ticket is unblocked when every ticket it names is
resolved; the frontier is the open, unblocked tickets, first by number.

## Destination

E17 as a build-ready epic: its stories refined (scope, acceptance, the decisions they rest on), the shared writing-tool
architecture decided and in the decision log, the glossary terms approved, and the menu and UI placement agreed, so
each story can enter the normal per-story process (mocks, class diagram, Gherkin) with no open question about the
epic as a whole.

**Reached 2026-12-02:** every ticket resolved; the stories E17.1–E17.12 refined in
`Projects/claudia-office/_tasks/`, decisions D1840–D1851 in `decision-log/`, glossary section "Writing tools" plus
Language and Document-specific dictionary. Next is the per-story process (Gherkin, class diagram), starting with
E17.9, E17.2 and E17.6; the menu entries go into `notes/claudia-menus.xlsx` with E17.6, once the keys are checked.

## Notes

- Process: tickets are decisions, not build work. Grilling tickets call the grilling and domain-modeling skills;
  research tickets the research skill; prototype tickets the prototype skill. Glossary changes need the owner's
  approval (`claudiaoffice-log/glossary.md`); decisions go to `decision-log/` with an id from a reserved range.
- Infrastructure is shared by the three apps; every tool is built for composes first, and its UI is designed so
  computes (cell text) and creates (text boxes) can take it up later with the same menus.
- Languages: German and English for the destination; the design must take any further language, including one that
  writes words without spaces between them (Chinese was the owner's example; no research into Chinese itself).
- The tools run on the server that hosts the document. No call to an outside service while a person writes:
  dictionaries, classifiers and rule sets are fetched only when an administrator installs or updates them.
- No ai in this work, but every tool must be reachable through one server interface so the ai can use it later
  (the action catalog of E7.12).
- Licences matter: pick sources and libraries that fit Claudia's GPL-near licensing (chosen per component).
- BITV: marks must not rely on colour alone; say when a design diverges from the standard.

## Decisions so far

<!-- one line per resolved ticket: [title](issues/NN-slug.md): gist -->

- [Which sources and libraries we choose](issues/13-which-sources-and-libraries-we-choose.md): Hunspell packages (igerman98, SCOWL + our additions) read by spylls; OpenThesaurus and OEWN as WN-LMF; own pluggable detector (script, dictionary window, letter patterns, Viterbi) with a test bench; own HIX/Hemingway; wordfreq for rare words; own prose checks
- [Glasses made by power users](issues/12-annotators-made-by-power-users.md): Python glasses only, installed by the administrator from a server folder; a language is an installed package; installed glasses join View ▸ Writing with Ctrl+Alt+Shift+1…9; built-ins use the same interface
- [How glosses look in composes](issues/11-how-marks-look-in-composes.md): quiet marks, gloss on hover/focus/context menu; View ▸ Writing switches with F7 keys; Format ▸ Language; light and dark gloss palette; colours overridable in a server theme.css
- [Personal dictionary and "ignore"](issues/10-personal-dictionary-and-ignore.md): dismissals and ignores are private per person per document; a document-specific dictionary is shared in the document (with E9.27's hyphenations); a server word list from the administrator; the personal dictionary waits for the vault
- [Word language vs paragraph language](issues/09-word-language-vs-paragraph-language.md): Language is stated apart from Style for document, paragraph or words (most specific wins, "no language" = never checked); detection feeds only the glasses, with the stated languages as prior; docx/odt map run, paragraph and style languages onto it
- [The glasses contract](issues/08-the-annotator-contract.md): any text in, paragraph optional; words and languages first, then the glasses; nesting glosses with kind, note saying why, degree, alternatives; readability colours by degree and explains, no figures; re-read on pause, read once per revision
- [Who sees the glosses?](issues/07-who-sees-the-marks.md): glosses are never stored and only she sees them; each pair of glasses' on/off is kept per person per document like AI mode, all off at first; no document-wide setting
- [What do we call things?](issues/01-what-do-we-call-things.md): writing tools are Glasses (Brille; first named Reader) that leave Glosses (Randglosse) with Alternatives, private to the person; prose glasses instead of style checker; View ▸ Writing ▸ …

- [Word boundaries per language](issues/05-word-boundaries-per-language.md): Unicode word rules (UAX #29) plus an optional dictionary per language; a splitter takes text and language and returns typed segments; the repo has four unrelated word rules today
- [Language detection libraries](issues/02-language-detection-libraries.md): lingua-py (Apache-2.0, ~170 MB) is the one fit; every detector is weak on a single word, so neighbours and dictionaries must carry E17.2
- [Dictionary and thesaurus sources](issues/03-dictionary-and-thesaurus-sources.md): Hunspell dictionaries (igerman98, SCOWL) for spelling, Wiktionary for word forms and meanings; OpenThesaurus and Open English WordNet; kept as separate files their licences stay with the data
- [Language in imported and exported files](issues/06-language-in-imported-and-exported-files.md): both formats state a language per run, style and document, with a no-check flag; no custom dictionaries; Claudia keeps only a document language today and loses run-level marks on a .docx edit
- [Readability and style rule sources](issues/04-readability-and-style-rule-sources.md): neither HIX nor "Hemingway" is available as an open algorithm; public formulas (Flesch-DE, Wiener Sachtextformel, ARI) are simple counts; LanguageTool alone has a large German rule set, Vale the most data-like rule format
- [HIX as published](issues/14-hix-as-published.md): the structure is public (four formulas and five or six measures, each 0–10, two averages added to 0–20); the reference values and mapping are not, so an own implementation is HIX-like, not identical
- [Language data: maintenance, frequencies, rights](issues/15-language-data-sources-and-rights.md): igerman98 is frozen, so our additions file carries new German words; wordfreq (CC BY-SA, data to 2021) or our own Wikipedia counts for frequency; derived lists cost credits and share-alike, not permission

## Not yet specified

- The writing tools' UI in computes (cell text) and creates (text boxes).
- Install size: which language packages ship with the Docker image, the .deb, .pkg and Windows installers, and which
  an administrator fetches when installing or updating.
- A third language (what a language package holds is decided in Glasses made by power users).

## Out of scope

- The ai using the writing tools or acting as one (only kept possible).
- Grammar checking beyond style rules.
- Translation.
- Hyphenation: already E9.27.
- The vault: a person's own data across documents and servers (habits, preferences, the documents she opened). Its own
  effort; glasses keep their on/off per person per document until then (see Who sees the glosses?).
