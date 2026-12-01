# Word boundaries per language

Type: research
Status: claimed
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

What generic mechanism splits text into words for any language, so the design never assumes words are separated by
spaces? Look at Unicode text segmentation (UAX #29), ICU's dictionary-based word break iterators (PyICU, and the
browser's `Intl.Segmenter` for the client side), and how they treat German compounds, hyphens, apostrophes,
abbreviations and numbers. What does a per-language word splitter need as its interface so a language without spaces
can be added later? Chinese is only the example of such a language: no research into Chinese itself is wanted, only
into the generic mechanism. Also: how does today's composes layout (the TypeScript layout library) find words, and
would two different splitters (layout vs writing tools) disagree?
