# UX-104 · Writing on after whatever ends a composes text: architecture proposal (draft of 2026-12-01)

Branch `ux-104-end-of-text`, decisions D1780–D1799 (both proposed, not reserved yet). Scenarios:
`specs/invariants/objects-in-composes.feature`, the Rules marked UX-104; review: `objects-in-composes.ux-104.review.md`.

## What is wrong, in the code

1. **Floating objects** (text box, shape, picture, container). `TextEditor.vue` makes the words go round an object
   with an invisible float box at the start of the paragraph it hangs from (D1068). In an **empty** paragraph the only
   line is a `<br>`, 0 px wide, which fits beside a float as wide as the paragraph, and `domPoint` puts the caret at
   `[paragraph, 0]`, *before* the float: the caret is drawn at the object's top-left corner, under it (measured).
   The float is not contained by the text (`.doc`), so the text ends above the object's bottom and a click below the
   object misses the text.
2. **Table of contents.** It is a generated paragraph drawn as a `<nav contenteditable=false>`; the caret steps over it.
   Nothing in `table-path.ts` knows it, so Ctrl+End stops in the title before it and nothing is ever made after it.
3. **Tables** work (D1330, D1331); their code is the model for the rest.

## The proposal

One idea for all kinds: **the end of the text** is either the end of the last paragraph (when it holds words or
floating objects: the words go on there, decision (a)), or a paragraph still to be made (when a table or a table of
contents stands last: D1331). Every way of getting there (Ctrl+End, the down arrow, the right arrow, a click below)
asks the same function where it is.

```mermaid
classDiagram
  direction LR
  class TextPath {
    <<web/app/lib/text-path.ts (was table-path.ts)>>
    +PathParagraph: id, length, tables[], block
    +Landing: table | text | new
    +pastTable(paragraphs, object, side) Landing
    +tableBelow(paragraphs, paragraph) string
    +tableAbove(paragraphs, paragraph) string
    +endOfText(paragraphs) Landing  «new: replaces endsWithTable»
    +pastBlock(paragraphs, paragraph, key) Landing  «new: the down arrow (and the right arrow, if review Q7 is ok) and Backspace at a table of contents»
  }
  class TextEditor {
    <<web/app/components/TextEditor.vue>>
    -path() PathParagraph[]  «+ block: paragraph.generated»
    -land(Landing)
    -leadsThroughTable(KeyboardEvent)  «renamed leadsPastBlocks; Ctrl+End → land(endOfText)»
    -writeAtEnd()  «was writeAfterTables»
    -endRoom: px  «new: below the lowest object, measured with the floats»
    -domPoint(pos)  «an empty paragraph: after its floats»
  }
  class EndOfText {
    <<the strip after the text: data-testid=after-end>>
    shown whenever the text is editable
    height reaches below the lowest object
  }
  class TextSession {
    <<web/app/lib/text-session.ts>>
    +newline()  «at the end of a paragraph with floating objects at its end: addParagraphAfter»
    +addParagraphAfter(paragraph)  «unchanged wire method, D1331»
    +floatsAtEnd(paragraph) bool  «new»
  }
  class ComposesServer {
    <<claudia_server/composes.py>>
    +add_paragraph_after(paragraph)  «also after a table of contents (to be checked first)»
  }
  TextEditor --> TextPath : asks where the caret goes
  TextEditor --> EndOfText : draws, sizes
  TextEditor --> TextSession : land / newline
  TextSession --> ComposesServer : add_paragraph_after (SplitParagraph keep)
```

**Where and why.**

- `table-path.ts` becomes `text-path.ts`: it already *is* the path of the caret through a text (pure functions,
  unit-tested without a browser). A table of contents joins it as a `block` paragraph; `endOfText` replaces
  `endsWithTable`. Keeping the decisions here, not in the 1263-line component, is what makes them testable.
- `TextEditor.vue` only measures and draws: the strip after the text (renamed from `after-tables`, shown for every
  editable text, as tall as needed to lie below the lowest object, measured in the same pass as the floats,
  `measureWrap`), the line of an empty paragraph below a full-width float (a 1 px line holder after the floats, so the
  line cannot fit beside it), and the caret of an empty paragraph after its floats.
- Enter (decision (b)) is decided in `TextSession.newline()`: at the end of a paragraph from whose end a floating
  object hangs (and no table), it sends D1331's `add_paragraph_after`, which splits with `keep`. No new wire method,
  no new command, no change to the meaning of `SplitParagraph`; other callers of a split are unchanged.
- The server changes only if a test shows `add_paragraph_after` refuses a table of contents.
- No change to import and export (D1331), to the menus (no new entry, so `claudia-menus.xlsx` and I18N are untouched:
  no new words are shown), or to the Linux, Windows and macOS clients (thin shells around the same web app, D1042).

**What is left out on purpose.** The editor draws an object at the top of the line it hangs from, so that line's words
go below it (also the words *before* the anchor); the printed page does the same (D907). This proposal does not change
that; it is why Enter keeps the object (question 2 of the review).

## Decisions to write (D1780–D1799)

- D1780 · Whatever ends a composes text, the caret can go past it: the words go on in the last paragraph after a
  floating object, a paragraph is made after a table or a table of contents (widens D1331).
- D1781 · Enter at the end of a paragraph keeps the floating objects that hang from its end where they are.
- D1782 · A click below the end of any text puts the caret at the end; the space for it lies below the lowest object.
- D1783 · The line of an empty paragraph goes below an object the words go above and below.
- D1784 · Backspace after a table of contents joins nothing (as after a table, D1330).
