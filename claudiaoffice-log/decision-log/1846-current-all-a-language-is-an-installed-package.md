---
id: D1846
title: "A language is a package the administrator installs; nothing in the code is specific to a language"
status: current
applies-to: all
date: 2026-12-02
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1846 · A language is a package the administrator installs; nothing in the code is specific to a language

**Each language is a folder installed on the server: its spelling dictionary in Hunspell format (a base, Claudia's
additions and a forbidden list, merged on load), its thesaurus as WN-LMF synsets, its word splitter (the Unicode word
rules, or a dictionary-based one for languages written without spaces), its hyphenation patterns (shared with the
layout, also counting syllables), its word frequencies, its word lists (conjunctions, fillers, verb-noun phrases …),
any glasses of its own, and the notice files of every source.** Code sees a language only through interfaces: a
dictionary (right? alternatives? forms?), a thesaurus (alternatives in a sense), a splitter, a detector (D1848).
Packages are built by the Claudia project; servers make no outside call while a person writes.

**Notes.** German and English first: igerman98 (GPL; frozen upstream, so Claudia's additions file carries newer
words) and SCOWL (MIT-like) read by spylls at first; OpenThesaurus (taken under LGPL 2.1) converted to WN-LMF and Open
English WordNet (CC BY 4.0); wordfreq (CC BY-SA 4.0) for rare words. Data that forbids commercial use (DeReWo,
SUBTLEX-DE, Leipzig Wortschatz) is never shipped with Claudia. Help ▸ About lists data and licences from the notice
files. Detail: tickets "Which sources and libraries we choose" and "Glasses made by power users".
