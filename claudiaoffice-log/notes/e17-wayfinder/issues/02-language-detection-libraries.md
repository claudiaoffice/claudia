# Language detection libraries

Type: research
Status: claimed
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

Which libraries can tell the language of a single word and of short text (a sentence, a cell, a slide's text box),
German and English first, extensible to many languages including scripts without spaces? For each candidate
(e.g. lingua-py, fastText lid.176, CLD3, langdetect, langid, ICU-based approaches, plain dictionary lookup): licence
(and its fit with a GPL-near project), runtime language (Python on the server), install size and memory, accuracy on
very short input, offline use, per-word confidence scores, maintenance. What does E17.2's idea (dictionary lookup
plus a classifier of surrounding words) need that an off-the-shelf detector lacks?
