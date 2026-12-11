"""A person's private notes (D1265): a chain of her own that only her slot's key opens, deleted with her."""

import zipfile

import pytest

from claudia_document_file import (
    TamperedDocument,
    add_user,
    change_password,
    create_document,
    leave_document,
    read_people,
    read_private,
    recover_access,
    remove_user,
    unlock,
    write_private,
)
from claudia_document_file.crypto import KdfParams
from claudia_document_file.file import transfer_owner
from claudia_document_file.slots import Role, new_private_notes_key, new_recovery_key

CHEAP = KdfParams(iterations=1, memory_kib=64, lanes=1)
ANNA, BERT, CORA = ("Annabelle", "Correct-Horse-9"), ("Bertram", "Battery-Staple-7"), ("Cornelia", "Purple-Monkey-5")


@pytest.fixture
def path(tmp_path):
    return tmp_path / "plan.claudia"


@pytest.fixture
def recovery():
    return new_recovery_key()


@pytest.fixture
def owner(path, recovery):
    first = create_document(
        path, name="plan", app="computes", owner=ANNA[0], password=ANNA[1], kdf=CHEAP, recovery_key=recovery
    )
    add_user(path, first.keys, BERT[0], BERT[1], Role.EDITOR)
    add_user(path, first.keys, CORA[0], CORA[1], Role.VIEWER)
    return first


def names(path) -> set[str]:
    return set(zipfile.ZipFile(path).namelist())


def folder(private) -> set[str]:
    return {f"private/{private.id}/000001.blk", f"private/{private.id}/head.bin"}


def test_everybody_has_private_notes_and_empty_ones_look_like_any_other(path, owner):
    people = read_people(path, owner.keys)
    assert all(p.private_id for p in people) and len({p.private_id for p in people}) == 3
    sizes = {n.split("/")[1]: len(zipfile.ZipFile(path).read(n)) for n in names(path) if n.endswith("000001.blk")}
    assert len(sizes) == 3 and len(set(sizes.values())) == 1  # the same size: nobody can see who has something in it


def test_what_is_written_is_read_back_in_order(path, owner):
    write_private(path, owner.private, [b"first note", b"second note"])
    assert read_private(path, owner.private) == [b"first note", b"second note"]
    write_private(path, owner.private, [b"only this"])
    assert read_private(path, owner.private) == [b"only this"]


def test_private_notes_that_hold_nothing_read_as_nothing(path, owner):
    assert read_private(path, owner.private) == []


def test_it_survives_a_login_and_a_password_change(path, owner):
    bert = unlock(path, *BERT)
    write_private(path, bert.private, [b"bert's note"])
    assert change_password(path, BERT[0], BERT[1], "Fresh-Walnut-8")
    again = unlock(path, BERT[0], "Fresh-Walnut-8")
    assert again.private == bert.private and again.private_key == bert.private_key
    assert read_private(path, again.private) == [b"bert's note"]


def test_nobody_elses_key_opens_it(path, owner):
    write_private(path, owner.private, [b"secret"])
    bert = unlock(path, *BERT)
    from claudia_document_file.slots import PrivateNotesKey

    with pytest.raises(TamperedDocument):
        read_private(path, PrivateNotesKey(owner.private.id, bert.private.key))
    with pytest.raises(TamperedDocument):
        read_private(path, PrivateNotesKey(bert.private.id, owner.private.key))


def test_private_notes_the_file_does_not_have_do_not_open(path, owner):
    with pytest.raises(TamperedDocument, match="not in the file"):
        read_private(path, new_private_notes_key())
    with pytest.raises(TamperedDocument):
        write_private(path, new_private_notes_key(), [b"x"])


def test_a_block_that_was_removed_or_added_is_noticed(path, owner):
    write_private(path, owner.private, [b"x" * 100])
    block = f"private/{owner.private.id}/000001.blk"
    with zipfile.ZipFile(path) as z:
        entries = {n: z.read(n) for n in z.namelist()}
    for change in (lambda e: e.pop(block), lambda e: e.__setitem__(block[:-7] + "000002.blk", e[block])):
        broken = dict(entries)
        change(broken)
        with zipfile.ZipFile(path, "w") as z:
            for n, d in broken.items():
                z.writestr(n, d, compress_type=zipfile.ZIP_STORED)
        with pytest.raises(TamperedDocument):
            read_private(path, owner.private)
        with zipfile.ZipFile(path, "w") as z:
            for n, d in entries.items():
                z.writestr(n, d, compress_type=zipfile.ZIP_STORED)


def test_the_recovery_key_does_not_open_private_notes_and_gives_new_ones(path, owner, recovery):
    write_private(path, owner.private, [b"annas notes"])
    old_files = folder(owner.private)
    assert old_files <= names(path)
    person = recover_access(path, recovery, ANNA[0], "Brand-New-Pass-4")
    renewed = unlock(path, ANNA[0], "Brand-New-Pass-4")
    assert renewed.private.id != owner.private.id and person.private_id == renewed.private.id
    assert not old_files & names(path)  # what was in it is gone
    assert read_private(path, renewed.private) == []
    assert renewed.private_key != owner.private_key


def test_a_person_who_leaves_takes_her_private_notes_with_her(path, owner):
    bert = unlock(path, *BERT)
    write_private(path, bert.private, [b"bert's note"])
    assert leave_document(path, *BERT)
    assert not any(n.startswith(f"private/{bert.private.id}/") for n in names(path))


def test_a_plain_removal_deletes_the_private_notes_too(path, owner):
    cora = unlock(path, *CORA)
    remove_user(path, owner.keys, CORA[0])
    assert not any(n.startswith(f"private/{cora.private.id}/") for n in names(path))
    assert any(n.startswith(f"private/{owner.private.id}/") for n in names(path))


def test_a_handover_of_ownership_keeps_both_peoples_private_notes(path, owner):
    bert = unlock(path, *BERT)
    write_private(path, bert.private, [b"b"])
    write_private(path, owner.private, [b"a"])
    assert transfer_owner(
        path, old_owner=ANNA[0], old_owner_password=ANNA[1], new_owner=BERT[0], new_owner_password=BERT[1]
    )
    assert read_private(path, unlock(path, *BERT).private) == [b"b"]
    assert read_private(path, unlock(path, *ANNA).private) == [b"a"]


def _peak_while(work) -> int:
    import tracemalloc

    tracemalloc.start()
    try:
        work()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_reading_and_writing_private_notes_does_not_unpack_the_original_and_the_fonts(path, owner):
    """PERF-29: every scrapbook action unpacked every entry of the file (the kept original, the fonts, other people's
    notes). Reading takes this person's entries only. (Writing rewrites the file, so it reads all of it, once.)"""
    import os

    from claudia_document_file.file import keep_fonts, write_original

    write_original(path, owner.keys, os.urandom(4 << 20))
    keep_fonts(path, owner.keys, [os.urandom(4 << 20) for _ in range(4)])
    write_private(path, owner.private, [b"a picture"])
    read_peak = _peak_while(lambda: read_private(path, owner.private))
    assert read_peak < 2 << 20, f"reading one note took {read_peak >> 20} MiB"
    write_private(path, owner.private, [b"another picture"])
    assert read_private(path, owner.private) == [b"another picture"]
