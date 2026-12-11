# How glosses look in composes

Type: prototype
Status: resolved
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

**Owner, 2026-12-02, on the mock:** quiet variant; Format ▸ Language; keys F7 / Shift+F7 / Alt+F7 and the new
Ctrl+Alt+F7, Ctrl+Shift+F7 agreed; "Dismiss here" is enough, she can restart the glasses; the thesaurus is a switch like
the other glasses; colours must work in dark mode and readability's tint was too intense. Palette proposal:
[gloss palette](../../mockups/e17-gloss-palette.svg).

## Answer

Resolved with the owner on 2026-12-02, from the mocks [glosses in composes](../../mockups/e17-glosses-in-composes.svg)
and [gloss palette](../../mockups/e17-gloss-palette.svg) (generators on the throwaway branch `prototype/e17-glosses`).

- **Quiet variant:** each pair of glasses marks the words in its own way (spelling: wavy underline and a tick in the
  margin; prose: dotted underline; readability: a tint by degree plus ○○○/●○○/●●○/●●● in the margin); the gloss opens
  on hover, on keyboard focus or through the context menu, listing every gloss that covers the spot from the word up
  to the paragraph. Different glasses never use the same kind of mark, so they stack. Glosses live in the page; the
  History & Chat dock is untouched. The proofreader variant (notes written out in the margin) is not built.
- **Menus** (to go into claudia-menus.xlsx): View ▸ Writing ▸ Spelling (F7), Readability (Ctrl+Alt+F7), Prose
  (Ctrl+Shift+F7), Thesaurus (Shift+F7), all four switches; Next gloss (Alt+F7), Previous gloss (Alt+Shift+F7);
  Document-specific dictionary…. Format ▸ Language ▸ Document… / This paragraph ▸ / These words ▸ / No language
  (never checked). Context menu on a glossed word: its alternatives first, then Ignore in this document, Add to
  document-specific dictionary, Dismiss here, Thesaurus ▸, Language of these words ▸. Shift+F10 or the menu key opens it
  at the caret. The keys on macOS and the two new ones are to be checked on all three OSes.
- **Dismissing:** "Dismiss here" is enough; switching a pair of glasses off and on again in a document brings back
  everything dismissed with it (revises Personal dictionary and "ignore", point 1).
- **Palette** (new tokens, light / dark): gloss-spelling #c01c28 / #ff7b72; gloss-prose #9a6700 / #e3b341;
  readability tint from easy #e8f0fa / #26324d through no tint to hard #fae6e2 / #40263a, mixed continuously by degree.
  All pairings pass contrast (text on tints ≥ 11.5:1, marks ≥ 4.1:1).
- **Power users edit colours in a file, no UI:** a `theme.css` beside the server's settings, written by the
  administrator, overrides colour tokens (light and dark); the server sends it to every client; only colour tokens are
  accepted. A person's own theme file waits for the vault. Today interface colours are compiled into
  `web/app/assets/tokens.css`; components with literal colours are logged as PROC-78.
