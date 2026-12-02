# Glasses made by power users

Type: grilling
Status: resolved
Blocked by: 04, 08
Map: [E17 Writing tools](../map.md)

## Question

How does a power user add or change a writing tool, "like UserFunctions in computes"? Rules as data (a rule file in
the style of Vale or LanguageTool) or code (a Python plug-in on the server), or both? Who installs it (the server's
administrator, or a person for herself or for a document), and is it kept in the document so co-authors and exports
carry it? How does a prose glasses state its purpose ("for a thesis", "our company's voice") and its language, and how
does one derive from another?

## Answer

Resolved with the owner on 2026-12-02.

- **Python only.** A power user writes a new pair of glasses in Python against the glasses contract, like a
  UserFunction (D29). No rule sets as data: rules such as "passive is fine in a methods section" cannot be run without
  an ai; whoever finds a data format worth having can write glasses that read it. No glossary entry "Rule set".
- **Installed by the server's administrator** from a folder on the server, like UserFunctions (D38) and the theme file;
  on a localhost setup a file dropped into the folder is enough. No glasses or rules travel inside a document, and a
  document does not record which glasses were used (glasses never change it).
- **A flavour is its own pair of glasses** ("prose for a thesis", "our company's voice").
- **A language is a package**, installed by the administrator as a folder: dictionary, word splitter (Unicode rules,
  or dictionary-based for languages without spaces), readability parameters (syllable rules, formula weights) and any
  glasses of its own. Nothing in Claudia's code is specific to a language.
- **Glasses run in workers**; a pair that fails or is too slow loses only its own glosses, with a quiet notice to the
  person; it never blocks typing or other glasses.
- **Menu:** installed glasses appear in View ▸ Writing after the four built-in pairs, each a switch, in the order the
  administrator gives, with Ctrl+Alt+Shift+1 … 9.
- **Every pair declares** its name (translatable through the `.po` files), the languages it reads (hidden in the menu
  where the text's language is not one of them), whether it needs the paragraph and how much context around a change,
  and its look as colour roles with default light and dark values, overridable in the server's `theme.css`.
- **The built-in pairs** (spelling, readability, prose, thesaurus) use exactly the interface power users get.
