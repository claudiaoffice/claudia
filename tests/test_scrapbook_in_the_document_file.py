"""A scrapbook kept in a person's private notes of a real document file (E16.8, D2121, D1265): what she writes comes
back as it was, and the file opens it to her key only."""

from __future__ import annotations

import pytest

from claudia_core import Pin, Scrapbook
from claudia_core.assets import BLANK_GIF
from claudia_document_file import TamperedDocument, add_user, create_document, read_private, unlock, write_private
from claudia_document_file.crypto import KdfParams
from claudia_document_file.slots import PrivateNotesKey, Role, new_recovery_key

CHEAP = KdfParams(iterations=1, memory_kib=64, lanes=1)
ANNA, BERT = ("Annabelle", "Correct-Horse-9"), ("Bertram", "Battery-Staple-7")
NOW = "2026-12-05T10:00:00.000Z"


@pytest.fixture
def path(tmp_path):
    path = tmp_path / "plan.claudia"
    first = create_document(
        path, name="plan", app="composes", owner=ANNA[0], password=ANNA[1], kdf=CHEAP, recovery_key=new_recovery_key()
    )
    add_user(path, first.keys, BERT[0], BERT[1], Role.EDITOR)
    return path


def scrapbook() -> Scrapbook:
    return (
        Scrapbook()
        .jot("n1", "Is 11 % weather-corrected?", made=NOW)
        .add_image("n2", BLANK_GIF, made=NOW, text="Boiler room")
        .make_folder("f1", "Interviews")
        .file("n2", "f1")
        .pin("n1", Pin("p-4-1", "fell by 11 %"))
    )


def test_a_new_person_has_an_empty_scrapbook(path) -> None:
    bert = unlock(path, *BERT)
    assert Scrapbook.from_payloads(read_private(path, bert.private)) == Scrapbook()


def test_her_scrapbook_comes_back_from_the_file_as_she_left_it(path) -> None:
    anna = unlock(path, *ANNA)
    write_private(path, anna.private, scrapbook().to_payloads())
    again = unlock(path, *ANNA)
    assert Scrapbook.from_payloads(read_private(path, again.private)) == scrapbook()


def test_her_scrapbook_does_not_open_to_another_persons_key(path) -> None:
    anna, bert = unlock(path, *ANNA), unlock(path, *BERT)
    write_private(path, anna.private, scrapbook().to_payloads())
    with pytest.raises(TamperedDocument):
        read_private(path, PrivateNotesKey(anna.private.id, bert.private.key))
    assert Scrapbook.from_payloads(read_private(path, bert.private)) == Scrapbook()
