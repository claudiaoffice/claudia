# Research 06: language in imported and exported files

Ticket: [06 Language in imported and exported files](../issues/06-language-in-imported-and-exported-files.md) ·
Map: [E17 Writing tools](../map.md) · Related: E9.27, D912, D915, D454, D461 · Researched 2026-12-01

Question: what `.docx`/`.odt` (and `.pptx`/`.odp`, `.xlsx`/`.ods`) record about the language of text and about
proofing, what Claudia reads and writes today, and what a round trip loses.

## 1. What the formats record

### OOXML WordprocessingML (.docx)

| What | Where | Granularity | Source |
|---|---|---|---|
| `w:lang` with three attributes: `w:val` (Latin text), `w:eastAsia` (East Asian), `w:bidi` (complex script) | any `w:rPr`: run, paragraph mark, style, `w:docDefaults/w:rPrDefault` | document default, paragraph style, character style, run | [docx4java ECMA-376 lang][lang] |
| Absent attribute: language of that class found from the content by any method; absent element: inherited through the style hierarchy | | | [lang] |
| Value type `ST_Lang`: a language–country pair (`en-CA`) or a hex language ID | | | [ST_Lang][stlang] |
| `w:noProof` (on/off): spelling and grammar errors of the run are not reported; inherited through the style hierarchy | any `w:rPr` | style, run | [noProof][noproof] |
| `w:proofErr` (`spellStart`/`spellEnd`/`gramStart`/`gramEnd`): anchors marking errors found at the last check | inside `w:p` | range in a paragraph | [ProofError][prooferr] |
| `w:proofState` (spelling/grammar `clean`/`dirty`), `w:themeFontLang` | `settings.xml` | document | seen in test files (below); not fetched from the spec |

Not in the file: custom dictionaries are the user's (Word lets a dictionary be tied to a language, but the support
page says nothing of keeping it in the document) [custom-dict][dict]; "Ignore All" is a list that Word's object
model clears per application (`Application.ResetIgnoreAll`), with no element for it in WordprocessingML that I found
[ResetIgnoreAll][ignore]. Word's UI: "Mark selected text as" a language, and a "Do not check spelling or grammar"
box in the Language dialog [Word multi-language][wordlang] (that box is `w:noProof`).

### OOXML DrawingML (.pptx text, and text boxes in .xlsx/.docx drawings)

`a:rPr` carries `lang` and `altLang` (both `ST_Lang`), `noProof`, `dirty`, `err` (proofing state saved so the next
open needs no full check) and `smtClean` [DrawingML RunProperties][drawrpr]. Granularity: run, and the defaults of
list levels in masters/layouts. No eastAsia/bidi split; no document default.

### ODF 1.3 (.odt, .odp, .ods)

All on `style:text-properties`, so on any style that has text properties: default style, paragraph style
(common or automatic, i.e. a paragraph's own), text (character) style and automatic span style, cell style.
Section numbers from ODF 1.3 Part 3 [ODF13][odf]:

| Attribute | Applies to | § |
|---|---|---|
| `fo:language`, `fo:country`, `fo:script` | Latin ("western") characters; each "may be ignored" without its partner | 20.202, 20.188, 20.222 |
| `style:language-asian`/`-complex`, `style:country-asian`/`-complex`, `style:script-asian`/`-complex` | Asian / complex-script characters | 20.302–303, 20.256–257, 20.356–357 |
| `style:rfc-language-tag`, `-asian`, `-complex` | RFC 5646 tag, only when fo:language/script/country cannot express it | 20.343–345 |

- The spec says these XSL-derived attributes do not take `none` or `inherit` [odf] — yet LibreOffice writes
  `fo:language="zxx" fo:country="none"` / `fo:language="none"` for "no language" (seen in the repo's test files,
  and what D454 records). `zxx` (ISO 639 "no linguistic content") is how ODF files say "do not check".
- I found **no ODF attribute for no-proofing** in the language sections of Part 3; ODF's only means is the
  `zxx` language. No ODF element for custom dictionaries or ignored words.
- LibreOffice's precedence: selected text (direct or character style) over paragraph style over document
  language [LO language_select][lohelp].

## 2. What Claudia keeps today

The model: one language per text (`TextModel.language`, D915) or per presentation (D917); a `Run` is only
`length`/`author`/`via` (`packages/claudia-core/src/claudia_core/paragraphs.py:42-47`), so nothing finer than the
document can hold a language. Computes has no document language.

**ODF shared module** `packages/claudia-odf-io/src/claudia_odf_io/language.py`
- `NO_LANGUAGE = ("zxx", "none")` (l.19); `language_from_parts` builds a BCP 47 tag from language/script/country
  (l.26-39); `parts_of_language` splits it, dropping variants (l.42-52).
- `default_style_xml` writes only `fo:language`/`fo:script`/`fo:country` on the paragraph-family default style
  (l.55-65); `read_language` reads only those three from it (l.79-87).
- `patch_language` sets only the three `fo:` attributes and writes `none` for a script/country that went away; it
  keeps everything else in the element (asian/complex attributes) (l.90-120). Used by odt and odp.

**docx** `packages/claudia-composes-io/src/claudia_composes_io/_docx_setup.py`
- Reads `w:docDefaults/w:rPrDefault/w:rPr/w:lang/@w:val` only (l.96-106, `_tag` l.128-133; `zxx` = none).
- `write_language` sets only `w:val` (`zxx` for none) and leaves `w:eastAsia`/`w:bidi` as they were (l.168-192).
  A fresh file comes from python-docx's template, so it says `w:eastAsia="en-US" w:bidi="ar-SA"` and
  `w:themeFontLang w:val="en-US" w:eastAsia="ja-JP"` and `w:proofState spelling="clean" grammar="clean"`
  whatever the text's language (checked in the installed template).
- Called on export (`docx.py:118`) and on a patch when the language changed, owning `word/styles.xml`
  (`docx.py:220-222`).

**odt** `_odt_setup.py:116-125` reads the default style through `language_from_parts`; `odt.py:657` writes it;
`odt.py:1309` patches it.

**pptx/odp** (D461) `packages/claudia-creates-io/src/claudia_creates_io/pptx_setup.py:124-140`: a fresh pptx gets
`lang` on every run; import takes the language most runs say; a kept pptx keeps its runs' `lang`
(`pptx.py:282-284`). odp uses the shared ODF module (`odp.py:643-646`, `1059-1064`).

**xlsx** text boxes are written with a fixed `lang="en-US"` (`packages/claudia-computes-io/src/claudia_computes_io/xlsx_boxes.py:57`).
Nothing reads or writes a language for ods/xlsx cells.

**Not read or written anywhere** (grep over `packages/*/src`): `w:noProof`, `w:proofErr`, `w:proofState`,
`w:themeFontLang`, `w:eastAsia`/`w:bidi` values, `style:language-asian`/`-complex`, `style:rfc-language-tag`,
`a:rPr/@altLang`, `noProof`, `dirty`, `err`; style-level or span/run-level language in docx/odt.

### Test documents (`test-documents/`)

- docx: only the document default, e.g. `docx/page-and-styles/source.docx` `w:lang w:val="de-DE" w:eastAsia="en-US"
  w:bidi="ar-SA"`; `docx/boxes/source.docx` and `docx/pictures/source.docx` `w:val="zxx"` (Claudia-written).
  No run- or style-level `w:lang`, no `w:noProof`, no `w:proofErr` in any of them.
- odt: `odt/page-and-styles/source.odt` `fo:language="de" fo:country="DE"`; LibreOffice-made ones carry
  `style:language-asian="en"`/`-complex="ar"` next to `en`/`US`; `odt/boxes` has `fo:language="none"`.
- odp/ods (LibreOffice): `en`/`US` with `language-asian="zh"`, `language-complex="hi"`; odp has 36 style-level
  `fo:language` in `styles.xml` and some in automatic styles in `content.xml`.
- pptx: `pptx/picture-and-language/source.pptx` mixes `lang="en-US"` and `lang="de-DE"` on runs.
- So no fixture exercises a mixed-language docx/odt text or a no-proofing range.

## 3. What a round trip loses today

Two paths: a *fresh* export from the model, and a *patch* of a kept file (D217, D456: only what changed is rewritten).

| Recorded in the file | docx fresh | docx patch | odt fresh | odt patch |
|---|---|---|---|---|
| Document default (Latin) | kept | kept | kept | kept |
| eastAsia/bidi, asian/complex default | lost (template values) | kept | lost | kept |
| Paragraph-style language | lost | kept until that style changes: `_clear` drops the whole style `w:rPr` (`_docx_styles.py:160-171`) | lost | kept until that style changes: the whole `style:style` is replaced (`odt.py:1337-1345`) |
| Run/span language, `w:noProof` | lost (import reports every `w:rPr` as `formatting`, `docx.py:627-638`) | kept in untouched paragraphs; **lost in any edited paragraph**: `_clear_runs` removes every text run with its `w:rPr` (`docx.py:311, 332-341`) | lost (import counts styled spans as `formatting`, `odt.py:475`) | mostly kept: `set_text` edits only the characters that differ (`claudia-odf-io/.../paragraph.py:530-547`); a restyled paragraph loses its automatic paragraph style (`odt.py:1233-1234`) |
| `w:proofErr` / `w:proofState` | not written / template says `clean` | `proofErr` in an edited paragraph removed (not a run); `proofState` kept | n/a | n/a |

pptx: run `lang` kept in a kept file, flattened to one language in a fresh one (D461). odp: default only.

A Word user notices a lost run language as different red underlines (and a different hyphenation once Word
hyphenates); a lost `w:noProof` as underlines on names, code or citations they had silenced. A LibreOffice user
sees the same for a lost span `fo:language="zxx"`.

## What this means for the decision

- **Granularity is the core gap.** Both formats hold language at four levels (document default, paragraph style,
  character style, run/span); the model holds one. Any per-paragraph-style language (E9.27) or per-run language
  needs a model place before import/export can carry it; until then the patch path is what preserves it, and only
  for untouched paragraphs (docx) or untouched characters (odt).
- **The docx edit path is the biggest silent loss**: editing one word of a paragraph drops every run property of
  that paragraph, including `w:lang` and `w:noProof`. odt's character-diff approach does not have this problem. Not
  reported as a loss today when it happens on a patch.
- **No-proofing has two encodings**: OOXML has a separate flag (`w:noProof`, `a:rPr/@noProof`) orthogonal to
  language; ODF only has the `zxx` language. Mapping one to the other is lossy in one direction (docx run "German,
  no proof" → odt `zxx` loses "German"; that also turns off hyphenation in LibreOffice, a guess, unverified).
  Claudia already uses `zxx` to mean "no language" (D454), which conflates "unknown" with "do not check".
- **Script classes**: OOXML and ODF both split the language by script (Latin / East Asian / complex). A design that
  takes "any further language, including one without spaces" (map) has to decide whether the model keeps one tag per
  range or three per style; the files want three. Fresh docx export currently writes template values (`en-US`,
  `ar-SA`, `ja-JP`) for the two Claudia does not set.
- **Custom dictionaries and ignored words are not in either format**, so a "document dictionary" (like E9.27's
  hyphenation exceptions, which the story wants "kept in the document") would be Claudia-only data: it needs a home
  in the file (custom part / settings) that Word and LibreOffice ignore, and it will not reach a Word or LibreOffice
  user. Trade-off: fidelity of Claudia↔Claudia round trip vs. nothing visible in other suites.
- **Proofing state** (`w:proofErr`, `w:proofState`, DrawingML `err`/`dirty`) is a cache of the last check. Fresh
  docx export claims `clean`; with real spell checking that claim would be false for Word, which may then skip
  re-checking (unverified). Dropping `proofErr` in edited paragraphs is harmless to the user only if Word re-checks.
- **Cost of keeping vs. modelling**: keeping unknown run properties in docx edits (diff-based, like odt) would fix
  most round-trip loss without any model change; modelling per-range language is needed only if Claudia's own tools
  (spell check, hyphenation per E9.27, PDF `Lang`) must act on it.

## Open uncertainties

- Whether Word re-checks a document whose `w:proofState` says `clean` but has no `w:proofErr`; and whether a
  missing `w:eastAsia`/`w:bidi` changes Word's behaviour for Latin text (spec: determined automatically).
- Whether Word persists "Ignore All" anywhere in a docx (only community answers seen, which say no for grammar;
  the `ResetIgnoreAll` page does not state the scope). The docx4java ECMA pages for `proofState` could not be fetched.
- How LibreOffice imports `w:noProof` (as `zxx`? dropped?) and exports `zxx` spans to docx (as `w:noProof`, as
  `w:lang w:val="zxx"`, or both); needs a test with a real LibreOffice.
- Whether LibreOffice hyphenates `zxx` text; whether `style:rfc-language-tag` is written by LibreOffice for tags
  like `sr-Latn-RS` (Claudia writes `fo:script` instead).
- Spreadsheets: SpreadsheetML cells were not researched (no `lang` seen); ods cell styles can carry `fo:language`
  but Claudia neither reads nor writes it.
- ODF Part 3 was read for §20 only; §19.236 (`fo:language` on index/bibliography configuration) and the datatype
  §18.3.17 (whether `zxx` is a valid `languageCode`) were not read.
- Hyphenation exceptions (E9.27): neither format was checked for a document-level exception list; Word and
  LibreOffice are assumed to keep them in user dictionaries (unverified).

[lang]: https://webapp.docx4java.org/OnlineDemo/ecma376/WordML/lang.html
[stlang]: https://webapp.docx4java.org/OnlineDemo/ecma376/WordML/ST_Lang.html
[noproof]: https://webapp.docx4java.org/OnlineDemo/ecma376/WordML/noProof.html
[prooferr]: https://learn.microsoft.com/en-us/previous-versions/office/developer/office-2010/cc799006(v=office.14)
[drawrpr]: https://learn.microsoft.com/en-us/previous-versions/office/developer/office-2010/cc883455(v=office.14)
[dict]: https://support.microsoft.com/office/add-or-edit-words-in-a-spell-check-dictionary-56e5c373-29f8-4d11-baf6-87151725c0dc
[ignore]: https://learn.microsoft.com/en-us/office/vba/api/word.application.resetignoreall
[wordlang]: https://support.microsoft.com/word/troubleshoot-checking-spelling-and-grammar-in-multiple-languages
[odf]: https://docs.oasis-open.org/office/OpenDocument/v1.3/cs01/part3-schema/OpenDocument-v1.3-cs01-part3-schema.html
[lohelp]: https://help.libreoffice.org/latest/gu/text/shared/guide/language_select.html
