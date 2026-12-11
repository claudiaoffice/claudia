---
id: D2243
title: "Word styles on paste, import and export: five known looks map to built-ins, a paste drops the rest, files carry named character styles"
status: current
applies-to: composes
date: 2026-12-11
round: "Word styles (grilling of 2026-12-11; E9.35; branch claude/inline-marks-concept-f334da)"
supersedes: []
superseded-by: []
---

# D2243 · Word styles on paste, import and export: five known looks map to built-ins, a paste drops the rest, files carry named character styles

**Paste from outside** (a web page, Word): bold becomes Strong, italic Emphasis, monospace Code, superscript and
subscript Raised and Lowered, a link's look Link; everything else (colours, sizes, fonts) is dropped, and a short note
under the paste says what was not kept. A paste never makes a word style. Pasting between claudia documents carries
the word style along and adds it to the target document when it lacks it.

**Export to ODF and docx:** a word style is a named character style under its own name (`text:style` in a
`text:span`, `w:rStyle`), so it comes back as itself. Relative slant and weight are written as fixed values at each
use, since ODF has no toggle.

**Import from ODF and docx:** a file's named character styles become word styles; plain bold, italic, monospace and
raised or lowered words map to the built-ins. Other direct formatting of words becomes provisional word styles as D2004
says, under the ceiling of D2241 — that part is a later slice (E9.8); until then it stays a counted `formatting` loss.

**Notes.** A paste is quick and casual and should not grow the style list; an import is deliberate and has the "to
name" list. LaTeX import (E9.20) builds on this: `\emph`, `\textbf`, `\texttt`, `\textsc`,
`\textsuperscript` and `\textsubscript` map to the built-ins.
