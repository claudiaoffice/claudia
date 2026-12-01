"""Fonts a document keeps itself (E3.13 slice g, D1044): sealed with the content key beside the history, one entry per
file named by its hash, so that a download can leave out the ones nobody asks for any more."""

import hashlib
import io
import zipfile

import pytest

from claudia_document_file.crypto import KdfParams
from claudia_document_file.file import (
    TamperedDocument,
    add_user,
    create_document,
    drop_fonts,
    keep_fonts,
    read_fonts,
    sealed_copy,
    unlock,
)
from claudia_document_file.slots import Role

CHEAP = KdfParams(iterations=1, memory_kib=64, lanes=1)
OWNER, VIEWER = ("Annabelle", "Correct-Horse-9"), ("Carla", "Purple-Monkey-5")
SERIF, SANS = b"a serif font's bytes", b"a sans font's bytes"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def path(tmp_path):
    return tmp_path / "plan.claudia"


@pytest.fixture
def owner(path):
    made = create_document(path, name="plan", app="composes", owner=OWNER[0], password=OWNER[1], kdf=CHEAP)
    add_user(path, made.keys, VIEWER[0], VIEWER[1], Role.VIEWER)
    return made


def test_kept_fonts_are_read_back_by_hash_by_whoever_reads_the_content(path, owner):
    assert keep_fonts(path, owner.keys, [SERIF, SANS]) == (sha(SERIF), sha(SANS))
    assert read_fonts(path, owner.keys) == {sha(SERIF): SERIF, sha(SANS): SANS}
    viewer = unlock(path, *VIEWER)
    assert read_fonts(path, viewer.keys) == {sha(SERIF): SERIF, sha(SANS): SANS}, "a viewer sees the fonts too"


def test_keeping_a_font_twice_keeps_it_once(path, owner):
    keep_fonts(path, owner.keys, [SERIF])
    keep_fonts(path, owner.keys, [SERIF, SERIF])
    names = zipfile.ZipFile(path).namelist()
    assert sum(name.startswith("content/fonts/") for name in names) == 1


def test_the_font_bytes_are_not_readable_in_the_file(path, owner):
    keep_fonts(path, owner.keys, [SERIF])
    assert SERIF not in path.read_bytes()


def test_a_font_moved_under_another_hash_is_refused(path, owner):
    keep_fonts(path, owner.keys, [SERIF, SANS])
    entries = {info.filename: zipfile.ZipFile(path).read(info) for info in zipfile.ZipFile(path).infolist()}
    entries[f"content/fonts/{sha(SERIF)}"], entries[f"content/fonts/{sha(SANS)}"] = (
        entries[f"content/fonts/{sha(SANS)}"],
        entries[f"content/fonts/{sha(SERIF)}"],
    )
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    with pytest.raises(TamperedDocument):
        read_fonts(path, owner.keys)


def test_dropping_fonts_keeps_only_the_ones_named(path, owner):
    keep_fonts(path, owner.keys, [SERIF, SANS])
    drop_fonts(path, owner.keys, keep=frozenset({sha(SANS)}))
    assert read_fonts(path, owner.keys) == {sha(SANS): SANS}


def test_a_download_leaves_out_the_fonts_it_is_not_given_and_the_document_keeps_them(path, owner, tmp_path):
    keep_fonts(path, owner.keys, [SERIF, SANS])
    data = sealed_copy(path, *OWNER, fonts=frozenset({sha(SANS)}))
    assert data is not None
    copy = tmp_path / "copy.claudia"
    copy.write_bytes(data)
    assert read_fonts(copy, unlock(copy, *OWNER).keys) == {sha(SANS): SANS}
    assert set(read_fonts(path, owner.keys)) == {sha(SERIF), sha(SANS)}, "the server's copy never shrinks by itself"


def test_a_download_without_a_list_of_fonts_keeps_them_all(path, owner):
    keep_fonts(path, owner.keys, [SERIF])
    data = sealed_copy(path, *OWNER)
    assert data is not None
    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    assert f"content/fonts/{sha(SERIF)}" in names
