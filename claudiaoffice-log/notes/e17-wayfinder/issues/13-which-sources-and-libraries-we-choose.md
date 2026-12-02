# Which sources and libraries we choose

Type: grilling
Status: resolved
Blocked by: 02, 03, 04
Map: [E17 Writing tools](../map.md)

## Question

Given the research, which language detector, dictionaries, thesauri, readability formulas and style rule sets does
Claudia use for German and English, under licences that fit, and what do their licences oblige us to show (credits,
About dialog, share-alike for derived word lists)? Which are fetched at install time rather than shipped?

## Comments

**Owner, 2026-12-01** (stance given ahead of this ticket's grilling; to be confirmed there):

- Language detection: Claudia builds its own simple detector, a dictionary-based statistical classifier (e.g.
  nearest neighbours or another distance measure over word and character statistics), not lingua-py and its 170 MB.
- Readability: Claudia implements the formulas itself (HIX for German, the Hemingway-style checks for English) and
  tweaks them if people complain. The owner holds that HIX is described publicly (a doctoral thesis around 2007) and
  that the company selling the professional tool claims rights on other things; algorithms as such are not seen as
  copyrighted, only code and word lists, so Claudia writes its own. See [HIX as published](14-hix-as-published.md).

**Owner, 2026-12-02 (grilling in progress, not yet the answer):**
- Spelling: a language package holds a Hunspell-format dictionary (base igerman98 / SCOWL, plus Claudia's additions
  file and a forbidden list, merged on load); code sees only a dictionary interface (right? alternatives? forms?).
- A later E17 story: an update pipeline at package-build time (corpus frequencies → words missing from the base →
  confirmed in Wiktionary → additions file); the first build ships the bases plus a hand-editable additions file.
- Thesaurus: package format WN-LMF synsets; OpenThesaurus (taken under LGPL) converted at package-build time (about a
  day's work); Open English WordNet as published; OdeNet-style automatic linking later (fog).
- Readability: Claudia's own, tweaked versions of the Hemingway re-engineering and of the HIX.
- Help ▸ About gets a "Data and licences" section; a list of the libraries Claudia uses is published as well.
- Prose glasses (algorithm): readability judges how hard, prose judges style choices, never both on one property;
  first checks: Vorgangspassiv / be-passive (not Zustandspassiv), noun style (verb-noun phrase list and -ung/-heit/-keit/
  -tion density), filler and hedge words, repetition within ~2 sentences; each instance a light mark, a paragraph
  gloss when dense; alternatives only where mechanical (phrase → verb, filler → remove), none for passive or
  repetition; skips Quote, Code, Citation, Bibliography purposes, headings only for fillers; word knowledge from
  package lists derived from Wiktionary plus hand-written lists that are Claudia's own, under its licence.
- Research asked for: Language data: maintenance, frequencies, rights.

## Answer

Resolved with the owner on 2026-12-02 (the interim notes above are part of it).

- **Spelling:** Hunspell-format dictionaries in each language package: igerman98 (German, GPL; frozen upstream, so
  Claudia's additions file carries newer words) and SCOWL (English, MIT-like), plus Claudia's additions and a forbidden
  list, merged on load, behind a dictionary interface. Read first with spylls (pure Python); a misspelling is marked by
  lookup at once, its alternatives worked out when she opens the gloss; a native reader can replace spylls behind the
  same interface if measurements miss the targets.
- **Thesaurus:** WN-LMF synsets as package format; OpenThesaurus (LGPL option) converted at package-build time; Open
  English WordNet (CC BY 4.0) as published; OdeNet-style linking later.
- **Language detector:** Claudia's own and pluggable: one interface (words of a stretch plus stated languages in, a
  language and confidence per word out); the first detector weighs script (high weight, never a hard rule, so nobody
  marks English words by hand), dictionary hits for the word and its neighbours, and letter-pattern scores learnt from
  the dictionaries, then smooths over the sentence with a penalty for switching language (Viterbi). The administrator
  picks the detector in the server settings; a new one is a Python class installed from a folder; a test bench of
  mixed-language sentences scores every detector.
- **Readability:** Claudia's own tweaked versions of the Hemingway re-engineering (English) and the HIX (German);
  syllables from the layout's hyphenation patterns; sentences and subclauses from own rules and word lists.
- **Rare word:** wordfreq (CC BY-SA 4.0, credited, kept as its own file) in the first build; counts from Wikipedia come
  with the update pipeline. A word missing from the list that splits into known parts takes the rarity of its rarest
  part; its length counts separately.
- **Prose glasses:** see the interim notes (four checks, light marks plus dense-paragraph glosses, mechanical
  alternatives only, purposes respected, own word lists).
- **Credits:** Help ▸ About ▸ Data and licences, read from each package's notice files; a published list of the
  libraries Claudia uses.
- Lists that forbid commercial use (DeReWo, SUBTLEX-DE, Leipzig Wortschatz) are not shipped; see the comment below.
