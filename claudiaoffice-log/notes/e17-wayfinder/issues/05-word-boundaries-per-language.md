# Word boundaries per language

Type: research
Status: resolved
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

## Answer

Findings: branch `research/e17-05-word-boundaries`, file
`claudiaoffice-log/notes/e17-wayfinder/research/05-word-boundaries-per-language.md` (commit `64feada`; never merged).

- Unicode's generic word rules (UAX #29) need no dictionary: a German compound stays one word, the hyphen in "E-Mail"
  always splits, apostrophes between letters join, numbers like "1.000" stay whole. A language without spaces needs a
  dictionary or tailoring on top (ICU has that built in).
- Engines: ICU via PyICU (native build, dictionaries, results move with ICU versions), the browser's
  `Intl.Segmenter` (results may differ between browsers), pure-Python uniseg or the `regex` module's `(?w)` (no
  dictionaries; `regex` is already a dependency).
- A per-language word splitter needs: text plus language in; segments covering the whole text, each with start, end
  and kind (word / number / other) out; one agreed unit for positions; a version identity; a slot for a dictionary
  engine.
- The repo splits words four different ways today, none of them UAX #29 or language-aware (layout line breaking,
  the server's cursor zone, search's whole-word, the client's Ctrl+Backspace). Server and client only disagree if the
  client works out words itself instead of taking positions from the server.
- Found on the way: the client's Ctrl+Backspace/Delete splits words at ü, ö, ß (reported to the owner as a bug).
