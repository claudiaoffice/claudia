---
id: D2186
title: "A citation is a field that holds entry ids; what it reads as is the text's citation style's, never stored"
status: current
applies-to: composes
date: 2026-12-07
round: "E9.16 Citations, slice 1 (branch claude/dazzling-faraday-kjn3cx)"
supersedes: []
superseded-by: []
---

# D2186 · A citation is a field that holds entry ids; what it reads as is the text's citation style's, never stored

**Agreed with the owner on 2026-12-07** ("build it right from the start such that we can support several styles of
citations"; a citation holds a list of entries from the start, the first UI cites one; Insert ▸ Citation… with
Ctrl+Shift+Alt+K, D1617).

**Rule.** A citation is a field (step H), kind `cite`, at one U+FFFC of a paragraph, as a reference is. It holds:

- `entries`: the ids of the bibliography entries it cites (D2185), in order, one or more, each once. Ids, not keys or
  names, so a renamed entry or a changed key changes nothing in the text.
- `mode`: how it stands in its sentence, `paren` ("(Victor et al., 2019)") or `text` ("Victor et al. (2019)").

It holds no words. What it reads as is worked out, each time the text is read, by the text's **citation style**, a
setting of the text (`citation_style`, written only when it is not the default). A style is given the whole
bibliography before it reads any citation, so that it can do what needs all of it: letters after the year for works it
cannot otherwise tell apart, numbers in the order works are first cited. A citation whose entry is gone is broken,
until undo brings the entry back.

The core does not know bibliographies: it asks the model (`field_resolver()`) for any field that is not a reference.

**The first style** is author-year, as APA and Harvard write it: one author "Meadows", two "Meadows & Randers" ("and"
in the sentence), three or more "Victor et al."; no authors, the start of the title; no year, "n.d."; several works
separated by semicolons in the order the person gave them; letters after the year in the order of the titles. Its
words are English until the setting that chooses a style comes (with the text's language).

**Not yet.** Choosing another style (the setting has one value), several entries in one citation from the picker
(Shift+Enter), page locators ("p. 12"), a citation's own menu, the list of works cited (a generated paragraph like the
table of contents), and writing citations to `.odt` and `.docx` as their bibliography fields: they are written as
their words for now.
