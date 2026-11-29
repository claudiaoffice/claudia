---
id: D1438
title: "What a person writes with # to point at a thing is a reference: ChatReference names, the stored form stays [#name](thing:id)"
status: current
applies-to: all
date: 2026-11-29
round: "The remaining renames of E1.18 (branch e1-18-remaining-names)"
supersedes: []
superseded-by: []
---

# D1438 · A tag in the chat is a reference

The glossary says **Reference**: words in a text or in the chat that point at a thing (`_avoid_: link, field,
cross-reference, tag`). E5.20 and D551 called the same words "tags in the chat". The owner agreed (2026-11-29) on four
points; this decision is their record.

1. **Names carry the prefix `ChatReference`** where a bare `Reference` would be read for a formula's cell reference, a
   named range or the menu entry "Reference in Chat": `ChatReference`, `encodeChatReference`, `splitChatReferences`,
   `chatReferenceIds`, `insertChatReference`, `withChatReference`; the module `web/app/lib/tags.ts` is
   `chat-references.ts`; `taggableThings()` is `thingsToReference()`; the segment and piece type `'tag'` is
   `'reference'`; the CSS classes and ids `.tag`, `#tag-list`, `tag-option-N` of the chat are `.chatReference`,
   `#chat-reference-list`, `chat-reference-option-N`.
2. **The stored form stays `[#name](thing:id)`.** The server and the ai never parse it, a stored message is
   not changed, and no migration is needed.
3. **Five UI strings** say "reference" (German: "Verweis"): the click hint (`Click something in the document to write a
   reference to it.`), the label of the name field in Name & describe…, and the three menu texts of Edit ▸ Reference in
   Chat, Back and Rename Slide…. The owner's menus workbook (`claudia-menus.xlsx`, sheet Menus, cells G23 and G69) was edited with them; G69
   no longer lists "a reference" again in its brackets.
4. **Only this word.** The document's *keyword* (the front page's words, still `tags` in the stored manifest and in the
   code), *proposal* and *line* → *branch* are other slices.

**Kept, because they are other things:** the presence name tag next to a colleague's selection (`name-tag.ts`,
`.outline .tag`, `.other .tag`, `size-tag`, `dragTag`), `tagOf` and `semanticTag`, BCP 47 language tags (`isLocaleTag`,
`po/<tag>.po`), XML and HTML tags, Gherkin tags, the authentication tag of an encrypted block, the help topics' `tags:`
front matter, and the document keywords.

**Guarded.** `tests/test_glossary_words.py` has two new guards. In the files that are only about references in the chat
(`CHAT_REFERENCE_FILES`, 17 files; the test `test_the_scoped_files_exist` fails when one is renamed away) every word that
begins with "tag" is refused, except a Gherkin tag. Everywhere else only what says the notion is refused: a "tag" within
sixty characters of "chat", `splitTags`, `encodeTag`, `insertTag`, `withTag`, `tagId`, `taggable…`, `tagName(`, `tag-list`,
`tag-option`, `chat-tag` and "write a tag for". A test of the guards (`test_the_reference_guards_know_what_they_mean`) names
what each one must refuse and what it must let pass.
