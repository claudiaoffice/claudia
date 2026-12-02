# Personal dictionary and "ignore"

Type: grilling
Status: resolved
Blocked by: 07
Map: [E17 Writing tools](../map.md)

## Question

When a person says "this word is right" (a name, a term of her field) or "ignore here", where is that kept: with the
person (her client, across documents), in the document (shared with co-authors, like E9.27's own hyphenations), or
on the server (an administrator's word list for an organisation)? Which of these exist, how do they combine, and
what happens to a document's words on export and import (Word's custom dictionaries)?

## Answer

Resolved with the owner on 2026-12-02. Glossary gained **Document-specific dictionary**.

1. **Dismissing a gloss** is remembered per person per document, in her part of the document: only those words at
   that place; it lapses when the words change.
2. **"Ignore in this document"**: a private word list per person per document; nobody else is affected.
3. **Document-specific dictionary**: words right for everyone working on the document, kept in it and shared;
   extends E9.27's own hyphenations into one list (a word may carry its hyphenation); owners and editors edit it,
   viewers read it.
4. **A personal dictionary across her documents** is about the person: it waits for the vault (out of scope); no
   interim list in the client.
5. **A server's word list**: added by the server's administrator, installed like the dictionaries; about the server,
   not a person.
6. **Export**: the document-specific dictionary travels only in .claudia files (Word and LibreOffice keep such words
   per user, so nothing is lost for the file's reader; not listed in the export report); private lists never leave
   the document.
7. **Order of the per-person filter** (The glasses contract, point 6): server's word list, document-specific
   dictionary, her private ignores, her dismissals.

## Comments

**Owner, 2026-12-02** (in How glosses look in composes): point 1 revised: switching a pair of glasses off and on again in
a document brings back every gloss she dismissed with it; "Ignore in this document" and the document-specific
dictionary stay.
