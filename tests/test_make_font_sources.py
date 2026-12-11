"""The maintainer script that writes the list of font sources (``scripts/make_font_sources.py``, D1807).

Its readers get recorded answers: GitHub's tree and ``METADATA.pb`` as GitHub gives them, a tar.gz built here as the
Liberation fonts' release has it, and a git repository made in a temporary folder. Nothing reaches the internet.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from claudia_fonts import FontSources, get_family

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("make_font_sources", ROOT / "scripts" / "make_font_sources.py")
make_font_sources = importlib.util.module_from_spec(SPEC)
sys.modules["make_font_sources"] = make_font_sources
SPEC.loader.exec_module(make_font_sources)

OLD = "35e77c3854970a550d9894a85aba21420813a019"
NEW = "38f49ace70adb7c6cfa5953562eba3fd59a01cb7"
LATO_METADATA = """name: "Lato"
designer: "Łukasz Dziedzic"
license: "OFL"
category: "SANS_SERIF"
fonts {
  name: "Lato"
  style: "normal"
  weight: 100
  filename: "Lato-Thin.ttf"
  full_name: "Lato Thin"
}
"""
ROBOTO_METADATA = 'name: "Roboto"\nlicense: "APACHE2"\nfonts {\n  name: "Roboto"\n}\n'
FILES = {
    "ofl/lato/METADATA.pb": LATO_METADATA.encode(),
    "ofl/lato/Lato-Thin.ttf": b"lato thin",
    "ofl/lato/Lato-Regular.ttf": b"lato regular",
    "ofl/lato/OFL.txt": b"SIL Open Font License",
    "ofl/lato/DESCRIPTION.en_us.html": b"<p>Lato</p>",
    "ofl/inconsolata/METADATA.pb": b'name: "Inconsolata"\nlicense: "OFL"\n',
    "ofl/inconsolata/static/Inconsolata-Bold.ttf": b"a static instance, not a file of the family",
    "apache/roboto/METADATA.pb": ROBOTO_METADATA.encode(),
    "apache/roboto/Roboto[wdth,wght].ttf": b"roboto",
    "apache/roboto/LICENSE.txt": b"Apache License",
    "ofl/nometadata/X-Regular.ttf": b"x",
    "cc-by-sa/catalog/METADATA.pb": b'name: "Not a font"\nlicense: "OFL"\n',
    "README.md": b"google/fonts",
}


def blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


class RecordedTree:
    """A tree as a reader of the script sees it, with every file's bytes."""

    def __init__(self, files: dict[str, bytes] = FILES) -> None:
        self.files = files
        self.read_paths: list[str] = []

    def entries(self):
        return [make_font_sources.TreeEntry(p, len(d), blob(d)) for p, d in self.files.items()]

    def read(self, path: str) -> bytes:
        self.read_paths.append(path)
        return self.files[path]


def github_answers(files: dict[str, bytes] = FILES, *, truncated: bool = False) -> dict[str, bytes]:
    """GitHub's tree API answer for the commit (trimmed to the fields the script reads, plus one tree entry) and the
    raw URLs of the files."""
    tree = [{"path": "ofl", "mode": "040000", "type": "tree", "sha": "0" * 40}] + [
        {"path": p, "mode": "100644", "type": "blob", "sha": blob(d), "size": len(d)} for p, d in files.items()
    ]
    api = f"https://api.github.com/repos/google/fonts/git/trees/{NEW}?recursive=1"
    answers = {api: json.dumps({"sha": NEW, "tree": tree, "truncated": truncated}).encode()}
    for path, data in files.items():
        answers[
            f"https://raw.githubusercontent.com/google/fonts/{NEW}/{path.replace('[', '%5B').replace(']', '%5D')}"
        ] = data
    return answers


# ------------------------------------------------------------------------------------------- git tree


def test_metadata_gives_the_family_name_and_its_licence_as_spdx():
    assert make_font_sources.read_metadata(LATO_METADATA) == ("Lato", "OFL-1.1")
    assert make_font_sources.read_metadata(ROBOTO_METADATA) == ("Roboto", "Apache-2.0")
    assert make_font_sources.read_metadata('name: "Ubuntu"\nlicense: "UFL"\n') == ("Ubuntu", "UFL-1.0")
    with pytest.raises(ValueError, match="licence"):
        make_font_sources.read_metadata('name: "X"\nlicense: "PROPRIETARY"\n')


def test_the_git_tree_reader_lists_each_family_folder_with_its_fonts_and_licence_file():
    tree = RecordedTree()
    families = make_font_sources.read_git_tree(tree, ("ofl", "apache", "ufl"))
    lato_files = ["Lato-Regular.ttf", "Lato-Thin.ttf"]
    assert families == [
        {
            "family": "Lato",
            "licence": "OFL-1.1",
            "folder": "ofl/lato",
            "files": [[n, len(FILES[f"ofl/lato/{n}"]), blob(FILES[f"ofl/lato/{n}"])] for n in lato_files],
            "licence_file": ["OFL.txt", 21, blob(b"SIL Open Font License")],
        },
        {
            "family": "Roboto",
            "licence": "Apache-2.0",
            "folder": "apache/roboto",
            "files": [["Roboto[wdth,wght].ttf", 6, blob(b"roboto")]],
            "licence_file": ["LICENSE.txt", 14, blob(b"Apache License")],
        },
    ]
    # only METADATA.pb is read: no font is downloaded
    assert sorted(tree.read_paths) == ["apache/roboto/METADATA.pb", "ofl/lato/METADATA.pb"]


def test_github_s_tree_is_read_with_one_request_and_metadata_from_raw_urls():
    asked: list[str] = []
    answers = github_answers()
    tree = make_font_sources.GitHubTree("google/fonts", NEW, lambda url: asked.append(url) or answers[url])
    families = make_font_sources.read_git_tree(tree, ("ofl", "apache"))
    assert [f["family"] for f in families] == ["Lato", "Roboto"]
    assert asked[0] == f"https://api.github.com/repos/google/fonts/git/trees/{NEW}?recursive=1"
    assert all(url.endswith("METADATA.pb") for url in asked[1:])


def test_a_truncated_tree_from_github_is_refused():
    answers = github_answers(truncated=True)
    tree = make_font_sources.GitHubTree("google/fonts", NEW, answers.__getitem__)
    with pytest.raises(ValueError, match="truncated"):
        tree.entries()


def test_a_local_clone_gives_the_same_entries_as_github(tmp_path):
    """--clone: the same tree, read with git from a clone (here a repository made on the spot)."""
    for path, data in FILES.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(data)

    def git(*args: str) -> str:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
        return subprocess.run(["git", *identity, *args], cwd=tmp_path, check=True, capture_output=True).stdout.decode()

    git("init", "-q")
    git("add", ".")
    git("commit", "-q", "-m", "fonts")
    commit = git("rev-parse", "HEAD").strip()
    clone = make_font_sources.LocalClone(tmp_path, commit)
    assert sorted(clone.entries(), key=lambda e: e.path) == sorted(RecordedTree().entries(), key=lambda e: e.path)
    assert clone.read("ofl/lato/OFL.txt") == b"SIL Open Font License"


# ------------------------------------------------------------------------------------- release archive


def liberation_archive() -> bytes:
    folder = "liberation-fonts-ttf-2.1.5"
    members = {
        f"{folder}/{name}": name.encode()
        for name in (
            "LiberationSans-Regular.ttf",
            "LiberationSans-Bold.ttf",
            "LiberationSansNarrow-Regular.ttf",
            "LiberationSerif-Regular.ttf",
            "LiberationMono-Regular.ttf",
            "LICENSE",
            "AUTHORS",
        )
    }
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as archive:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return out.getvalue()


def test_the_release_archive_reader_records_the_archive_and_each_family_s_members():
    archive = liberation_archive()
    entry = make_font_sources.release_archive_source(make_font_sources.LIBERATION, archive)
    assert entry["sha256"] == hashlib.sha256(archive).hexdigest() and entry["size"] == len(archive)
    families = {f["family"]: f for f in entry["families"]}
    assert list(families) == ["Liberation Sans", "Liberation Serif", "Liberation Mono"]
    assert families["Liberation Sans"]["files"] == [
        ["LiberationSans-Bold.ttf", len(b"LiberationSans-Bold.ttf")],
        ["LiberationSans-Regular.ttf", len(b"LiberationSans-Regular.ttf")],
    ]  # Liberation Sans Narrow stays out (D1807)
    assert families["Liberation Serif"]["licence_file"] == ["LICENSE", len(b"LICENSE")]
    # what the reader writes, a Get takes out
    listed = FontSources.from_data({"format": 1, "sources": [entry]})
    serif = listed.find("Liberation Serif")
    got = get_family(serif, {make_font_sources.LIBERATION["url"]: archive}.__getitem__)
    assert got == [("LiberationSerif-Regular.ttf", b"LiberationSerif-Regular.ttf"), ("LICENSE", b"LICENSE")]


# ----------------------------------------------------------------------------------------- starter set


def starter_lock() -> dict:
    old = f"https://raw.githubusercontent.com/google/fonts/{OLD}"
    return {
        "format": 1,
        "note": "the starter set",
        "collections": [
            {
                "name": "Lato",
                "folder": "lato",
                "licence": "OFL-1.1",
                "redistributable": True,
                "source": f"https://github.com/google/fonts/tree/{OLD}/ofl/lato",
                "version": f"google/fonts@{OLD[:12]}",
                "files": [
                    {
                        "name": "Lato-Regular.ttf",
                        "url": f"{old}/ofl/lato/Lato-Regular.ttf",
                        "sha256": "0" * 64,
                        "size": 1,
                    },
                    {"name": "OFL.txt", "url": f"{old}/ofl/lato/OFL.txt", "sha256": "0" * 64, "size": 1},
                ],
            },
            {
                "name": "Roboto",
                "folder": "roboto",
                "licence": "Apache-2.0",
                "redistributable": True,
                "source": f"https://github.com/google/fonts/tree/{OLD}/apache/roboto",
                "version": f"google/fonts@{OLD[:12]}",
                "files": [
                    {
                        "name": "Roboto[wdth,wght].ttf",
                        "url": f"{old}/apache/roboto/Roboto%5Bwdth,wght%5D.ttf",
                        "sha256": "0" * 64,
                        "size": 1,
                    }
                ],
            },
            {
                "name": "Selawik",
                "folder": "selawik",
                "licence": "OFL-1.1",
                "redistributable": True,
                "source": "https://github.com/microsoft/Selawik/releases/tag/1.01",
                "version": "Selawik 1.01",
                "files": [
                    {
                        "name": "selawk.ttf",
                        "archive": "https://github.com/microsoft/Selawik/releases/download/1.01/Selawik_Release.zip",
                        "archive_sha256": "1" * 64,
                        "member": "selawk.ttf",
                        "sha256": "2" * 64,
                        "size": 3,
                    }
                ],
            },
        ],
    }


def test_the_starter_set_moves_to_the_same_commit_with_new_hashes_and_selawik_stays():
    moved = make_font_sources.move_starter(starter_lock(), NEW, RecordedTree())
    lato, roboto, selawik = moved["collections"]
    new = f"https://raw.githubusercontent.com/google/fonts/{NEW}"
    assert lato["files"][0] == {
        "name": "Lato-Regular.ttf",
        "url": f"{new}/ofl/lato/Lato-Regular.ttf",
        "sha256": hashlib.sha256(b"lato regular").hexdigest(),
        "size": len(b"lato regular"),
    }
    assert roboto["files"][0]["url"] == f"{new}/apache/roboto/Roboto%5Bwdth,wght%5D.ttf"
    assert (lato["source"], lato["version"]) == (
        f"https://github.com/google/fonts/tree/{NEW}/ofl/lato",
        "google/fonts@38f49ace70ad",
    )
    assert roboto["source"].endswith(f"{NEW}/apache/roboto")
    assert selawik == starter_lock()["collections"][2]


# ------------------------------------------------------------------------------------------ the command


def test_the_command_writes_the_list_and_moves_the_starter_set(tmp_path, capsys):
    (tmp_path / "starter.lock.json").write_text(json.dumps(starter_lock()))
    answers = github_answers() | {make_font_sources.LIBERATION["url"]: liberation_archive()}
    assert make_font_sources.main(["--commit", NEW], fetch=answers.__getitem__, package=tmp_path) == 0
    listed = FontSources.from_data(json.loads((tmp_path / "sources.lock.json").read_text()))
    assert [s.name for s in listed.sources] == ["Google Fonts", "the Liberation fonts"]
    assert listed.find("Roboto SemiBold").family == "Roboto"
    assert listed.find("Lato").source.version == "google/fonts@38f49ace70ad"
    starter = json.loads((tmp_path / "starter.lock.json").read_text())
    assert starter["collections"][0]["version"] == "google/fonts@38f49ace70ad"
    assert "5 families from 2 font sources" in capsys.readouterr().out


def test_without_leaves_a_source_out_and_a_source_that_cannot_be_read_stops_it(tmp_path, capsys):
    """The Liberation fonts' archive is refused (as this sandbox's proxy refused it on 2026-12-02): nothing is
    written, unless the maintainer leaves the source out on purpose."""
    (tmp_path / "starter.lock.json").write_text(json.dumps(starter_lock()))
    answers = github_answers()

    def fetch(url: str) -> bytes:
        if url not in answers:
            raise OSError(f"HTTP Error 403: {url}")
        return answers[url]

    args = ["--commit", NEW]
    assert make_font_sources.main(args, fetch=fetch, package=tmp_path) == 1
    assert "403" in capsys.readouterr().err
    assert not (tmp_path / "sources.lock.json").exists()
    assert make_font_sources.main([*args, "--without", "liberation"], fetch=fetch, package=tmp_path) == 0
    listed = FontSources.from_data(json.loads((tmp_path / "sources.lock.json").read_text()))
    assert [s.id for s in listed.sources] == ["google-fonts"]


def test_the_command_takes_only_a_full_commit(tmp_path):
    with pytest.raises(SystemExit):
        make_font_sources.main(["--commit", "main"], fetch=lambda url: b"", package=tmp_path)
