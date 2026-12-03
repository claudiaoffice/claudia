---
id: D1807
title: "The list of font sources ships with Claudia; each source is got and checked the way it provides its fonts"
status: current
applies-to: all
date: 2026-12-02
round: "Get open fonts from font sources (E3.13 slice d, branch font-sources)"
supersedes: [D1801]
superseded-by: []
---

# D1807 · The list of font sources ships with Claudia; each source is got and checked the way it provides its fonts

**Settled by the owner on 2026-12-02 (Q31, Q34–Q39), superseding D1801.** What the owner wants is a simple way for people
to get their fonts, from several font sources that provide their fonts in different ways. The Liberation fonts,
LibreOffice's standard fonts, stay a font source.

* **The list ships with Claudia** (`claudia-fonts`, beside `starter.lock.json`), as D1801 said and for its reasons: no
  key per server, nothing unpinned, no central service. A maintainer script writes it; new families arrive with a
  release.
* **A font source** in the list has the name people see ("Google Fonts", "the Liberation fonts"), its **delivery
  kind**, its pinned version (a commit or a release tag), the hosts the server may reach for it (D1803) and its
  families, each with its licence and files. The font collection a Get adds records the source and that version
  (D1804).
* **Delivery kinds**, each one adapter of `claudia_fonts.sources` with the same interface (a family of the list and a
  download function in; the checked font files, or a refusal with its reason, out), and one reader in the maintainer
  script:
  * **git tree** (Google Fonts, `github.com/google/fonts`, every family under `ofl/`, `apache/`, `ufl/`): font files at
    a pinned commit, each checked by its size and git blob hash, which the script reads from GitHub's tree without
    downloading the fonts (D1801's reasons stand).
  * **release archive** (the Liberation fonts 2.1.x: Liberation Sans, Liberation Serif, Liberation Mono; Liberation
    Sans Narrow, a separate older project, stays out): the archive at a fixed release tag, checked by its SHA-256,
    which the script records after downloading it once; on Get only the files the list names are taken out, by name
    (no path from the archive is used, each file size-capped, anything unexpected stops it), the rest is discarded.
    D1803's limits count the archive's size.
  * A further kind (for instance npm packages, which hold only WOFF/WOFF2) is a new adapter and reader; nothing else
    changes. The server's part (`font_getting.py`: register, thread, limits, the font collection) knows no kind.
* **A family two sources have:** the source listed first answers; Google Fonts is listed first.
* **The starter set** moves to the same `google/fonts` commit when the script runs; **Selawik** joins it from its
  release archive (checked by the archive's SHA-256, when the maintainer fetches, never while the server runs).
* **No Microsoft font, ever** (as D1801 said; D1806 for the server's own check).

**Turned down:** dropping the Liberation fonts (one way of checking would have been simpler, but they are LibreOffice's
standard fonts, D1801's own promise); Fontsource (WOFF only), Font Squirrel (licences differ per font, versions not
pinned), Adobe Fonts (not downloadable to a server) for now.
