# Penpot design file

`claudia.penpot` is the design system and screens of Claudia as one Penpot file (import it in Penpot).
`generator/` builds it from the running web app (`node build.mjs out/full.penpot`; needs the server running for text measuring).

Pages: Foundations, Icons, Components, Front page, Dialog components, Styles dialog, Search & replace,
**Workspace foundations**, **Workspace components**, **E6.31 Slides in computes** (the agreed designs of that story),
**Workflow components**, **E16 Corkboard**, **E16 Quiet mode**, **E16 Scrapbook** (the agreed designs of the epic E16
Workflow: decisions D1101 to D1116 in claudiaoffice-log),
**E16 Scrapbook panel** (the scrapbook as a floating panel, D1117: the dock's contents in the Search & replace panel, at
widths being tried out),
**E16 Scrapbook panel, right** (the same panel over History & Chat, at the dock's width: D1120),
**E16 Scrapbook and Search & replace** (Search & replace in the same place, and three ways both can be open),
**E16 Scrapbook, first version** (what the panel holds as built in E16.7: folders, the note's card, search, the ⋯ menu, Undo),
**AI provider components**, **E7.11 Server settings AI**, **E7.11 AI states**, **E7.11 Owners' consent**,
**E7.11 Chat panel** (the agreed designs of E7.11 "Claude as an AI provider"; the SVG mocks are
`claudiaoffice-log/notes/mockups/ai-provider-1` to `-4`).

Notes on the E16 pages:
- The screens of composes and creates take their colours from the App theme that is switched on (Config ▸ Themes ▸ App),
  like the rest of the file; as built they show computes. Switch the theme to see them in composes or creates.
- The toolbar under the menu bar is the one of the Slides screens, as there is no composes or creates toolbar in the file yet.
- Menu entries and key shortcuts are left out on purpose: the shortcuts of D1115 are to be reworked (many clash with existing keys).
- The E7.11 pages show the menu as "Preferences" (the story renames Config in all apps); the other pages still say Config
  until that rename is built. The read-only look of the consent dialog for editors and viewers (screen 3) is shown by
  its words only; the greyed check box is not drawn.
- Panels, docks and the hide handles are drawn in the real chrome of the workspace (the dark History & Chat panel);
  the light docks of the SVG mocks in claudiaoffice-log are the same designs.

To see the boards without Penpot, render them:
`python3 generator/tools/render.py claudia.penpot out/render --page "E16 Scrapbook" --png` writes an SVG and a PNG of
each board at the top of the page (all pages without `--page`; the PNGs need the Playwright of `uv sync` and the
fonts of `web/node_modules`). It draws what this file uses and says what it skipped.

The file is hand-corrected in Penpot, so a rebuild never replaces it. Add new pages to it with
`python3 generator/tools/extend.py out/full.penpot claudia.penpot out/new.penpot "Page" ...`:
it only adds pages, components, text styles and tokens that the file lacks, and leaves everything else as it is.

The ids of the shapes come from the order they are made in, so whatever is new is built after everything that is
already in the file, pages included. A new text style or radius would add a sample to Foundations (built first) and move
every id after it: such tokens are listed in `LATER` (`src/tokens.mjs`) and shown on a page of their own instead.

# Penpot file of the font designs

`claudia-fonts.penpot` holds every font design of Claudia (E3.13, E3.3) and nothing else; `claudia.penpot` is not
changed by it. Built by `node generator/build-fonts.mjs out/claudia-fonts.penpot` (from `generator/`, with the web app
served at `CLAUDIA_URL`, default `http://127.0.0.1:8765/`, for measuring text; a static copy of `web/dist` is enough),
then checked with `node tools/check.mjs out/claudia-fonts.penpot` (and `… render "<page>" out.png` to look at a page).
This file is not hand-corrected yet, so it can simply be built again; once it is, add pages with `tools/extend.py`.

Pages:
- **Fonts · Overview**: every design, the page it is on, its status and its decisions.
- **Fonts in the document (built)**: the notice on opening (D1051), Format ▸ Style ▸ Fonts… as an editor and as a
  viewer, Replace… (D1042, D1052–D1055); the mock-ups 3 and 10 they were built from.
- **Add font & Add to server (built)**: Add font… with the administrator's sign-in, Add to server… (D1056–D1059);
  the mock-up 9.
- **Server settings ▸ Fonts (built)**: the settings page and the check step of Add fonts… (slice f, D1041); the three
  screenshots of slice f; the mock-ups 1 and 2.
- **Get from a font source (agreed)**: E3.13 slice d (D1800–D1806), agreed 2026-12-01 and not built yet: the mock-up 11
  (Get and Get all N in Fonts…, while getting, failures, the history lines, Server settings ▸ Fonts with the switch,
  the space line and Remove collection…).
- **Earlier explorations**: the mock-ups 4 to 8 (not built: board 4's parts went other ways, 5–7 are the "three
  moments" of slice c, out of the g–k build, 8 waits for the owner) and the font banner (`requirements-01`,
  superseded by the notice, D1051).
- **Architecture**: the E3.13 diagrams (slices a + b, f, g–k, the importers' fonts) and E1 architecture 3 (its font
  banner superseded).
- **Fonts · Components**: Fonts / Status, May go, Verdict, Radio, Font notice, Design status, and the Button, Field,
  Icon, Grip, Dialog header, Check box and Input of the main file's library that the screens use.

Every design carries a label: title, status (Agreed & built · Agreed, not built yet · Superseded · Earlier
exploration · As built (screenshot) · Architecture as built · Architecture, font part superseded), its decisions, and
the file it comes from.

What is editable:
- The built screens are made of the tokens (Scheme and App themes switch them) and of components, like the main file
  (`src/fonts.mjs`, from FontsDialog.vue, FontNotice.vue, ReplaceFontDialog.vue, AddFontDialog.vue, MoveFontDialog.vue,
  AdminSignIn.vue, AdminShell.vue, AdminFonts.vue, AddFontsDialog.vue, with the product's English words). The mixed
  colours the stylesheets write as `color-mix(…)` (status words, badges, the notice) are plain colours worked out for
  the light scheme. The text styles they need (`FONT_TYPE`) are added by `extendScale` only in this build.
- The SVG mock-ups and diagrams are brought in as layers by `src/svg-import.mjs`: every rect, circle, line, path and
  text is a Penpot shape with the mock's own colours (not tokens); arrow heads are paths. Families Penpot lacks are
  drawn in stand-ins: Liberation Sans → Arimo, Liberation Serif → Tinos, DejaVu Sans/Serif → Noto Sans/Serif, DejaVu
  Sans Mono → JetBrains Mono. The drop shadow of the banner mock is not brought in.
- `fonts-built-1-page`, `-2-check`, `-3-not-usable` are pictures (file media), not editable.
