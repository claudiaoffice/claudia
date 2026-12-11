# Dictionary and thesaurus sources

Type: research
Status: resolved
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

Which word lists, spelling dictionaries and thesauri can a self-hosted, GPL-near office suite ship or download
offline, for German and English? For each (Wiktionary dumps and extracts such as kaikki.org/wiktextract, Wordset,
Hunspell dictionaries as LibreOffice ships them, e.g. igerman98 / frami and SCOWL / en_US, OpenThesaurus, WordNet /
Open English WordNet, LibreOffice's MyThes thesauri): licence and what it demands of Claudia and of documents
(CC BY-SA share-alike, attribution), size, inflected forms and compounds (German), quality of suggestions, update
cadence, a ready Python reader (e.g. spylls, pyhunspell), and how a further language is added.

## Answer

Findings: branch `research/e17-03-dictionaries`, file
`claudiaoffice-log/notes/e17-wayfinder/research/03-dictionary-and-thesaurus-sources.md` (commit `788436a`; never
merged). Not legal advice.

- Spelling: Hunspell-format dictionaries are the only ready option that handles German compounds: igerman98 (GPL 2/3;
  no release since 2016) and SCOWL/ESDB for English (MIT-like notice). Wiktionary (kaikki.org extracts, weekly) and
  Wordset suit definitions, word forms and synonyms better than the core of a spell checker; this departs from
  E17.3's stated basis.
- Thesaurus: German OpenThesaurus (CC BY-SA 4.0 or LGPL 2.1, daily) or OdeNet (CC BY-SA 4.0); English Open English
  WordNet (CC BY 4.0, 2025), far newer than LibreOffice's WordNet 2.0 thesaurus.
- Python readers: spylls (pure Python, slow suggestions of 0.05–0.5 s, unchanged since 2022, licence stated two ways);
  native bindings are old or stop at Python 3.9.
- Licences bind whoever distributes the files. Kept as separate unchanged files with their notices, the duties stay
  with the data; a download at install time plausibly leaves Claudia only with showing licence and attribution. Single
  words are not copyrightable (Wiktionary's own page), so words that land in documents carry no licence.
- Open: Wordset's licence name, German Wiktionary's terms, German full-form lists, sizes and German compound quality
  in spylls (a small prototype would tell).
