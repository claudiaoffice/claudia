# Implementation note: bug eater, batch 9

Written 2026-12-04, branch `batch-9` (from `main` at `6600db7a`, with `backlog` merged in). The owner chose cluster A,
"kept Office files keep what they had", from the prioritised list of the same day, and answered the batch's questions
before the work: CODE-138 in both readers; UX-107 left out with the report saying so; CODE-146 only the text's
language; CODE-149 not in this batch. Decisions D2023 and D2024 (D2025–D2028 reserved and unused). One commit per item,
its message starting with the ID, then one for the review.

| Item | Cause | Why it escaped | Change | Tests seen red |
|---|---|---|---|---|
| CODE-145 | An edited paragraph of a kept docx was written again as plain runs (`_clear_runs`), dropping every run's `w:rPr` | missing test | `_docx_runs`: each character keeps its run's properties, carried over word by word (D2023) | `test_docx_kept_runs.py`: 4 of 4, then 1 more after the review (a retyped word) |
| CODE-147 | A changed style was cleared whole (docx `_clear` dropped `w:rPr`; odt replaced the `style:style`) | missing test | docx keeps `w:lang` and `w:noProof` of a style it rewrites; odt `with_words_of` keeps language and script attributes | `test_kept_style_language.py`: 2 of 2 |
| CODE-134 | `_patch_content` set the words and wrote the style's look on every run: 37.32 pt where the file had 28 pt | missing test | `_pptx_words.write_words`: when the box's look did not change, the runs and paragraphs of the file are kept, word by word (D2023); an empty box's end mark gives new words their size | `test_pptx_kept_words.py`: the size and weight test, then the empty box after the review |
| CODE-105 | Every `w:rPr` was counted, a paragraph mark's too | test passed but wrong | `_formatted_runs` counts only a run's own | `test_docx_losses.py`: the paragraph-mark test |
| CODE-146 | python-docx's template: `w:eastAsia="en-US" w:bidi="ar-SA"`, `themeFontLang` en-US/ja-JP, `proofState` clean | missing test | `forget_the_template` for a new docx only; a kept file is untouched | `test_docx_setup.py`: the fresh-file test |
| UX-107 | Not a bug in the export: an empty container is left out on purpose (D464). The dialog's hint said it was "empty in the file" | spec gap | Hint "They are left out of the file. Export again once they are drawn." (de, xx); the two `@pending` rows are a scenario of their own | the new scenario, odt and Word, against the real server |
| CODE-138 | Both readers knew only the text app's own styles by name; every other style was Body text and a `style` loss | spec gap | `_own_styles.OwnStyles` (D2024): a file style a paragraph uses is a style of the document, based on the text's style of its base, with the font it names | `test_file_styles_import.py`: the two import tests; the kept-odt test was red until the patch named the baseline's styles as it names the text's |

**Shared code.** `claudia_office_io.carried_over` (version 0.2.0, the API snapshot regenerated) is the one matching of
old and new words that the docx and pptx patches use. The link carrying of IEW-01 (`_docx_links`) still matches
character by character, as before.

**Tests changed because the owner's decision changed what is right:** `test_docx.py` ("List Bullet" is now a style of
the document), `test_docx_lists.py` and `test_docx_losses.py` (no `style` loss for it), `test_odt.py` ("Fancy" comes
in as `fancy`), `test_odt_styles.py` (the name clash it guards needs a style no paragraph uses, which does not come in),
`test_docx_lists.py::test_a_style_a_file_has_is_kept_when_only_the_text_changes` (it set the paragraph to Body text
when it meant "only the text changed").

## The code review (`code-review`, two axes)

Fixed:

- **Standards:** the word matching was written twice, in claudia-composes-io and claudia-creates-io, and the pptx copy
  had no length cap. Now there is one, in claudia-office-io. Also: a date in the UX-107 scenario's comment;
  `OwnStyles`' attributes made private.
- **Spec:** single letters were matched, so a word typed over a bold word came out half bold. The matching is now word
  by word: a retyped word takes the look of the word it replaces, as Word does.
- **Spec:** an empty pptx box lost its size.
- **Spec:** a fresh docx wrote an imported "Footer" as "Footer 2", because python-docx's template has a Footer. A
  template style keeps its name only when it carries an outline level or a list. This keeps the old guarantee that a
  custom "Heading 7" does not become Word's heading.
- **Spec:** D2024 now says that the base of a used style comes in too.
- **Gate:** mypy found a reused variable in `odt.py` (harmless, renamed), two missing annotations and three lxml
  typings.

Left, with the reason:

- `_own_style` walks a style chain as `_resolved` does, but stops at a different point. Folding the two would mix two
  rules.
- `_fill_paragraph`'s `looks` is data, not a switch.
- `_Edit` is a plain pair, used in one place.

## Assumptions (the owner may veto)

- A word typed over another takes the look of the first character of the old word (Word's behaviour when typing over a
  selection). A word typed in takes the look of the character before it, or at the start of the paragraph, of the one
  after it.
- An odt style comes in under its decoded name (`Text_20_body` is "Text body"). A file whose internal name does not
  survive decoding and encoding again (`P_Custom` → `P_5f_Custom`) gets a new style of that name when an edited paragraph
  is written. LibreOffice never writes such names.
- CODE-146 removes `w:themeFontLang` whole, its Latin `en-US` too. Word then takes the theme's languages from the
  document's defaults.
- Only the font of a file's own style is read, as for the built-in ones (D2024, "Not read").

## Found (proposed for the tracker; not entered, the owner decides)

| Size | What | How known |
|---|---|---|
| 3 | pptx: typing into a box with a field (a slide number) writes the field as plain words, without a loss. It did so before this batch too | read (spec review) |
| 3 | odt: a `text:h` whose own style has no outline level stays a heading of its level and drops its style without a `style` loss | read (spec review) |
| 3 | odt: an internal style name that does not survive decoding (see the assumptions) gets a second style on a patched export | read |

## What was run

- Every test of claudia-composes-io, claudia-creates-io and claudia-office-io; the whole Python suite once before the
  review (one server test failed only because the gate caught a file mid-edit; green on its own).
- The gate (`check_debt.py`) on the last commit: clean, but the Linux client's tests were skipped because no Python 3.12+
  client environment is set up here.
- `./run-e2e.sh core --no-setup`: the `@core` specs passed (1377 s). The steps that are not automated yet and the LaTeX
  font missing on this server were skipped, as before this batch.
- The UX-107 scenario in Chromium against the real server and web app (2 passed).
- The 21 docx and odt of `test-documents`: each read, patched with no change, and written new without an error. Only
  `docx/lists` ("List Bullet", "List Number") and `odt/page-and-styles` ("Marker") bring styles of their own.

## What could not be run

- Word, PowerPoint and LibreOffice opening the patched files: the properties were checked in the XML only.
- Firefox for the UX-107 scenario (CI's job), and the GTK and Neutralino clients (no client code changed).
