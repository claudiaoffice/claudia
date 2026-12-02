# Language data: maintenance, frequencies, rights

Type: research
Status: resolved
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

Asked for by the owner on 2026-12-02 (in Which sources and libraries we choose). Three facts the update pipeline and
the "rare word" gloss depend on:

1. igerman98: who maintains it now, how and how often it is updated, and whether LibreOffice's dictionaries
   repository or another channel carries newer German Hunspell data.
2. Word frequency for German and English: which corpora or ready frequency lists fit (e.g. Wikipedia dumps, the
   Leipzig Corpora Collection, wordfreq, SUBTLEX, DeReWo), with licence, size, recency and how "rare" could be read
   from them.
3. Rights in derived word lists: does the EU database right (Directive 96/9/EC) or copyright affect a word list or
   frequency list Claudia derives from Wiktionary, Wikipedia or a corpus and ships in a language package?

## Answer

Findings: branch `research/e17-15-language-data`, file
`claudiaoffice-log/notes/e17-wayfinder/research/15-language-data-sources-and-rights.md` (commit `4b32357`; never
merged). Not legal advice.

1. igerman98 is effectively frozen: one upstream maintainer, words reach him by email, no public repository; newest
   builds are a 2018 Firefox add-on (GPL 2.0 only) and the frami data LibreOffice took in 2017. Claudia's additions
   file will carry every newer German word.
2. Frequencies: wordfreq is the only ready list that fits GPL v3 (CC BY-SA 4.0, German and English, a built-in rarity
   scale), but its data stops at 2021 and it does not split German compounds. DeReWo, DeReKoGram, SUBTLEX-DE and
   Leipzig's Wortschatz data forbid commercial use; Leipzig's downloadable corpora are reportedly CC BY (not read at
   the source). Counting frequencies ourselves from monthly Wikipedia dumps (CC BY-SA 4.0 / GFDL) is fresh and fully
   controlled, at the cost of build time and an encyclopedia's vocabulary.
3. Rights: the EU database right protects the investment in obtaining, checking and presenting data and is infringed
   only by taking a substantial part or by systematic repeated taking (CJEU C-203/02, C-444/02, C-762/19); CC BY-SA 4.0
   also licenses database rights, so the cost of using such sources is credits and share-alike on derived lists. A
   frequency list Claudia counts itself is plausibly free of third-party rights.
