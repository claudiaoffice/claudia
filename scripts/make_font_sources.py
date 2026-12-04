"""Write the list of font sources that ships with Claudia (``claudia_fonts/sources.lock.json``, D1807).

    uv run python scripts/make_font_sources.py --commit <google/fonts commit>
    uv run python scripts/make_font_sources.py --commit <sha> --clone ~/src/google-fonts   # the tree from a clone

One reader per delivery kind:

* **git tree** (Google Fonts): GitHub's tree of the commit (recursive) gives every file's path, size and git blob hash
  without downloading a font; each family's ``METADATA.pb`` (small) gives its name and licence. With ``--clone`` the
  same comes from a local clone of ``google/fonts`` that has the commit (``git ls-tree``), for when the API is out of
  reach or rate-limited.
* **release archive** (the Liberation fonts): the archive is downloaded once; its SHA-256, its size and the members of
  each family are recorded.

The starter set (``starter.lock.json``) moves to the same commit: its files' URLs, sizes and SHA-256, which
``python -m claudia_fonts fetch`` checks; fetch the starter set into ``claudia_fonts/builtin`` afterwards. A source
that cannot be read stops the script, unless ``--without <id>`` leaves it out of the list on purpose.

Maintainer tool, not shipped; tests give it recorded answers (``tests/test_make_font_sources.py``).
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Protocol
from urllib.parse import unquote

from claudia_file_writer import FetchError, download, write_atomically
from claudia_fonts.sources.git_tree import GitTree
from claudia_fonts.sources.lock import LOCK_FILE, FontSources
from claudia_fonts.sources.release_archive import take_out

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "packages" / "claudia-fonts" / "src" / "claudia_fonts"
MAX_DOWNLOAD = 64 * 1024 * 1024
Download = Callable[[str], bytes]

GOOGLE_FONTS = {
    "id": "google-fonts",
    "name": "Google Fonts",
    "repo": "google/fonts",
    "roots": ("ofl", "apache", "ufl"),
    "hosts": ["raw.githubusercontent.com"],
}
LIBERATION = {
    "id": "liberation",
    "name": "the Liberation fonts",
    "version": "liberation-fonts 2.1.5",
    "url": "https://github.com/liberationfonts/liberation-fonts/files/7261482/liberation-fonts-ttf-2.1.5.tar.gz",
    "folder": "liberation-fonts-ttf-2.1.5",
    # github.com answers with a redirect to where GitHub keeps release files
    "hosts": ["github.com", "objects.githubusercontent.com"],
    "licence": "OFL-1.1",
    "licence_file": "LICENSE",
    # Liberation Sans Narrow, a separate older project, stays out (D1807)
    "families": {
        "Liberation Sans": "LiberationSans-",
        "Liberation Serif": "LiberationSerif-",
        "Liberation Mono": "LiberationMono-",
    },
}
#: METADATA.pb's ``license`` as SPDX.
LICENCES = {"OFL": "OFL-1.1", "APACHE2": "Apache-2.0", "UFL": "UFL-1.0"}
#: The licence file of a family folder, the first one there of these.
LICENCE_FILES = ("OFL.txt", "LICENSE.txt", "UFL.txt", "LICENCE.txt")
FONT_SUFFIXES = (".ttf", ".otf")
_TOP_LEVEL = re.compile(r'^(name|license): "(.*)"$', re.MULTILINE)
_GOOGLE_RAW = re.compile(r"https://raw\.githubusercontent\.com/google/fonts/[0-9a-f]{40}/(.+)")


@dataclass(frozen=True)
class TreeEntry:
    """A file of a git tree: its path, size and blob hash."""

    path: str
    size: int
    sha: str


class Tree(Protocol):
    """The files of a git tree at one commit, and a file's bytes."""

    def entries(self) -> list[TreeEntry]:
        """Every file of the tree."""
        ...

    def read(self, path: str) -> bytes:
        """The bytes of the file at ``path``."""
        ...


@dataclass(frozen=True)
class GitHubTree:
    """The tree of ``repo`` at ``commit`` from GitHub's API; files from their raw URLs."""

    repo: str
    commit: str
    download: Download

    def entries(self) -> list[TreeEntry]:
        """GitHub's recursive tree of the commit; ``ValueError`` if GitHub cut it short."""
        url = f"https://api.github.com/repos/{self.repo}/git/trees/{self.commit}?recursive=1"
        data = json.loads(self.download(url))
        if data.get("truncated"):
            raise ValueError(f"GitHub's tree of {self.repo}@{self.commit} is truncated; use --clone")
        return [TreeEntry(e["path"], int(e["size"]), e["sha"]) for e in data["tree"] if e["type"] == "blob"]

    def read(self, path: str) -> bytes:
        """The file from its raw URL at the commit."""
        return self.download(GitTree(self.repo, self.commit).raw_url(path))


@dataclass(frozen=True)
class LocalClone:
    """The tree at ``commit`` of a local clone in ``directory``, read with ``git``."""

    directory: Path
    commit: str
    run: Callable[[list[str]], bytes] = lambda args: subprocess.run(args, check=True, capture_output=True).stdout

    def _git(self, *args: str) -> bytes:
        return self.run(["git", "-C", str(self.directory), *args])

    def entries(self) -> list[TreeEntry]:
        """``git ls-tree -r -l`` of the commit: mode, type, hash, size, a tab and the path per line."""
        out = []
        for line in self._git("ls-tree", "-r", "-l", "-z", self.commit).decode("utf-8").split("\0"):
            if not line:
                continue
            fields, path = line.split("\t", 1)
            _mode, kind, sha, size = fields.split()
            if kind == "blob":
                out.append(TreeEntry(path, int(size), sha))
        return out

    def read(self, path: str) -> bytes:
        """The blob at ``path`` of the commit."""
        return self._git("cat-file", "blob", f"{self.commit}:{path}")


def read_metadata(text: str) -> tuple[str, str]:
    """The family name and SPDX licence a ``METADATA.pb`` gives at its top level (not those of its ``fonts``)."""
    top = dict(_TOP_LEVEL.findall(text))
    licence = LICENCES.get(top.get("license", ""))
    if "name" not in top or licence is None:
        raise ValueError(f"METADATA.pb without a name or a known licence: {top}")
    return top["name"], licence


def _file(entry: TreeEntry) -> list:
    return [PurePosixPath(entry.path).name, entry.size, entry.sha]


def read_git_tree(tree: Tree, roots: Iterable[str]) -> list[dict]:
    """The families of ``tree``: every folder ``<root>/<family>/`` with a ``METADATA.pb`` and font files directly in
    it, with its name, licence, font files and licence file; sorted by family name."""
    folders: dict[str, dict[str, TreeEntry]] = {}
    for entry in tree.entries():
        parts = PurePosixPath(entry.path).parts
        if len(parts) == 3 and parts[0] in roots:
            folders.setdefault(f"{parts[0]}/{parts[1]}", {})[parts[2]] = entry
    families = []
    for folder, files in folders.items():
        fonts = sorted((e for name, e in files.items() if name.endswith(FONT_SUFFIXES)), key=lambda e: e.path)
        if "METADATA.pb" not in files or not fonts:
            continue
        name, licence = read_metadata(tree.read(files["METADATA.pb"].path).decode("utf-8"))
        family: dict[str, Any] = {
            "family": name,
            "licence": licence,
            "folder": folder,
            "files": [_file(e) for e in fonts],
        }
        licence_file = next((files[n] for n in LICENCE_FILES if n in files), None)
        if licence_file:
            family["licence_file"] = _file(licence_file)
        families.append(family)
    return sorted(families, key=lambda f: f["family"].casefold())


def git_tree_source(config: Mapping, commit: str, tree: Tree) -> dict:
    """The list's entry of a git-tree font source at ``commit``."""
    return {
        "id": config["id"],
        "name": config["name"],
        "kind": "git-tree",
        "repo": config["repo"],
        "commit": commit,
        "hosts": config["hosts"],
        "families": read_git_tree(tree, config["roots"]),
    }


def release_archive_source(config: Mapping, archive: bytes) -> dict:
    """The list's entry of a release-archive font source: the archive's SHA-256 and size, and per family the members
    whose names start with its prefix (``LiberationSerif-``) and end in a font suffix, with their sizes. The members
    are taken out once, as a Get takes them, so an archive a Get would refuse is refused here."""
    folder = config["folder"]
    sizes = _member_sizes(archive)
    families = []
    for family, prefix in config["families"].items():
        names = sorted(
            n
            for n in sizes
            if PurePosixPath(n).parent == PurePosixPath(folder)
            and PurePosixPath(n).name.startswith(prefix)
            and n.endswith(FONT_SUFFIXES)
        )
        if not names:
            raise ValueError(f"{config['url']} has no files of {family}")
        families.append(
            {
                "family": family,
                "licence": config["licence"],
                "files": [[PurePosixPath(n).name, sizes[n]] for n in names],
                "licence_file": [config["licence_file"], sizes[f"{folder}/{config['licence_file']}"]],
            }
        )
    wanted = {f"{folder}/{f[0]}": f[1] for family in families for f in [*family["files"], family["licence_file"]]}
    take_out(archive, folder, wanted)
    return {
        "id": config["id"],
        "name": config["name"],
        "kind": "release-archive",
        "version": config["version"],
        "url": config["url"],
        "sha256": hashlib.sha256(archive).hexdigest(),
        "size": len(archive),
        "folder": folder,
        "hosts": config["hosts"],
        "families": families,
    }


def _member_sizes(archive: bytes) -> dict[str, int]:
    """The size of each file of a tar.gz archive, by member name."""
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as opened:
        return {m.name: m.size for m in opened.getmembers() if m.isreg()}


def _moved_collection(collection: Mapping, pinned: GitTree, tree: Tree) -> dict:
    files = []
    folder = None
    for entry in collection["files"]:
        match = _GOOGLE_RAW.fullmatch(entry.get("url", ""))
        if not match:
            files.append(entry)
            continue
        path = unquote(match.group(1))
        data = tree.read(path)
        files.append(
            entry | {"url": pinned.raw_url(path), "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
        )
        folder = str(PurePosixPath(path).parent)
    if folder is None:
        return dict(collection)
    return dict(collection) | {
        "source": f"https://github.com/{pinned.repo}/tree/{pinned.commit}/{folder}",
        "version": f"{pinned.repo}@{pinned.commit[:12]}",
        "files": files,
    }


def move_starter(lock: Mapping, commit: str, tree: Tree) -> dict:
    """The starter set's lock with every file from ``google/fonts`` at ``commit``: URL, size and SHA-256 from the
    tree's bytes, and each such collection's source and version. Other files (Selawik's) stay as they are."""
    pinned = GitTree("google/fonts", commit)
    return dict(lock) | {"collections": [_moved_collection(c, pinned, tree) for c in lock["collections"]]}


def render_sources(sources: list[dict]) -> str:
    """The list as JSON, one family per line: small, and a refresh's diff shows the families that changed."""
    note = (
        "The font sources Claudia gets open fonts from (D1807), written by scripts/make_font_sources.py; do not edit."
        " A git tree's file is <folder>/<name> at the commit, checked by size and git blob hash; a release archive is"
        " checked by its SHA-256, and only the members <folder>/<name> the list names are taken out."
    )
    lines = ["{", '"format": 1,', f'"note": {json.dumps(note)},', '"sources": [']
    for i, source in enumerate(sources):
        head = {k: v for k, v in source.items() if k != "families"}
        lines.append(json.dumps(head, ensure_ascii=False)[:-1] + ', "families": [')
        families = [json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in source["families"]]
        lines.append(",\n".join(families))
        lines.append("]}" + ("," if i < len(sources) - 1 else ""))
    lines.append("]}")
    text = "\n".join(lines) + "\n"
    FontSources.from_data(json.loads(text))  # what it writes, the package reads
    return text


def _https(url: str) -> bytes:
    return download(url, max_bytes=MAX_DOWNLOAD)


def main(argv: list[str] | None = None, *, fetch: Download = _https, package: Path = PACKAGE) -> int:
    """Write ``sources.lock.json`` and move ``starter.lock.json`` in ``package``; the exit status."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--commit", required=True, help="the google/fonts commit to pin (40 hex digits)")
    parser.add_argument("--clone", type=Path, help="read google/fonts from this local clone instead of GitHub's API")
    parser.add_argument("--without", action="append", default=[], help="leave this source out (its id)")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit):
        parser.error("--commit takes the full 40-digit commit")
    tree: Tree = LocalClone(args.clone, args.commit) if args.clone else GitHubTree("google/fonts", args.commit, fetch)
    sources = []
    try:
        if GOOGLE_FONTS["id"] not in args.without:
            sources.append(git_tree_source(GOOGLE_FONTS, args.commit, tree))
        if LIBERATION["id"] not in args.without:
            sources.append(release_archive_source(LIBERATION, fetch(str(LIBERATION["url"]))))
        starter = move_starter(json.loads((package / "starter.lock.json").read_text("utf-8")), args.commit, tree)
    except (OSError, FetchError, ValueError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    write_atomically(package / LOCK_FILE, render_sources(sources).encode("utf-8"), mode=0o644)
    starter_text = json.dumps(starter, indent=2, ensure_ascii=False) + "\n"
    write_atomically(package / "starter.lock.json", starter_text.encode("utf-8"), mode=0o644)
    count = sum(len(s["families"]) for s in sources)
    print(f"{count} families from {len(sources)} font sources in {LOCK_FILE}; the starter set is at {args.commit[:12]}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
