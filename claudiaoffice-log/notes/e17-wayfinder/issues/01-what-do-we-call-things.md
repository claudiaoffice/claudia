# What do we call things?

Type: grilling
Status: resolved
Blocked by:
Map: [E17 Writing tools](../map.md)

## Question

Which words name the writing tools' notions, and how do they sit beside the approved glossary?

- **Annotator**: the thing that looks at text and marks it. Is that the word, and is it one notion for the language
  detector (whose output never reaches the screen) and the checkers (whose output does)?
- **What an annotator returns**: the stories say "Annotation", which is on the avoid-list of **Remark** ("a note the
  ai leaves at a place in a document that offers no change; a person dismisses it"). Is a checker's mark a Remark
  from a different author, or its own notion? How does it relate to **Proposal** (offered changes) when a spell
  checker offers corrections?
- **"Run of words"**: the glossary's **Run** is a stretch written by one author. What do we call a stretch of words a
  tool marks?
- **Thesaurus**: it answers on request for a selected word rather than marking text by itself. Is it an annotator, or
  a different kind of writing tool sharing the language layer?
- **Writing tool**: is that the umbrella word (the epic's title), and do "word", "language of a word" need entries?

## Answer

Resolved with the owner on 2026-12-01; written into `glossary.md`, new section *Writing tools*.

- **Writing tools** is the umbrella: the epic, and the menu group **View ▸ Writing ▸ Spelling / Readability / Prose /
  Thesaurus**. No glossary entry of its own: every writing tool a person meets is a Reader.
- **Reader** (German UI: *Lektor*): a writing tool a person switches on for herself; it reads her text along with her
  in the text's language and leaves glosses; it changes nothing in the document and only she sees what it leaves.
  Every reader only acts when switched on or asked; the thesaurus is a reader too. Chosen over Checker, Lens (the
  ai's code already has a `Lens` class), Helper, Coach. "Annotator" is not a word people meet.
- **Gloss** (German UI: *Randglosse*): what a reader leaves at a word or several words in a row; a short note,
  sometimes with alternatives; taken or dismissed. Chosen over Finding, Hint, Remark (the ai's, kept as it is).
- **Alternative**: what a gloss offers in place of the marked words, for the thesaurus and for spelling alike;
  taking one is the person's own edit. Not a Proposal: a gloss stays in the person's own view.
- **Prose** reader replaces "style checker" (E17.5), because Style is a glossary notion of its own.
- No new word for "a word or several words in a row"; Run keeps its meaning (one author's stretch).
- The language detector is code only: people never see it.
- "reader" for a person reading a document stays as it is in the interface (owner: the risk of confusion is very
  small).

## Comments

**2026-12-02, in The glasses contract:** the owner renamed Reader to **Glasses** (German *Brille*); Lektor is dropped. Read "reader" above as "glasses".
