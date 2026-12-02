---
id: D1841
title: "The glasses contract: any text in, nesting glosses out; words and languages first; read once per revision"
status: current
applies-to: all
date: 2026-12-02
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1841 · The glasses contract: any text in, nesting glosses out; words and languages first; read once per revision

**Glasses take text of any length, already split into words, each word with its language; the paragraph it comes
from (id, Style, Purpose, stated language) is an optional input. They return glosses: each has the glasses that left
it, the words it covers, a kind, a translatable note that says why, an optional degree and optional alternatives;
glosses nest (word, part of a sentence, sentence, paragraph).** Two fixed layers: first words and their languages
(D1848), then the glasses; glasses do not feed glasses, though a gloss may offer to put on other glasses on request
("rare word: see alternatives"). Each pair of glasses states its own look from kind and degree, in colour roles, and
every gloss behind a look is reachable by keyboard and screen reader. After an edit pauses the server reads the
changed words again with the context each pair needs, replaces the glosses there and drops late results; heavy
glasses run on the worker pool; a paragraph revision is read once per pair of glasses, and each person's word lists
and dismissals filter on the way to her (D1845). The thesaurus, and later the ai with the asking person's rights,
use the same contract on request.

**Notes.** Starting targets to measure against: spelling glosses about 0.5 s after typing pauses, the others about
2 s. Readability shows no figures: its numbers become degrees (D1849). Detail: ticket "The glasses contract".
