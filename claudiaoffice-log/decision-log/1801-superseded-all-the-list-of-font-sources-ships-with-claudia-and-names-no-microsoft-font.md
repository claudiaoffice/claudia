---
id: D1801
title: "The list of font sources ships with Claudia, pinned to one commit and checked by size and git's hash; it names no Microsoft font"
status: superseded
applies-to: all
date: 2026-12-01
round: "Get open fonts from font sources (E3.13 slice d, branch font-sources)"
supersedes: []
superseded-by: [D1807]
---

# D1801 · The list of font sources ships with Claudia, pinned to one commit and checked by size and git's hash; it names no Microsoft font

**Superseded by D1807 (2026-12-02):** the Liberation fonts and Selawik ship their fonts only inside release archives,
so "checked by git hash" could not hold for every source; the owner wants several font sources, each got in the way it
provides its fonts.

**Settled by the owner on 2026-12-01 (grilling Q2, Q4, Q11, Q18).**

* **What is in it:** Google Fonts (every family under `ofl/`, `apache/` and `ufl/` of `github.com/google/fonts`) at
  one pinned commit, and the Liberation fonts from their release. Per family: its name (from `METADATA.pb`), its
  licence, and per file the path, size and git blob hash. At commit `3be84ec` (2026-11-30): 2,068 families in 3,835
  files, about 1–1.5 MB of JSON.
* **Shipped, not fetched.** The list is a file of `claudia-fonts`, beside `starter.lock.json`. The alternatives were
  Google's Developer API (a key per server, no checksums, files that change), GitHub's tree at run time (which commit,
  60 requests an hour) and a list Claudia publishes (a central service every server depends on, against the vision).
  New families arrive with a Claudia release.
* **Checked by size and git's blob hash** (SHA-1 over `"blob <size>\0"` and the bytes), which the maintainer script
  reads from GitHub's tree of the commit without downloading the fonts. The alternative, SHA-256 from downloading every
  file once (several GB at each refresh), was turned down: forging a git hash would need a colliding file inside
  `google/fonts` at the pinned commit and a broken TLS connection, and the catalogue's own check still reads the font.
  The server computes SHA-256 of what it got, as of every font (catalogue, pins, WOFF2 names).
* **One commit for Claudia.** When the script runs, the starter set (`starter.lock.json`) moves to the same commit.
  **Selawik**, the same-width stand-in for Segoe UI that slice a could not ship, joins the starter set.
* **No Microsoft font, ever, in the list or on a server.** Fonts that come with Windows or Office (Calibri, Segoe UI,
  Aptos) may not be copied to a server or converted to other formats (Microsoft's font redistribution FAQ); the
  "Core fonts for the Web" (Arial, Times New Roman, …) may only be passed on as the original installers, unchanged.
  Getting them onto a person's own computer is E3.16; a person may still keep one in her own document where its
  embedding bits allow (D1048).

**Refines D93** (the starter set through a lockfile) and D701 (pinned files): this list is the one pinned file kind
checked by git's hash.
