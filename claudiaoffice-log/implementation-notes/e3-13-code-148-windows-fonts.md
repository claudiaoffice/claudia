# CODE-148: a font that comes with Windows or Office never goes onto a server (D1806)

Branch `font-sources`, 2026-12-01. Bug CODE-148 (size 2), decision D1806 (the owner's answer *a*: a shipped list,
no licence confirmation for other fonts).

## What changed

| Layer | Where | What |
|---|---|---|
| Fonts package | `claudia_fonts/windows.py` | `comes_with_windows(family, data)`: the family is one Windows or Office supplies (`FAMILIES`, a name or a name followed by a space and more: "Segoe UI Semibold") **and** the font's own OS/2 vendor (`VENDORS`) or copyright/trademark notice (`MAKERS`) names Microsoft or a foundry that made fonts for it (Monotype, Linotype, Ascender). |
| Fonts package | `claudia_fonts/adding.py` (and `COMES_WITH_WINDOWS`) | `check_files` leaves such a file out with the code `comes-with-windows`; `add_collection` refuses a collection of only such files with the words of D1806. Every way onto the server passes here: Server settings ▸ Fonts ▸ Add fonts…, Add font… ▸ Add to <server>, Add to server… on a Kept row. |
| Fonts package | `claudia_fonts/testing.py` | `make_font` gains `vendor`, `copyright`, `trademark`, so tests make a "Windows" font without shipping one. |
| Server | `document_fonts/words.py`, `adding.py`, `rows.py`, `methods.py` | `ServerProblem.COMES_WITH_WINDOWS`; `check_font_file` answers `server_problem` and leaves `server` out of `may_go_to`; each row of `fonts_in_document` has `server_problem` for the files the document keeps of the family. |
| Web | `lib/add-font.ts`, `lib/fonts-in-document.ts`, `lib/admin-fonts.ts`, `components/AddFontDialog.vue` | `serverRefusal`: "Add to <server>" is disabled, described (`aria-describedby`) by the reason, and a signed-in default moves to "Only to this document"; `rowActions` gives no Add to server… on such a row; the settings page's check says the same words (`comesWithWindowsWords`, one translated string). |
| i18n | `po/*.po`, `web/public/i18n/*.json`, the GTK client's `.mo` | the one new string, in German too. |
| Specs | `specs/fonts/fonts-add-and-move.feature` | four scenarios (one @core); the scenarios that add a font to the server use the house font Hausschrift Sans instead of Segoe UI (owner, Q30), with their step code. |

## Assumptions (in the patch notes too)

- The family list and the makers are mine, from what Windows 10/11 and Microsoft 365 install; the owner chose the
  rule, not the list. A family Windows or Office supplies that is not listed is not refused.
- "Microsoft" as a family prefix catches Microsoft Sans Serif, Microsoft YaHei and the like.
- A Microsoft-made font that Windows does not supply (Selawik, Cascadia Code: open licences) is not refused, since its
  family is not listed.
- A free font with a listed name and its own notices (a clone) is not refused.
- When the files checked in Add font… may not go to the server and the tab was signed in (so the server was the
  default), the dialog moves the choice to "Only to this document" by itself.
- A family is not moved to the server when any one of its files comes with Windows or Office: nothing goes, the
  document keeps them all (`add_font_to_server` refuses before anything is added, with the same translated words as
  the page; found in review).
- Whether a kept file is such a font is read once per hash and remembered (at most 4096 answers), so
  `fonts_in_document` does not read the kept fonts again at every call.
- The refusal of `add_collection` (Server settings ▸ Fonts with only such files) stays English, like every
  `AddRefused`: the page's check has already said why per file, and its Add button has nothing to add.

## Known limit

A copy of Arial bought from Monotype with a server licence is refused too (its notices are the same); an operator
puts it into a `--fonts` folder, which `check_files` never sees (D1806).
