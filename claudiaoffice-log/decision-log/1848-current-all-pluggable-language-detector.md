---
id: D1848
title: "The language detector is Claudia's own and pluggable, scored on a test bench"
status: current
applies-to: all
date: 2026-12-02
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1848 · The language detector is Claudia's own and pluggable, scored on a test bench

**A detector takes the words of a stretch of text and the stated languages (D1843) and gives each word a language and
a confidence. The first detector weighs the script (high weight, never a hard rule), whether the word and its
neighbours are in a language's dictionary, and letter-pattern scores learnt from the dictionaries; it then smooths
over the sentence with a penalty for switching language (Viterbi), the stated languages setting the starting odds.**
The administrator chooses the detector in the server settings; another detector is a Python class installed from a
folder. A test bench of mixed-language sentences with their right answers scores every detector, so trying another
algorithm is one command and a comparison.

**Notes.** Chosen over lingua-py (about 170 MB, a fixed list of languages) and over plain dictionary voting, which
says nothing about misspelled or unknown words. A language without spaces is split into words by its package first
(D1846). Detail: tickets "Which sources and libraries we choose", "Word language vs paragraph language" and research
"Language detection libraries".
