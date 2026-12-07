---
id: D2182
title: "BibTeX is read by Claudia's own reader: one entry, with limits, decoded for display"
status: current
applies-to: composes
date: 2026-12-07
round: "E9.15 Bibliography model in BibTeX, slice 1 (branch claude/dazzling-faraday-kjn3cx)"
supersedes: []
superseded-by: []
---

# D2182 · BibTeX is read by Claudia's own reader: one entry, with limits, decoded for display

**Agreed by the owner on 2026-12-07 ("our own", answering which BibTeX parser to use; D222 left it open).**

**Rule.**

- `claudia_composes.bibtex` reads BibTeX with no dependency. For Add Entry… it reads **exactly one entry**:
  `@type{key, name = value, …}` or the same in round brackets, a trailing comma allowed, a value being `{braced}`,
  `"quoted"`, a number or a macro name, or several joined by `#`. Types and field names are found whatever their case;
  the key keeps its case.
- It **refuses**, with a sentence that names the line: what is not one entry (nothing, text before or after it, two
  entries), `@string`, `@preamble` and `@comment` (parts of a `.bib` file), a missing key, comma, `=` or value, a
  brace or quotation mark never closed, a field given twice, braces nested deeper than 100, and an entry longer than
  20 000 characters (checked before anything is read). Imported text is untrusted input (coding standards §7).
- For display a value is **decoded**: braces go, LaTeX accents (`\"o`, `{\'E}`, `\c{c}`) and letters (`\ss`, `\o`)
  become the characters they stand for, `\&` and the other escapes become the sign, `--` and `---` become dashes,
  whitespace runs become one space; an unknown command (`\emph`) goes and its argument stays. A macro shows its name
  until a `.bib` file's `@string`s are read.
- The **family names** of the authors (else the editors) are read from `and`-separated names outside braces: before
  the comma of "Last, First", else the last word, a braced group being one word (`{World Health Organization}`);
  `and others` is not a name but says there are more. The **year** is `year`, else the year of a biblatex `date`.

**Notes.** Reading a whole `.bib` file (comments, `@string` macros resolved, many entries) is the import slice; the
reader was written so that it can grow into that.
