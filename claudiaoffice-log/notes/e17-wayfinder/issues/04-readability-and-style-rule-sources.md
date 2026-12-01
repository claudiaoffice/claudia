# Readability and style rule sources

Type: research
Status: claimed
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

What do the readability and style sources named in E17.1 and E17.5 actually compute, and under which licences?

- German: the HIX / Hohenheimer Verständlichkeitsindex and `yj_hixpy` (algorithm, inputs, licence), and alternatives
  (Amstad / Flesch-DE, Wiener Sachtextformel).
- English: the Hemingway app's rules as described in the freeCodeCamp article (sentence difficulty, adverbs, passive
  voice, complex words) and standard formulas (Flesch–Kincaid, etc.), with libraries such as textstat.
- Style rules: existing rule formats a power user could edit as data, e.g. Vale (YAML rules, style packages),
  proselint, write-good, LanguageTool's rule XML (German rules included); licences and whether rules can run without
  the original tool.
- Which of these need part-of-speech tagging or sentence splitting, and which libraries supply that offline for German
  and English.
