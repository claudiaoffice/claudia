# Research 15: language data, frequencies, rights

Ticket: [15 Language data: maintenance, frequencies, rights](../issues/15-language-data-sources-and-rights.md) ·
Map: [E17](../map.md) · Builds on research 03 (branch `research/e17-03-dictionaries`), which is not repeated here.
Researched 2026-12-02 from primary sources where reachable; secondary sources are marked as such. Every claim
links its source; "Inference:" marks my own reading.

This is a reading of laws, judgments and licence texts for planning, **not legal advice**.

## 1. igerman98: maintenance and channels

- **Upstream.** Debian names Björn Jacke as upstream contact for the Hunspell de_DE package [G1]. Debian's
  packaged version is still 20161207 (Ubuntu Noble and Debian sid list 20161207-x revisions only) [G2][G3].
  The upstream homepage j3e.de/ispell/igerman98 could not be fetched with the tools used.
- **How updates happen.** No public repository, issue tracker or release cadence was found. In 2013 the co-author
  of the frami extension asked that new words go by mail to one maintainer (Jacke or himself), not as patches to
  LibreOffice, to avoid "a lot of chaos" in later imports [L1]. LibreOffice's developer advice in the same thread:
  patch the dictionaries repo *and* tell the authors, or additions get lost on the next import [L2].
  Inference: updates are infrequent, maintainer-driven batch imports, not a continuous stream.
- **Mozilla channel.** Jacke's Firefox/Thunderbird de_DE add-on is at version `20180701.2resigned1`, last updated
  2024-04-25, GPL 2.0 only, described as the Hunspell version of igerman98 [M1]. Inference: the version string
  suggests a 2018-07-01 word list, newer than the 2016 tarball; the 2024 date looks like a re-signing, not new data
  (no release notes shown [M1]).
- **LibreOffice channel.** The LibreOffice "de-DE frami" extension's newest listed release is 2017.01.12
  (frami 2017-01-09 + igerman98 2016-12-07, ~258,000 words), LGPL, published by Karl Zeiler [X1]. The page header
  claims a 2025-06-08 release but the table and download still point to 2017 [X1]. The last German update seen in
  LibreOffice's dictionaries repo is "tdf#105396 update German dictionaries" (Jan 2017, cherry-picked to a
  Collabora branch in April 2018, touching de_AT/de_CH/de_DE spelling, hyphenation, thesaurus) [L3][L4]. The older
  "de-DE igerman98" extension (2011) is marked as no longer maintained [X2].
  Debian's `hunspell-de-*-frami` packages carry LibreOffice release numbers (e.g. 1:25.2.3) [X3]; inference: that
  number follows LibreOffice, not the word list.
- **Other channels.** `@cspell/dict-de-de` takes its Hunspell source from the titoBouzout/Dictionaries collection
  under LGPL-3.0 [C1] (a repackaging, not new data). LanguageTool keeps per-language `spelling.txt` additions on
  top of a Morfologik dictionary built from Hunspell files [T1]; the German source and licence were not stated there.

**Answer:** no maintained, regularly released German Hunspell list was found. The newest public data are the
2018 Mozilla build [M1] and the 2017 frami import in LibreOffice [L3][X1].

## 2. Word frequency sources for German and English

| Source | Languages | Licence | Size | Recency | How "rare" could be read |
|---|---|---|---|---|---|
| wordfreq (Python package + data) | de, en (+ many) | code Apache-2.0; data CC BY-SA 4.0 [F1] | "large" lists: words ≥ 1 per 100 M words; "small": ≥ 1 per M [F1] | 3.1.1 of 2023-11-21 [F1]; data frozen, covers text up to 2021, sunset Sept 2024 [F2] | Zipf value = log10 of occurrences per billion words; 3 = once per million [F1]. Absent words return 0 [F1] |
| Leipzig Corpora Collection | de, en (+ ~200) | downloadable corpora CC BY; Deutscher Wortschatz data CC BY-NC; commercial use needs written permission [W1, secondary] | sentence samples (e.g. `deu_news_2012_300K` [W2]); larger sizes not verified | not verified (site blocks scripted access) | word counts per corpus (file format not verified) |
| DeReWo (IDS Mannheim) | de | commercial use prohibited; lists only with documentation [D1] | not stated [D1] | newest 2014 (forms+lemma+POS) [D1] | IDS frequency classes (definition not on page read) |
| DeReKoGram | de | DeReKo licence, non-commercial/academic, EULA [D2] | 43.2 bn tokens, sampled [D2] | 2023 [D2] | raw counts, no threshold [D2] |
| SUBTLEX-US / SUBTLEX-DE | en / de | US: no licence on page [S1]; DE: "free for educational purposes" [S2]; wordfreq got a for-any-purpose permission by mail [F1] | US: 51 M words, 74,286 types [S1]; DE: not stated | US page 2015 [S1]; DE 2011 [S2] | frequency per million words (column names not verified) |
| FrequencyWords (OpenSubtitles) | en; others not confirmed | code MIT, content CC BY-SA 4.0 [O1] | full and 50k lists [O1] | OpenSubtitles 2016/2018 [O1] | raw counts `{word} {count}` [O1] |
| Google Books Ngrams | eng, ger | "freely used for any purpose" [N1]; AWS copy: CC BY 3.0 [N2] | ngrams in ≥ 40 books [N1] | 2019 set, generated Feb 2020 [N1] | counts per year; book language, not current usage |
| Own count from Wikipedia dumps | de, en | text GFDL + CC BY-SA 4.0 [P1] | enwiki full dumps 100+ GiB compressed [P2] | monthly [P2] | Claudia defines tokeniser, threshold and scale itself |

Notes:
- wordfreq already merges Wikipedia, subtitles, news, books, web, Twitter and Reddit for both de and en [F1], so it
  is the only ready-made list here that is both broad and GPL-compatible (CC BY-SA 4.0 → GPLv3 is one-way
  compatible, as research 03 notes). Its author stopped updates because post-2021 web text is polluted by
  generated text [F2]. It tokenises by Unicode rules with no German compound splitting [F1].
- Inference: for a "rare word" gloss, wordfreq's Zipf scale gives a ready threshold (e.g. below Zipf 2 or 1.5);
  German compounds will often be absent (Zipf 0) although made of common parts, so "rare" must be computed on
  the compound's parts or suppressed for compounds.
- DeReWo, DeReKoGram, Leipzig's Deutscher Wortschatz data and (by their stated terms) SUBTLEX-DE are
  non-commercial; Claudia ships under GPL v3, which forbids extra restrictions such as non-commercial clauses.
  Inference: these cannot go into a Claudia language package unless their owners grant other terms.

## 3. Rights in derived word and frequency lists

**What the law states.**
- A database is a collection of independent data, systematically arranged and individually accessible [E1, Art 1(2)].
  Database *copyright* needs selection or arrangement that is the author's own intellectual creation, and does
  not extend to the contents [E1, Art 3]. Facts and data stay unprotected [E1, Recital 45].
- The *sui generis right* protects a maker who made a substantial investment in obtaining, verifying or
  presenting the contents, against extraction or re-utilisation of all or a substantial part [E1, Art 7(1)];
  repeated systematic taking of insubstantial parts is also barred if it conflicts with normal exploitation
  [E1, Art 7(5)]. Lawful users may take insubstantial parts [E1, Art 8(1)]. Term 15 years, renewed by
  substantial new investment [E1, Art 10]. Only makers who are EU nationals/residents or EU companies qualify
  [E1, Art 11]. Germany implements this in § 87a/§ 87b UrhG [U1].
- CJEU, C-203/02 *BHB* and C-444/02 *Fixtures Marketing* (9 Nov 2004): investment in *creating* data does not
  count, only seeking out and collecting existing data; "substantial part" is judged by volume and by the
  investment behind the part taken [J1].
- CJEU, C-762/19 *CV-Online* (2021): the maker can stop extraction only where it puts at risk recouping the
  investment through normal operation of the database [J2].
- Text and data mining: Directive 2019/790 Art 4 excepts reproductions and extractions (including Art 7(1) of
  96/9/EC) from lawfully accessible content for TDM, unless the rightholder has reserved it, e.g. machine-readably
  [E2].
- CC BY-SA 4.0 licenses sui generis database rights too: extracting all or a substantial portion into your own
  database makes that database Adapted Material (share-alike on the database, not its contents) [CC1][CC2].
  The licence does not restrict uses that need no permission [CC1]. Single entries are not a substantial
  portion [CC2]. Research 03 already notes that Wiktionary treats single words and alphabetical lists as
  uncopyrightable.

**Inference for Claudia's three derived artefacts.**
- *Missing-word list confirmed in Wiktionary*: Claudia checks single entries one by one. Per entry this is an
  insubstantial part [CC2][E1 Art 8]; but a pipeline that checks tens of thousands of words could, cumulatively,
  look like systematic extraction [E1 Art 7(5)][J1]. Whether Wiktionary has an EU "maker" at all is doubtful (the
  Wikimedia Foundation is US-based; contributors are many) [E1 Art 11]. Under CC BY-SA 4.0 the extraction is
  licensed anyway; the cost is attribution and share-alike on the resulting list [CC1], which GPLv3 can carry.
- *Frequency list counted by Claudia from Wikipedia or a corpus*: counts are new data Claudia creates; the text
  is mined, not redistributed. TDM is excepted unless reserved [E2]; CC BY-SA content is licensed anyway [P1].
  The output reproduces no sentences, so copyright in the texts is plausibly not engaged; a ranked list made by
  a fixed threshold is a mechanical selection, which is unlikely to meet Art 3's creativity test [E1 Art 3].
- *Shipping a third-party frequency list (e.g. wordfreq)*: that is re-utilisation of the whole list. Licence terms
  then apply as stated: wordfreq data CC BY-SA 4.0 plus credits to SUBTLEX and OpenSubtitles [F1]; Leipzig CC BY
  for downloads [W1]. Where the maker is EU-based (Leipzig, IDS), the sui generis right clearly can apply; for
  wordfreq (US author) it likely does not, but the licence is the safer basis anyway.

## What this means for the decision

Facts and trade-offs only; the owner decides.

- **German base list is effectively frozen.** igerman98 has had no public release since 2016 (2018 in the Mozilla
  build) and updates go through one person by mail [G2][M1][L1]. Claudia's own additions file will carry all
  new German words; the choice is between building on the 2016 Debian tarball (traceable source, GPL 2/3) or
  the 2018 Mozilla build (newer, but GPL 2.0 *only* [M1], and its source tarball was not located). GPL-2.0-only
  data shipped next to GPLv3 code is fine as a separate file, but a merged list derived from it could not be
  relicensed under GPLv3.
- **Frequency: ready vs own.** wordfreq is ready, covers de and en, CC BY-SA 4.0, Zipf scale built in, but frozen at
  2021 and blind to German compounds [F1][F2]. Counting Wikipedia monthly is fresh and fully under Claudia's
  control, but Wikipedia is encyclopedic register (underweights everyday and spoken words) and costs build time on
  100+ GiB-scale dumps [P2]. Leipzig news corpora are CC BY and EU-made, but terms on commercial use conflict on
  the secondary page [W1] and need checking at the source. Non-commercial sources (DeReWo, DeReKoGram, SUBTLEX-DE)
  are out for a GPL package unless relicensed.
- **One list, two uses.** The same list can rank missing words and drive the "rare word" gloss; the gloss needs a
  compound rule, since a German compound absent from any list is not necessarily rare.
- **Rights cost is attribution and share-alike, not permission.** With CC BY-SA sources, the derived lists carry
  CC BY-SA 4.0 (GPLv3-compatible one way) and a credit line per source; a per-package "about this data" record
  (source, version, licence, URL, credits) covers this. Counting frequencies oneself avoids most third-party terms.
- **Pipeline volume matters.** Checking each candidate word in Wiktionary is per-entry use; mirroring large
  Wiktionary slices is extraction that CC BY-SA licenses but that share-alike then binds.

## Open uncertainties

- Leipzig Corpora Collection licence and newest German/English corpus years: primary pages block scripted access;
  only a secondary catalogue was read [W1].
- Whether the Mozilla `20180701` build has a matching igerman98 source tarball, and its licence choice (GPL 2.0 only
  vs the Debian "GPL 2 or 3") [M1][G1].
- Whether anyone else (e.g. LanguageTool) maintains a newer German Hunspell-compatible list under a free licence;
  LanguageTool's German data licence was not found [T1].
- SUBTLEX-DE size and exact terms; FrequencyWords' German coverage.
- Whether Wiktionary or Wikipedia has a qualifying EU database maker (Art 11) — no source read addresses it.
- Whether a frequency list's ranking or thresholds could count as copyright-relevant selection (no case read).
- Whether Wikipedia/Wiktionary have declared a TDM reservation (Art 4(3) [E2]); not checked.

## Sources

- [G1] https://metadata.ftp-master.debian.org/changelogs/main/i/igerman98/stable_hunspell-de-de.copyright
- [G2] https://launchpad.net/ubuntu/noble/+source/igerman98 (search-result title only)
- [G3] https://packages.debian.org/sid/source/igerman98 (search-result title only; page blocks scripts)
- [M1] https://addons.mozilla.org/firefox/addon/9361
- [L1] https://listarchives.libreoffice.org/global/dev/2013/msg00100.html
- [L2] https://listarchives.libreoffice.org/global/dev/2013/msg00088.html
- [L3] https://lists.freedesktop.org/archives/libreoffice-commits/2017-January/129664.html
- [L4] https://lists.freedesktop.org/archives/libreoffice-commits/2018-April/155900.html
- [X1] https://extensions.libreoffice.org/extensions/german-de-de-frami-dictionaries
- [X2] https://extensions.libreoffice.org/extensions/german-de-de-igerman98-dictionaries
- [X3] https://packages.debian.org/trixie/hunspell-de-at-frami (search-result title only)
- [C1] https://unpkg.com/@cspell/dict-de-de@4.1.2/README.md
- [T1] https://dev.languagetool.org/hunspell-support
- [F1] https://pypi.org/project/wordfreq
- [F2] https://github.com/rspeer/wordfreq/blob/master/SUNSET.md
- [W1] https://sprogressource.digst.govcloud.dk/dataset/leipzig-corpora-collection3 (secondary)
- [W2] https://cls.corpora.uni-leipzig.de/de/deu_news_2012_300K/ (search-result title only)
- [D1] https://www.ids-mannheim.de/en/s/corpus-linguistics/projects/methods-of-analysis/corpus-based-lemma-and-word-form-lists/
- [D2] https://mdpi.com/2306-5729/8/11/170
- [S1] https://www.ugent.be/pp/experimentele-psychologie/en/research/documents/subtlexus/overview.htm
- [S2] https://doi.org/10.1027/1618-3169/a000123 (Brysbaert et al. 2011, read via a library proxy)
- [O1] https://github.com/hermitdave/FrequencyWords
- [N1] https://books.google.com/ngrams/info
- [N2] https://registry.opendata.aws/google-ngrams/
- [P1] https://wikimedia.mirror.clarkson.edu/legal.html
- [P2] https://meta.wikimedia.org/wiki/Data_dumps
- [E1] https://eur-lex.europa.eu/eli/dir/1996/9/oj/eng
- [E2] https://www.legislation.gov.uk/eudr/2019/790/article/4 (EU text as retained in UK law; EUR-Lex not reachable)
- [U1] https://www.gesetze-im-internet.de/urhg/__87b.html
- [J1] https://curia.europa.eu/en/actu/communiques/cp04/aff/cp040089en.pdf (CJEU press release, C-46/02, C-203/02, C-338/02, C-444/02)
- [J2] https://www.iclr.co.uk/document/2021002793/casec76219/html (C-762/19 judgment text)
- [CC1] https://creativecommons.org/licenses/by-sa/4.0/en/legalcode
- [CC2] https://wiki.creativecommons.org/4.0/Sui_generis_database_rights
