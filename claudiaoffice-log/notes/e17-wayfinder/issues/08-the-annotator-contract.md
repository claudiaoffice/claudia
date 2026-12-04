# The glasses contract

Type: grilling
Status: resolved
Blocked by: 01, 05
Map: [E17 Writing tools](../map.md)

## Question

What does a reader get, and what does it give back (glosses, see the glossary)? Input: a paragraph, a cell's text, a text box, the whole
document, with which context (language, style and its purpose, neighbouring text)? Output: marks over stretches of
text, with kinds (colour, underline, note in the margin, proposals); how a mark finds its place again after the text
changes. Chaining: the language detector feeds the others; can any tool feed any other, and in what order? Keeping
current: what is re-checked while a person types (only the edited paragraph?), where it runs on the hosting server
(the worker pool, per document executor), and what latency is acceptable. One interface the ai can use later.

## Answer

Resolved with the owner on 2026-12-02 (the owner renamed Reader to Glasses during this ticket; see the glossary).

1. **Input:** text of any length, from one word to many paragraphs, split into words, each word with its language.
   The paragraph it comes from (id, Style, Purpose, stated language) is an optional input: when given, the glasses use
   it (e.g. leave a Quote alone); without it they work on the text alone.
2. **Layers:** layer 1 splits into words and detects each word's language; layer 2 is the glasses, each reading layer
   1's result. Glasses do not feed glasses; a gloss may offer to put on other glasses on request ("rare word: see
   alternatives?" opens the thesaurus).
3. **Output:** glosses, which can nest (word, part of a sentence, sentence, paragraph). Each has: the glasses that
   left it, the words it covers (positions in the given text, plus the paragraph if given), its kind, a translatable
   note that says why, an optional degree, optional alternatives. Readability shows no figures: its numbers become
   degrees, its notes give the reasons ("long, five subclauses"; "a very rare word").
4. **Look:** each pair of glasses states its own look from kind and degree (e.g. readability colours sentences from
   blue to red), in palette roles. Every gloss behind a look is reachable by keyboard and screen reader, which is the
   "more than colour" BITV asks for. Hovering or focusing a spot shows every gloss that covers it. How several pairs
   combine: How glosses look in composes.
5. **Keeping current:** after an edit pauses, the server re-reads the changed words plus the context each pair of
   glasses needs and replaces the earlier glosses there; late results are dropped; heavy glasses run on the worker
   pool; targets to measure against: ~0.5 s for spelling, ~2 s for the others.
6. **Shared reading:** a paragraph revision is read once per pair of glasses; each person's dictionary and ignored
   words filter the glosses on the way to her.
7. **On request:** the thesaurus, and later the ai with the asking person's rights, use the same contract.

For the stories: E17.1 changes from "provides a readability value" to "colours sentences by difficulty and says why
on hover or focus"; a person writing a science article must be able to dismiss "rare word" (see Personal dictionary
and "ignore").
