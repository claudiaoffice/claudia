---
id: D1852
title: "Language packages are read from one folder, built from a pinned lock, and use the server's hyphenation patterns; plain en means en-GB"
status: current
applies-to: all
date: 2026-12-06
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1852 · Language packages are read from one folder, built from a pinned lock, and use the server's hyphenation patterns; plain en means en-GB

**The server reads its language packages (D1846) from the folder given with `--languages DIR` (by default
`STATE_DIR/languages`), one subfolder per tag, at start; a change needs a restart for now. A package names the
hyphenation language it uses and the server takes those patterns from the ones it already hands to the clients
(D913); a package carries no copy. The packages are built by one command from `languages.lock.json`, which pins every
source by URL and SHA-256, as the hyphenation and font locks do. The English package has `en-GB` and `en-US`
dictionaries, and a text whose language is plain `en` is checked as `en-GB`. German is `de-DE` (1996 spelling) only
for now; `de-CH` and `de-AT` come later as data, with no new code.** Help ▸ About ▸ Data and licences is shown to
everyone in all three apps and lists the sources of the packages this server has; the list of libraries Claudia uses
goes into a page under `docs/`, made from the lock files by a script and checked by a test, and About links to it.

**Notes.** Answers to the review of `specs/server/language-packages.feature` (E17.9), given by the owner on
2026-12-06. Q6 of that review: E17.9 checks that a removed package's language is gone from the server's list and that
a question about it is answered "no language package", not an error; hiding the glasses by that list is E17.6's and
E17.3's. The `en-GB` dictionary is SCOWL's Oxford spelling (`en_GB-ize`: organize, colour, analyse), the owner's choice
of 2026-12-06. Which installers carry which packages is asked apart (Taiga, E17.9). Architecture:
`notes/e17-9-architecture.md`.

**Superseded in part, 2026-12-06, by D1855:** the server checks its packages at start and reads their dictionaries,
thesauri and frequencies the first time each is asked; its folder is `--languages`, else `$CLAUDIA_LANGUAGES_DIR` (set
by the installers, which bring the German and English packages), else `STATE_DIR/languages`.
