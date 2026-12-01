# Research 03: dictionary and thesaurus sources

Ticket: [03 Dictionary and thesaurus sources](../issues/03-dictionary-and-thesaurus-sources.md) · Map: [E17](../map.md)
Researched 2026-12-01 from primary sources (licence files, project pages, distribution copyright files). Every
source is linked; numbers are as the pages showed them on that day.

This is a reading of licence texts for planning, **not legal advice**. Licence choices should be confirmed in the
licence review before release.

## Comparison

| Source | Kind | Languages | Licence | Size (download) | German forms / compounds | Updates | Python reader |
|---|---|---|---|---|---|---|---|
| Hunspell engine | spell engine (C++) | any, via .aff/.dic | MPL 1.1 / GPL 2 / LGPL 2.1, pick one [H1] | n/a | compounds supported [H2] | v1.7.6 is the newest release [H3] | `hunspell` (LGPL 3, needs libhunspell) [P1]; `cyhunspell` (MIT, bundles 1.7.0) [P2]; `spylls` (pure Python, MPL 2.0) [P3] |
| igerman98 (as `de_DE_frami` / hunspell-de) | spelling list + affix rules | de-DE, de-AT, de-CH | GPL 2 or 3, alternatively OASIS 0.1 for unmodified use [G1] | not stated on the pages read | affix rules generate inflections; compounding via Hunspell | upstream 20161207, no newer release seen [G2]; frami extension 2017.01.12 [G3] | any Hunspell reader |
| SCOWL / ESDB `en_US` etc. | spelling list + affix rules | en-US, -GB, -CA, -AU | MIT-like notice; affix file BSD-style [S1][S2] | sizes 35–95 word levels; default 60 [S1][S2] | n/a | dictionaries 2026.02.25; database active 2026 [S1][S2] | any Hunspell reader |
| OpenThesaurus | thesaurus (synsets) | de (and de-CH variant) | CC BY-SA 4.0 **or** LGPL 2.1, user's choice [O1] | .oxt 14.4 MB; text 1.6 MB zipped; SQL 6.4 MB [O1] | base forms only | builds dated the day before this research [O1] | MyThes .dat/.idx or plain text, simple to parse |
| LibreOffice English thesaurus `th_en_US_v2` | thesaurus (MyThes) | en | WordNet licence (notice-keeping) [L1][W1] | not stated | n/a | built from WordNet 2.0 [M1]; old | MyThes format |
| Open English WordNet | wordnet (synsets, relations, glosses) | en | CC BY 4.0 [E1] | ~9–11 MB per format [E1] | lemmas only | yearly; 2025 edition of 2025-12-31 [E1] | `wn` package reads WN-LMF (not checked here) |
| OdeNet | wordnet | de | CC BY-SA 4.0 (data), MIT (code) [D1] | not stated | lemmas only | partly hand-checked, auto-compiled [D1] | WN-LMF XML, `wn` |
| Wiktionary via kaikki.org / wiktextract | full dictionary: senses, forms, synonyms | many; en and de editions | Wiktionary text: CC BY-SA 4.0 + GFDL [K1]; kaikki states no own licence [K2]; extractor MIT [K3] | de edition 298 MB gz (2.9 GB raw) [K4]; German from en edition 1.0 GB [K5] | rich inflection tables (e.g. genitive forms) [K6] | at least weekly [K2] | JSONL; any JSON reader |
| Wordset | English dictionary (defs, synonyms) | en | LICENSE file present, name not confirmed (see uncertainties) [WS1] | not stated | n/a | project shut down after 2015–2017 [WS1] | JSON |

## Per-source notes

**Hunspell (engine).** The de-facto spell engine of LibreOffice; tri-licensed so any of MPL/GPL/LGPL can be
chosen [H1]. It handles complex compounds and names German explicitly [H2]. Release v1.7.2 stopped accepting
typos as compounds of three or more words and prepared a mode that only accepts dictionary-based compounds [H4]:
German compound quality is an active topic, not solved. Python options: `hunspell` binding (LGPL 3+, last
release 0.5.5 in 2018, needs `libhunspell-dev`) [P1]; `cyhunspell` (MIT, 2.0.2 in Feb 2021, wheels only up to
CPython 3.9) [P2]; `spylls`, a pure-Python port under MPL 2.0 per its README (PyPI metadata says MIT), 0.1.7 in Jan 2022 [P3][P4]. spylls' author calls
speed "not stellar"; suggestions take about 0.05–0.5 s, lookups microseconds, en_US loads in ~1.2 s; it lacks
morphological analysis and a rare compound-pattern case [P5].

**igerman98 / frami (German spelling).** Björn Jacke's list; Debian ships Hunspell de_DE under "GPL version 2 or
3" or the OASIS 0.1 licence [G1]. The OASIS alternative only allows use with programs whose main save format is
OpenDocument and forbids changes [G1] — Claudia would rely on the GPL branch. Upstream's newest version is
20161207 [G2]. LibreOffice's "German (de-DE frami)" extension adds Franz Michael Baumann's words to igerman98,
bundles hyphenation and OpenThesaurus, and lists the package as LGPL; newest version 2017.01.12 [G3]. Licence per
part is not stated on that page, so the GPL of igerman98 is the safe reading.

**SCOWL / ESDB (English spelling).** The Hunspell en_* dictionaries come straight from SCOWL; you may use, copy,
modify, distribute and sell, provided the copyright and permission notice travels with all copies [S1]. The affix
file is BSD-style (keep notices, mark changes) [S1]. Default size 60; "large" (70) has more variants but is less
checked [S1]. SCOWL has become the English Speller Database (single text file + SQLite) and still builds Hunspell
dictionaries [S2]. Active in 2026 [S1][S2].

**OpenThesaurus (German thesaurus).** Daily-looking downloads (all dated 2026-11-30) [O1]. Dual licence: CC BY-SA
4.0 or LGPL 2.1 [O1][O2]. Condition stated by the site: redistributed data is marked as LGPL and openthesaurus.de
is credited with a link [O1][O2]. Over 280,000 synonyms [O3]. Arch packages the MyThes build as 56 MB installed,
version 20260701 [O4]. The site also links Daniel Naber's German full-form list (inflected forms with grammar) [O1];
its licence was not found (see uncertainties).

**LibreOffice English thesaurus.** LibreOffice's English pack contains `th_en_US_v2.dat` plus a
`WordNet_license.txt` [L1]. MyThes (engine, BSD without advertising clause) says its en_US data was extracted from
WordNet 2.0 and that newer WordNet data can be converted with Daniel Naber's tools [M1]. WordNet's licence permits
use, change and distribution for any purpose if the copyright notice and disclaimer stay on all copies, and forbids
using Princeton's name in publicity [W1].

**Open English WordNet.** Community fork of Princeton WordNet under CC BY 4.0 (attribution, no share-alike) [E1].
2025 edition in WNDB, WN-LMF XML, RDF and JSON, each about 9–11 MB; a "plus" edition adds proper nouns [E1]. Good
for an English thesaurus with senses; it gives lemmas, not inflected forms.

**OdeNet (German wordnet).** CC BY-SA 4.0; first built by combining OpenThesaurus with the Open Multilingual
WordNet; automatically compiled, manual checking started [D1]. An alternative to OpenThesaurus if sense structure
(hypernyms etc.) matters, at the cost of share-alike only (no LGPL option).

**Wiktionary via wiktextract / kaikki.org.** Wiktionary's own text is dual CC BY-SA 4.0 and GFDL; reuse means
attribution and share-alike (CC) or GFDL plus a link back [K1]. The same page says single words and alphabetical
lists are not copyrightable [K1]. kaikki.org states no licence of its own, asks academics to cite the wiktextract
paper and to link kaikki.org, and updates at least weekly [K2]. The extractor code is MIT; English is the most
complete edition, others "less complete"; extracted fields include forms and synonyms, though its README says not all inflection tables are parsed into
forms yet [K3]. A German-edition extract
exists (298 MB gzip, 2.9 GB raw) [K4]; German entries from the English edition cover 353,033 word forms in a 1.0 GB
file that is marked deprecated [K5]. Entries carry inflection data (e.g. *Kummer*: genitive *Kummers*) and
per-sense synonyms [K6]. This is raw material for a spelling list or thesaurus, not a ready spell checker: there is
no affix or compound logic and no suggestion engine.

**Wordset.** English JSON dictionary started from Princeton WordNet [WS2]; 177k meanings, definitions, synonyms,
examples; the public project shut down after 2015–2017 [WS1]. The licence name could not be read from the pages
fetched. It overlaps Open English WordNet, which is maintained.

## What this means for the decision

Facts and trade-offs only; the owner decides.

- **Spelling: Hunspell format is the only ready path with German compounds.** igerman98 + SCOWL in Hunspell format
  cover de and en; LibreOffice packages each language as the same .aff/.dic pair (as in its English pack [L1]), so
  "adding a language" is mostly dropping in two files plus their licence notes. Wiktionary has the words and forms but would need Claudia to build its own compound and
  suggestion logic. The stories E17.3/E17.4 name Wiktionary and Wordset as the basis; on the evidence here they fit
  better as enrichment (definitions, extra forms, synonyms) than as the spell checker's core.
- **Engine choice is a speed/packaging trade-off.** spylls: pure Python, MPL 2.0, no native build, but slow
  suggestions and stale since 2022 [P4][P5]. `hunspell`/`cyhunspell`: native speed, but old releases and Python
  wheels that stop at 3.9 [P1][P2] — Claudia's Python version must be checked against them. Hunspell itself can
  be used under GPL or LGPL [H1].
- **Licences and Claudia's code.** All candidates allow redistribution. CC BY-SA 4.0 adaptations may be released
  under GPLv3 (one-way compatibility) [C1]. Strongest obligations: igerman98 (GPL: offer the source of the list,
  which it is), CC BY-SA sources (attribution + share-alike on changed data), OpenThesaurus (mark as LGPL, link
  openthesaurus.de), WordNet/SCOWL (keep notices). Keeping each dataset as a separate, unmodified file with its own
  licence and notice keeps the obligations on the data, not on Claudia's code.
- **Shipping vs downloading at install.** Licences bind whoever *distributes*. If the installer or Docker image
  contains the files, Claudia's distributors carry the notice and source obligations; if the server fetches them
  from upstream at install, the administrator obtains them directly and Claudia's own duty is plausibly limited to
  showing licence and attribution (an About/Licences screen per dictionary). Either way an "about this dictionary" record (source,
  version, licence, URL) per installed file covers attribution. Changing a file (e.g. merging lists) creates an
  adaptation that keeps the share-alike licence.
- **Documents users write.** Single words are not copyrightable [K1]; a spell suggestion or a synonym picked into a
  text does not carry the dictionary's licence. A risk exists only if large parts of a source (e.g. Wiktionary
  definitions) are copied into a document, which these tools do not do.
- **Size.** Spelling and thesaurus files are in the tens of MB (OpenThesaurus .oxt 14 MB [O1], OEWN ~10 MB [E1]);
  Wiktionary extracts are hundreds of MB compressed [K4]. Wiktionary would weigh on install size and the
  install-time download.
- **Freshness.** SCOWL, OpenThesaurus, OEWN and kaikki update regularly; igerman98 has not had a release since
  2016 [G2], so new German words (and Swiss/Austrian additions) depend on Claudia's own word list or another source.
- **German thesaurus:** OpenThesaurus (big, fresh, LGPL option) vs OdeNet (wordnet structure, share-alike only).
  **English thesaurus:** OEWN (CC BY 4.0, fresh) vs LibreOffice's WordNet-2.0 file (old).

## Open uncertainties

- Wordset's licence name: the LICENSE file exists but its text was not readable through the tools used; one CRAN
  package bundling word lists says CC BY-SA 4.0 overall [WS3], which is not proof for Wordset.
- Whether the German Wiktionary uses exactly the same CC BY-SA 4.0 + GFDL terms as the English one (expected, not
  checked).
- Licence of Daniel Naber's German full-form list and of LanguageTool's `german-pos-dict` (useful for inflected
  forms); not stated on the pages read.
- Whether kaikki.org data adds any obligation beyond Wiktionary's (it states none [K2]).
- File sizes of `de_DE_frami` and `en_US` Hunspell files, and quality of suggestions measured on real German text:
  not measured here; a small prototype would answer both.
- Whether spylls handles all of igerman98's compound rules correctly; its docs do not mention German [P5].
- Whether `cyhunspell` or `hunspell` build on Claudia's current Python; the pages show nothing newer than 3.9 [P2].

## Sources

- [H1] https://third-party-mirror.googlesource.com/hunspell/+/refs/heads/main/license.hunspell
- [H2] https://github.com/hunspell/hunspell
- [H3] https://github.com/hunspell/hunspell/releases
- [H4] https://github.com/hunspell/hunspell/releases/tag/v1.7.2
- [P1] https://pypi.org/project/hunspell/
- [P2] https://pypi.org/project/cyhunspell
- [P3] https://github.com/zverok/spylls
- [P4] https://pypi.org/project/spylls
- [P5] https://spylls.readthedocs.io/en/latest/
- [G1] https://metadata.ftp-master.debian.org/changelogs/main/i/igerman98/stable_hunspell-de-de.copyright
- [G2] https://metadata.ftp-master.debian.org/changelogs/main/i/igerman98/stable_changelog
- [G3] https://extensions.libreoffice.org/en/extensions/show/german-de-de-frami
- [S1] https://wordlist.aspell.net/hunspell-readme/
- [S2] https://www.github.com/kevina/wordlist
- [O1] https://www.openthesaurus.de/about/download
- [O2] https://www.openthesaurus.de/about/index
- [O3] https://en.wikipedia.org/wiki/OpenThesaurus
- [O4] https://archlinux.org/packages/extra/any/mythes-de/
- [L1] https://github.com/LibreOffice/dictionaries/blob/master/Dictionary_en.mk
- [M1] https://git.stg.centos.org/source-git/mythes/blob/c8/f/README
- [W1] https://spdx.org/licenses/WordNet.html
- [E1] https://en-word.net/downloads
- [D1] https://github.com/rwingerter55/odenet
- [K1] https://en.wiktionary.com/wiki/Wiktionary:COPY
- [K2] https://kaikki.org/dictionary/rawdata.html
- [K3] https://www.github.com/tatuylonen/wiktextract
- [K4] https://kaikki.org/dewiktionary/rawdata.html
- [K5] https://kaikki.org/dictionary/German/index.html
- [K6] https://kaikki.org/dictionary/German/meaning/K/Ku/Kummer.html
- [WS1] https://github.com/wordset/wordset-dictionary
- [WS2] https://github.com/davwheat/wordset-dictionary
- [WS3] https://erised.las.iastate.edu/CRAN/web/packages/keyToEnglish/COPYRIGHTS
- [C1] https://creativecommons.org/2015/10/08/cc-by-sa-4-0-now-one-way-compatible-with-gplv3/
