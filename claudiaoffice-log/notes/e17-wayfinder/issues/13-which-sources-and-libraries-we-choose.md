# Which sources and libraries we choose

Type: grilling
Status: claimed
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
