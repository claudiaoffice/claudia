# The print preview narrows the menus and keeps its pages (UX-103, D1760–D1762)

Branch `ux-103-print-preview-menus`. The bug: while File ▸ Print… showed the pages, the menus still offered every
action, and choosing one (Insert ▸ Text Box) ran it; another person's changes also flowed into the open preview. Spec:
`specs/menus/print-preview.feature`, approved by the owner 2026-12-01; steps `tests/e2e/specs/test_print_preview.py`.

## What was built

**The menus (D1760), web only; the shells follow the page.**

* `web/app/lib/fits/facts.ts` — a fact `previewing` and a reason `preview`, first in `REASONS`.
* `web/app/lib/fits/conditions.ts` — `ALSO_IN_PREVIEW` (`preview: also in the print preview`, the workbook's marker on an
  entry that stays; always holds) and `NOT_IN_PREVIEW` (holds unless previewing; never written in the workbook),
  `previewWords` ("Not while the print preview is open.", said once here, as `lookOnlyWords` is).
* `web/app/lib/fits/judge.ts` — a rule without the marker gets `NOT_IN_PREVIEW` as well.
* `web/app/lib/menus/use-menus.ts` — `AppFacts.previewing`; the three workspaces pass their `printing`.
* `clients/contract/src/claudia_menus/manifest.py` — `IN_PREVIEW`, `ANYONE_IN_PREVIEW` on File ▸ Print…, Close, Quit,
  View ▸ Dark Mode, Preferences (Shortcuts, AI…, every App Language entry) and Help (Ask ai…, How Do I…?, Documentation,
  About); `notes/claudia-menus.xlsx`, column "Fits when", the same rows, and the three rows of the macOS app menu.
  Generated again: `web/app/lib/menus.generated.ts`, `clients/neutralino/src/generated/menu.*.json`.
* `clients/contract/fixtures/menu-collapse.json` — the File menu in the preview, run by the page, the Linux shell and the
  Windows and macOS shell.

**The frozen pages (D1761).**

* `web/app/lib/print/frozen.ts` — `markOf` and `movedSince` (a step after the mark that someone else made; for a viewer,
  any new revision), `copyOf` (a JSON copy of what the server sent).
* `web/app/lib/print/source.ts` — `PrintSource.freeze()` and `moved()`; each source keeps a `shallowRef` of what it froze:
  the content it lays out, and her page, layout, language and sheet setups, which her own changes update (and send);
  `watched()` returns only those once frozen, so another person's step does not lay the pages out again. computes keeps
  one copy of the workbook per request of the bar (`frozenWorkbook`), the chart pictures inside it, and puts her sheet
  setups on it each time.
* `web/app/components/PrintPreview.vue` — `source.freeze()` when it is set up; the note in its `role=status` region.

**No change while it is open (D1762).**

* `web/app/lib/base-session.ts` — `setPrintPreview(open)`; `refusedInPreview` on the one request path (`call`), before
  the viewer's refusal. `PRINT_CHANGES` and `HISTORY_MOVES` are the two lists it reads.
* `web/app/lib/print/use-print.ts` — `usePrint(session, then)` tells the session when the preview opens and closes.

**Words.** Four new strings, German translated (`po/de.po`), the pseudo-locale, the `.mo` files and the web catalogues
generated again.

## Tests

* Unit (vitest): `assemble.test.ts` (the preview against a small definition, and the agreed list against the real
  definitions of the three apps), `use-menus.test.ts`, `print-preview-session.test.ts` (the request path),
  `print-slides.test.ts` and `print-sheets.test.ts` (the frozen sources), `print-slides.test.ts`'s `usePrint`.
* Shells: the new collapse case in `tests/test_menu_collapse.py` and `clients/neutralino/tests/menu-actions.test.ts`.
* End to end: the 15 scenarios of the feature, in Chromium, all pass.

## Two bugs fixed on the way

* **CODE-138** — `web/app/lib/session.ts`: a `cells` event grows its sheet's size (`SheetInfo.rows`, `cols`), which
  printing reads; a new sheet printed nothing until it was opened again. Test: `print-sheets.test.ts`.
* **UX-105** — `web/app/components/PrintPreview.vue`: the preview leaves Escape to an open menu (it listens on the window
  in the capture phase, before the menu). Scenario: "Escape closes an open menu first, and the preview only after".

## What I left as it was

* The note uses the preview's `.note` style (a light pill), as the other notes of the preview do.
