# E3.13 slice d, d1: the list of font sources ships with Claudia; Selawik joins the starter set (D1807)

Branch `font-sources-d1` (from `font-sources`), task d1 of slice d. Decisions D1807 (and D1801's reasons, which it
keeps), D1803 (hosts, the 64 MB per family). The server's Get (d2) and the settings (d3) build on this.

## What changed

| Layer | Where | What |
|---|---|---|
| Fonts package | `claudia_fonts/sources/family.py` | `FontSource` (`id`, `name`, `kind`, `version`, `url`, `hosts`, `delivery`), `SourceFamily` (`family`, `source`, `licence`, `files`, `licence_file`, `download_size`), `SourceFile` (`name`, `path`, `size`, `check`), `GetRefused` (`code`: `unreachable`, `not-expected`, `too-large`; `detail`), the `Delivery` protocol. |
| Fonts package | `claudia_fonts/sources/git_tree.py` | `GitTree`: each file from `https://raw.githubusercontent.com/<repo>/<commit>/<path>`, checked by its size and git blob hash. |
| Fonts package | `claudia_fonts/sources/release_archive.py` | `ReleaseArchive`: the archive, checked by size and SHA-256, then `take_out`: only the members the list names, by name, each capped at its listed size; any member outside the archive's folder, a link, a missing or duplicated member, another size, a damaged archive stop it with nothing taken out. zip and tar.gz. |
| Fonts package | `claudia_fonts/sources/lock.py` | `FontSources`: `shipped()` (read once), `from_data()`, `sources`, `find(family)`: the exact name (casefold), else a Word style-linked name ("Open Sans Light", "Roboto SemiBold") without its style words; the source listed first wins. |
| Fonts package | `claudia_fonts/sources/__init__.py` | `get_family(family, download, *, max_bytes=64 MB, on_progress=None)`: refuses `too-large` before any download, then the source's delivery. |
| Fonts package | `claudia_fonts/sources.lock.json` | generated: Google Fonts at `google/fonts@38f49ace70ad` (2026-12-02), 2,043 families, 3,788 font files, 620 KB. |
| Fonts package | `claudia_fonts/starter.py`, `starter.lock.json`, `builtin/selawik/` | a lock entry may be a file inside a release archive (`archive`, `archive_sha256`, `member`, and the member's own `sha256`); `fetch` downloads the archive once, checks it, takes the member out with `take_out` and checks its SHA-256. Selawik 1.01 (Regular, Bold, Light, Semibold, Semilight; OFL.txt from the repository at the tag) joins; the starter set moved to the list's commit (same bytes). |
| Kernel | `claudia_core/stand_ins.py` | `SAME_WIDTHS` has Segoe UI → Selawik (it did not before; the architecture board said "already there"). `layout/src/fonts/stand-ins.generated.ts` regenerated. |
| Layout tests | `layout/tests/setup.ts`, `fonts.ts` | a starter file without a URL (Selawik's) is copied from the shipped `builtin/` folder into the test cache, checked by SHA-256. |
| Script | `scripts/make_font_sources.py` | the maintainer script, below. |

## The lock's format (1)

One object per font source, in the order they answer for a family; one line per family, so a refresh's diff shows
the families that changed. URLs are derived, never stored per file.

* git tree: `repo`, `commit` (40 hex), `hosts`, and per family `family`, `licence` (SPDX), `folder`,
  `files: [[name, size, git blob hash], …]`, `licence_file: [name, size, hash]` (absent when the folder has none:
  Tinos and 9 others). The version is `<repo>@<commit[:12]>`, the source URL `https://github.com/<repo>/tree/<commit>`.
* release archive: `version`, `url`, `sha256`, `size`, `folder` (the archive's top folder, "" for none), `hosts`, and
  per family `files: [[name, size], …]`, `licence_file: [name, size]`; a file is the member `<folder>/<name>`.

## Refreshing it

```
git clone --depth 1 --no-checkout https://github.com/google/fonts /tmp/gfonts      # only with --clone
uv run python scripts/make_font_sources.py --commit <newest google/fonts main> [--clone /tmp/gfonts]
uv run python -m claudia_fonts fetch packages/claudia-fonts/src/claudia_fonts/builtin
```

Without `--clone` the git tree comes from GitHub's tree API (one request) and each `METADATA.pb` from its raw URL;
no font is downloaded. The release archive (the Liberation fonts 2.1.5) is downloaded once. The script also moves
`starter.lock.json` to the commit (URLs, sizes, SHA-256); the fetch then rewrites the built-in collections' records
and any file whose bytes changed. A source that cannot be read stops the script; `--without <id>` leaves it out.

## As run on 2026-12-02

GitHub's API (`api.github.com`) and the Liberation fonts' release file
(`github.com/liberationfonts/liberation-fonts/files/7261482/…`) are refused by this sandbox's proxy, so the list was
made with `--clone` and **`--without liberation`: the shipped list has Google Fonts only.** A maintainer with normal
access runs the script again (same commit) to add the Liberation fonts. Selawik's release zip was reachable and was
fetched and checked as described.

## Assumptions

- Families are the folders `<ofl|apache|ufl>/<name>/` with a `METADATA.pb` and at least one `.ttf`/`.otf` directly in
  them; `static/` instances are not got (the variable fonts are). Licence file: the first of OFL.txt, LICENSE.txt,
  UFL.txt, LICENCE.txt. `METADATA.pb` licences OFL, APACHE2, UFL become OFL-1.1, Apache-2.0, UFL-1.0.
- Style words stripped from the end of a name: Thin, Hairline, (Extra|Ultra|Semi|Demi)Light, Light, Book, Regular,
  Normal, Medium, (Semi|Demi|Extra|Ultra)Bold, Bold, Heavy, (Extra|Ultra)Black, Black, Italic, Oblique, and Extra,
  Ultra, Semi, Demi alone ("Semi Bold"). The exact name is always tried first ("Ultra" is a Google Fonts family).
- An archive member anywhere outside the archive's folder stops a Get, even one the list does not name; a link is
  refused only in a listed member's place.
- The Liberation fonts' hosts are `github.com` and `objects.githubusercontent.com` (where GitHub redirects a release
  file); not verified here, since the download was refused.
- Selawik keeps its release's file names (`selawk.ttf`, …); Light and Semilight are both weight 300 in their OS/2
  table and stay two styles.
- `SourceFile.check` is `None` for an archive member; `FontSource.kind` is its delivery's.
