---
id: D1855
title: "The installers bring the German and English language packages, and a server reads their data on first use"
status: current
applies-to: all
date: 2026-12-06
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1855 · The installers bring the German and English language packages, and a server reads their data on first use

**The Docker image, the Debian package and the Windows installer carry the German and English packages, built when
the image or installer is built (`python -m claudia_language build`), in a `languages` folder of the installation
(`/app/languages`, `/opt/claudia/languages`, `{app}\languages`). The installation names that folder to its server with
`CLAUDIA_LANGUAGES_DIR` (the image and the Debian launchers; on Windows the client sets it from `packaged.json`) or
`--languages` (the Windows service). The server's folder is `--languages`, else `$CLAUDIA_LANGUAGES_DIR`, else
`STATE_DIR/languages`. At start a server checks each package's description, its notices and that its dictionary
files are there; it reads the dictionary, the thesaurus and the frequencies the first time each is asked. A file that
turns out damaged raises `PackageError`, naming it, on that question and every one after it.** The downloaded sources
stay out of the installation. OpenThesaurus is therefore pinned when the image or the installer is built (D1853), not
when a server is installed.

**Notes.** The owner's answers of 2026-12-06: prebuilt packages in the installers, over the server building them at
install or carrying only the language of the installer; and reading on first use, over reading in the background or
at start, once measured: reading both packages at start took about 14 s (German 5.6 s, English 8.6 s) and peaked near
360 MB, and every desktop app starts a server of its own. Checking both at start takes 0.24 s; the first spelling
question in German about 0.4 s. Supersedes D1852 in part: a server no longer reads every part of a package at start,
so a damaged file in it is named on first use, not in the start-up banner (a missing file still is). The packages add
about 31 MB to each installation. A Windows service installed before keeps its own `claudia-service.xml` on an update,
without `--languages`. Detail: `notes/e17-9-architecture.md`.
