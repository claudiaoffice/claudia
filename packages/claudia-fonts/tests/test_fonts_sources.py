"""The list of font sources that ships with Claudia, and getting a family from one (E3.13 slice d, D1807).

A fake download serves the files of a small list made here: a git tree (as Google Fonts) and a release archive (as the
Liberation fonts), tar.gz and zip, built in the test. Nothing reaches the internet.
"""

from __future__ import annotations

import hashlib
import io
import tarfile
import zipfile
from urllib.parse import urlparse

import pytest

from claudia_fonts import FetchError, FontSources, GetRefused, SourceFamily, get_family, linked_families

COMMIT = "0123456789abcdef0123456789abcdef01234567"
RAW = f"https://raw.githubusercontent.com/google/fonts/{COMMIT}"
ARCHIVE_URL = "https://github.com/liberationfonts/liberation-fonts/files/1/liberation-fonts-ttf-2.1.5.tar.gz"
FOLDER = "liberation-fonts-ttf-2.1.5"
OFL = b"SIL Open Font License, Version 1.1"

LATO = {"Lato-Regular.ttf": b"lato regular", "Lato-Bold.ttf": b"lato bold!", "OFL.txt": OFL}
OPEN_SANS = {"OpenSans[wdth,wght].ttf": b"open sans", "OpenSans-Italic[wdth,wght].ttf": b"open sans italic"}
LIBERATION = {
    "LiberationSerif-Regular.ttf": b"liberation serif regular",
    "LiberationSerif-Bold.ttf": b"liberation serif bold",
    "LiberationSans-Regular.ttf": b"liberation sans regular",
    "LICENSE": OFL,
}


def blob(data: bytes) -> str:
    """git's hash of a blob, as `git hash-object` gives it (written out here, not taken from the code under test)."""
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


def tree_files(files: dict[str, bytes], names: list[str]) -> list[list]:
    return [[name, len(files[name]), blob(files[name])] for name in names]


def tar_gz(members: dict[str, bytes], *, links: tuple[str, ...] = ()) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as archive:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        for name in links:
            info = tarfile.TarInfo(name)
            info.type = tarfile.SYMTYPE
            archive.addfile(info)
    return out.getvalue()


def zipped(members: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return out.getvalue()


def in_folder(files: dict[str, bytes], folder: str = FOLDER) -> dict[str, bytes]:
    return {f"{folder}/{name}" if folder else name: data for name, data in files.items()}


GOOD_ARCHIVE = tar_gz(in_folder(LIBERATION))


def google_fonts(families: list[dict] | None = None) -> dict:
    return {
        "id": "google-fonts",
        "name": "Google Fonts",
        "kind": "git-tree",
        "repo": "google/fonts",
        "commit": COMMIT,
        "hosts": ["raw.githubusercontent.com"],
        "families": families
        or [
            {
                "family": "Lato",
                "licence": "OFL-1.1",
                "folder": "ofl/lato",
                "files": tree_files(LATO, ["Lato-Regular.ttf", "Lato-Bold.ttf"]),
                "licence_file": tree_files(LATO, ["OFL.txt"])[0],
            },
            {
                "family": "Open Sans",
                "licence": "OFL-1.1",
                "folder": "ofl/opensans",
                "files": tree_files(OPEN_SANS, list(OPEN_SANS)),
            },
        ],
    }


def liberation(archive: bytes = GOOD_ARCHIVE, *, folder: str = FOLDER, families: list[dict] | None = None) -> dict:
    def entry(family: str, prefix: str) -> dict:
        names = [n for n in LIBERATION if n.startswith(prefix)]
        return {
            "family": family,
            "licence": "OFL-1.1",
            "files": [[n, len(LIBERATION[n])] for n in names],
            "licence_file": ["LICENSE", len(OFL)],
        }

    return {
        "id": "liberation",
        "name": "the Liberation fonts",
        "kind": "release-archive",
        "version": "liberation-fonts 2.1.5",
        "url": ARCHIVE_URL,
        "sha256": hashlib.sha256(archive).hexdigest(),
        "size": len(archive),
        "folder": folder,
        "hosts": ["github.com", "objects.githubusercontent.com"],
        "families": families
        or [entry("Liberation Serif", "LiberationSerif-"), entry("Liberation Sans", "LiberationSans-")],
    }


def sources(*entries: dict) -> FontSources:
    return FontSources.from_data({"format": 1, "sources": list(entries) or [google_fonts(), liberation()]})


def serve(store: dict[str, bytes], asked: list[str] | None = None):
    def download(url: str) -> bytes:
        if asked is not None:
            asked.append(url)
        return store[url]

    return download


def google_store(files: dict[str, bytes] = LATO, folder: str = "ofl/lato") -> dict[str, bytes]:
    """Each file at its raw URL; brackets are written %5B and %5D there, as in the starter set's lock."""
    return {f"{RAW}/{folder}/{name.replace('[', '%5B').replace(']', '%5D')}": data for name, data in files.items()}


def found(listed: FontSources, family: str) -> SourceFamily:
    result = listed.find(family)
    assert result is not None, family
    return result


# ------------------------------------------------------------------------------------------------- git tree


def test_get_from_a_git_tree_gives_each_file_of_the_family_with_its_licence_file():
    asked: list[str] = []
    progress: list[tuple[int, int]] = []
    lato = found(sources(), "Lato")
    got = get_family(lato, serve(google_store(), asked), on_progress=lambda done, total: progress.append((done, total)))
    assert got == [(name, LATO[name]) for name in ("Lato-Regular.ttf", "Lato-Bold.ttf", "OFL.txt")]
    assert asked == [f"{RAW}/ofl/lato/{name}" for name in ("Lato-Regular.ttf", "Lato-Bold.ttf", "OFL.txt")]
    total = sum(len(data) for data in LATO.values())
    assert progress == [(12, total), (22, total), (total, total)]
    assert (lato.source.name, lato.source.kind, lato.licence) == ("Google Fonts", "git-tree", "OFL-1.1")
    assert lato.source.version == "google/fonts@0123456789ab"
    assert lato.source.url == f"https://github.com/google/fonts/tree/{COMMIT}"


def test_a_file_name_with_brackets_is_downloaded_from_its_path_at_the_commit():
    asked: list[str] = []
    get_family(found(sources(), "Open Sans"), serve(google_store(OPEN_SANS, "ofl/opensans"), asked))
    assert asked[0] == f"{RAW}/ofl/opensans/OpenSans%5Bwdth,wght%5D.ttf"


@pytest.mark.parametrize(
    ("source", "family"),
    [("Google Fonts", "Lato"), ("the Liberation fonts", "Liberation Serif")],
)
def test_a_file_that_is_not_the_one_expected_is_never_used(source, family):
    """Scenario Outline "A file that is not the one expected is never used": a file of the same size with other
    bytes (git tree), or another archive (release archive), and nothing is given back."""
    listed = sources()
    wanted = found(listed, family)
    assert wanted.source.name == source
    store = google_store() | {ARCHIVE_URL: tar_gz(in_folder(LIBERATION | {"LiberationSerif-Bold.ttf": b"X" * 21}))}
    store[f"{RAW}/ofl/lato/Lato-Bold.ttf"] = b"LATO BOLD!"  # the same size, other bytes
    with pytest.raises(GetRefused) as refused:
        get_family(wanted, serve(store))
    assert refused.value.code == "not-expected"


def test_a_git_tree_file_of_another_size_is_not_expected():
    store = google_store() | {f"{RAW}/ofl/lato/OFL.txt": OFL + b" and more"}
    with pytest.raises(GetRefused) as refused:
        get_family(found(sources(), "Lato"), serve(store))
    assert refused.value.code == "not-expected"


@pytest.mark.parametrize("error", [OSError("no route to host"), FetchError("larger than 16 MB")])
def test_a_source_that_cannot_be_reached_is_unreachable(error):
    def unreachable(url: str) -> bytes:
        raise error

    for family in ("Lato", "Liberation Serif"):
        with pytest.raises(GetRefused) as refused:
            get_family(found(sources(), family), unreachable)
        assert refused.value.code == "unreachable"


def test_a_family_larger_than_a_get_may_download_is_refused_before_anything_is_downloaded():
    """Edge case 19: a family over 64 MB (Noto Sans CJK and the like) is too large; for an archive, its size counts."""
    asked: list[str] = []
    lato = found(sources(), "Lato")
    assert lato.download_size == sum(len(data) for data in LATO.values())
    with pytest.raises(GetRefused) as refused:
        get_family(lato, serve({}, asked), max_bytes=lato.download_size - 1)
    assert refused.value.code == "too-large"
    serif = found(sources(), "Liberation Serif")
    assert serif.download_size == len(GOOD_ARCHIVE)
    with pytest.raises(GetRefused):
        get_family(serif, serve({}, asked), max_bytes=len(GOOD_ARCHIVE) - 1)
    assert asked == []
    get_family(lato, serve(google_store()), max_bytes=lato.download_size)


def test_a_family_with_a_file_over_16_mb_is_refused_before_anything_is_downloaded():
    """D1803 (16 MB a file, as the starter set's fetch): Noto Color Emoji and the like. Before, the download was cut off
    at 16 MB and the Get said the source could not be reached."""
    asked: list[str] = []
    lato = found(sources(), "Lato")
    largest = max(len(data) for data in LATO.values())
    assert lato.largest_download == largest
    with pytest.raises(GetRefused) as refused:
        get_family(lato, serve({}, asked), max_file_bytes=largest - 1)
    assert refused.value.code == "too-large"
    assert asked == []
    assert found(sources(), "Liberation Serif").largest_download == len(GOOD_ARCHIVE)  # the archive is one download
    assert lato.fits(max_bytes=lato.download_size, max_file_bytes=largest)
    assert not lato.fits(max_bytes=lato.download_size - 1, max_file_bytes=largest)
    assert not lato.fits(max_bytes=lato.download_size, max_file_bytes=largest - 1)


# ------------------------------------------------------------------------------------------ release archive


def test_get_from_a_release_archive_takes_out_only_the_family_s_files():
    progress: list[tuple[int, int]] = []
    serif = found(sources(), "Liberation Serif")
    got = get_family(serif, serve({ARCHIVE_URL: GOOD_ARCHIVE}), on_progress=lambda *p: progress.append(p))
    assert got == [(name, LIBERATION[name]) for name in ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf")] + [
        ("LICENSE", OFL)
    ]
    assert progress == [(len(GOOD_ARCHIVE), len(GOOD_ARCHIVE))]
    assert (serif.source.kind, serif.source.version, serif.source.url) == (
        "release-archive",
        "liberation-fonts 2.1.5",
        ARCHIVE_URL,
    )


def test_a_zip_archive_without_a_folder_works_too():
    archive = zipped(LIBERATION)
    listed = sources(liberation(archive, folder=""))
    got = get_family(found(listed, "Liberation Sans"), serve({ARCHIVE_URL: archive}))
    assert got == [("LiberationSans-Regular.ttf", LIBERATION["LiberationSans-Regular.ttf"]), ("LICENSE", OFL)]


def _far_larger() -> dict[str, bytes]:
    return in_folder(LIBERATION | {"LiberationSerif-Regular.ttf": bytes(4 * 1024 * 1024)})


@pytest.mark.parametrize(
    "archive",
    [
        pytest.param(tar_gz(in_folder(LIBERATION) | {"../evil.ttf": b"evil"}), id="tar: a file outside its folder"),
        pytest.param(tar_gz(in_folder(LIBERATION) | {"/etc/evil": b"evil"}), id="tar: an absolute path"),
        pytest.param(tar_gz(in_folder(LIBERATION) | {"other/x.ttf": b"x"}), id="tar: a file in another folder"),
        pytest.param(tar_gz(_far_larger()), id="tar: a file far larger than the list says"),
        pytest.param(
            tar_gz(in_folder({k: v for k, v in LIBERATION.items() if k != "LiberationSerif-Bold.ttf"})),
            id="tar: a file missing",
        ),
        pytest.param(
            tar_gz(
                in_folder({k: v for k, v in LIBERATION.items() if k != "LiberationSerif-Bold.ttf"}),
                links=(f"{FOLDER}/LiberationSerif-Bold.ttf",),
            ),
            id="tar: a link in a file's place",
        ),
        pytest.param(zipped(in_folder(LIBERATION) | {"../evil.ttf": b"evil"}), id="zip: a file outside its folder"),
        pytest.param(zipped(_far_larger()), id="zip: a file far larger than the list says"),
        pytest.param(b"\x1f\x8b" + b"not really gzip", id="a damaged archive"),
        pytest.param(b"Rar!\x1a\x07\x00", id="another kind of archive"),
    ],
)
def test_a_release_archive_is_opened_with_care(archive):
    """Scenario "A release archive is opened with care": the archive is the one the list names (its SHA-256 matches),
    yet it holds something unexpected, and nothing is taken out of it."""
    listed = sources(liberation(archive))
    with pytest.raises(GetRefused) as refused:
        get_family(found(listed, "Liberation Serif"), serve({ARCHIVE_URL: archive}))
    assert refused.value.code == "not-expected"


def test_a_link_in_an_archive_member_s_place_is_refused_in_a_zip_as_well():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, data in in_folder(LIBERATION).items():
            info = zipfile.ZipInfo(name)
            if name.endswith("LiberationSerif-Bold.ttf"):
                info.external_attr = 0o120777 << 16  # a symbolic link
            archive.writestr(info, data)
    data = out.getvalue()
    with pytest.raises(GetRefused) as refused:
        get_family(found(sources(liberation(data)), "Liberation Serif"), serve({ARCHIVE_URL: data}))
    assert refused.value.code == "not-expected"


# --------------------------------------------------------------------------------------------- the list


def test_the_first_source_in_the_list_answers_for_a_family():
    """Scenario "The first source in the list answers for a family" (edge case 28): Lato is in both; the one listed
    first answers, whichever it is."""
    lato_too = liberation(
        families=[{"family": "Lato", "licence": "OFL-1.1", "files": [["LiberationSerif-Regular.ttf", 24]]}]
    )
    assert found(sources(google_fonts(), lato_too), "Lato").source.name == "Google Fonts"
    assert found(sources(lato_too, google_fonts()), "Lato").source.name == "the Liberation fonts"


@pytest.mark.parametrize(
    ("asked", "family"),
    [
        ("Open Sans Light", "Open Sans"),
        ("Open Sans SemiBold Italic", "Open Sans"),
        ("Open Sans Extra Bold", "Open Sans"),
        ("lato bold italic", "Lato"),
        ("LATO", "Lato"),
    ],
)
def test_a_style_linked_name_gets_the_whole_family(asked, family):
    """Scenario "A style-linked name gets the whole family": Word names one style ("Open Sans Light"), and Get gets
    every file of the family it belongs to."""
    listed = sources()
    wanted = found(listed, asked)
    assert wanted.family == family
    if family == "Open Sans":
        got = get_family(wanted, serve(google_store(OPEN_SANS, "ofl/opensans")))
        assert [name for name, _ in got] == list(OPEN_SANS)


@pytest.mark.parametrize(
    ("asked", "names"),
    [
        ("Open Sans Light", ("Open Sans Light", "Open Sans")),
        ("Lato Bold Italic", ("Lato Bold Italic", "Lato Bold", "Lato")),
        ("Roboto Semi Bold", ("Roboto Semi Bold", "Roboto Semi", "Roboto")),
        ("Lato", ("Lato",)),
        ("Calibri Light Text", ("Calibri Light Text",)),
    ],
)
def test_the_names_a_style_linked_name_may_mean_are_itself_first_then_without_its_style_words(asked, names):
    assert linked_families(asked) == names


@pytest.mark.parametrize("asked", ["Calibri", "Open Sans Condensed", "Light", "", "Bold Lato"])
def test_a_family_no_source_has_is_not_found(asked):
    assert sources().find(asked) is None


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"format": 2}, "format"),
        ({"sources": [google_fonts() | {"kind": "npm"}]}, "kind"),
        ({"sources": [google_fonts() | {"commit": "main"}]}, "commit"),
        ({"sources": [google_fonts() | {"hosts": []}]}, "host"),
        ({"sources": [liberation() | {"url": "http://example.org/a.tar.gz"}]}, "https"),
        ({"sources": [liberation() | {"folder": "../up"}]}, "folder"),
        (
            {
                "sources": [
                    google_fonts(
                        [{"family": "X", "licence": "OFL-1.1", "folder": "ofl/x", "files": [["../a", 1, "0"]]}]
                    )
                ]
            },
            "file name",
        ),
        (
            {
                "sources": [
                    google_fonts(
                        [{"family": "X", "licence": "OFL-1.1", "folder": "../x", "files": [["a.ttf", 1, "0"]]}]
                    )
                ]
            },
            "folder",
        ),
        (
            {
                "sources": [
                    google_fonts([{"family": "X", "licence": "OFL-1.1", "folder": "ofl/x", "files": [["a.ttf", 1]]}])
                ]
            },
            "git blob hash",
        ),
    ],
)
def test_a_list_that_could_reach_elsewhere_or_is_of_another_format_is_refused(change, message):
    with pytest.raises(ValueError, match=message):
        FontSources.from_data({"format": 1, "sources": [google_fonts()]} | change)


def test_the_shipped_list_has_google_fonts_first_at_one_commit_and_reaches_only_its_hosts():
    """D1807, D1803: the list ships with Claudia; every download of every family goes to a host its source names."""
    listed = FontSources.shipped()
    assert listed is FontSources.shipped()
    assert listed.sources[0].name == "Google Fonts" and listed.sources[0].kind == "git-tree"
    lato = found(listed, "Lato")
    assert lato.licence == "OFL-1.1" and lato.licence_file is not None and lato.licence_file.name == "OFL.txt"
    assert found(listed, "Roboto Slab").licence == "Apache-2.0" and found(listed, "Ubuntu").licence == "UFL-1.0"
    for source in listed.sources:
        assert source.hosts
    asked: list[str] = []

    def refuse(url: str) -> bytes:
        asked.append(url)
        raise OSError("the test does not reach the network")

    for family in ("Lato", "Open Sans Light", "Roboto SemiBold", "Liberation Serif"):
        wanted = listed.find(family)
        if wanted is None:
            continue
        with pytest.raises(GetRefused):
            get_family(wanted, refuse)
        assert urlparse(asked[-1]).hostname in wanted.source.hosts
