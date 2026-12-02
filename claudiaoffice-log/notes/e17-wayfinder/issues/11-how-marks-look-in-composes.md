# How glosses look in composes

Type: prototype
Status: claimed
Blocked by: 07, 08
Map: [E17 Writing tools](../map.md)

## Question

How do the writing tools look and behave in composes, in the project's design language and so that computes and
creates can take the same pattern later? Marks in the text (colour, underline) and notes in the margin; several tools
on at once; how a proposal (a spelling correction, a synonym) is offered and taken; dismissing a mark and closing a
tool "with a single click"; the View menu entries (with shortcuts, in `claudia-menus.xlsx`) and context-menu entries;
keyboard-only use and screen readers (BITV: never colour alone). Output: SVG mocks to react to.

## Comments

**Owner, 2026-12-01:** the readers sit at **View ▸ Writing ▸ Spelling / Readability / Prose / Thesaurus**; German
*Lektor* for Reader and *Randglosse* for Gloss.

**2026-12-02, from Word language vs paragraph language:** also mock where a person states a language for the document,
a paragraph and a few words ("no language" included), consistent with the menus workbook.

**2026-12-02, prototype for review:** [mock](../../mockups/e17-glosses-in-composes.svg) (PNG beside it): A spelling
glasses (quiet), B readability glasses with nested glosses (quiet), C proofreader variant with three glasses on, D menus,
context menu and keys; six open points at the bottom. Generator on the throwaway branch `prototype/e17-glosses`.
