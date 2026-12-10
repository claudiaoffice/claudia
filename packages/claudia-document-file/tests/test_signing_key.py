"""A signer's public key, kept with them in the document's list of people (E2.14, D2201, D2207).

The fixtures in ``fixtures/signing`` are throwaway keys made by GnuPG 2.4 (Ed25519, no passphrase): ``anna.pub.pgp``
and ``anna-other.pub.pgp`` are public keys, ``anna.sec.pgp`` is the secret key behind the first one. They are test data
and protect nothing."""

from pathlib import Path

import pytest

from claudia_document_file import (
    SigningKeyTaken,
    add_user,
    create_document,
    read_people,
    sealed_copy,
    set_signing_key,
)
from claudia_document_file.crypto import KdfParams
from claudia_document_file.signing_key import MAX_SIGNING_KEY_BYTES, check_public_key
from claudia_document_file.slots import Part, Role

CHEAP = KdfParams(iterations=1, memory_kib=64, lanes=1)
PASSWORD = "Correct-Horse-9"
FIXTURES = Path(__file__).parent / "fixtures" / "signing"
ANNA_PUBLIC = (FIXTURES / "anna.pub.pgp").read_bytes()
OTHER_PUBLIC = (FIXTURES / "anna-other.pub.pgp").read_bytes()
ANNA_SECRET = (FIXTURES / "anna.sec.pgp").read_bytes()


@pytest.fixture
def path(tmp_path):
    return tmp_path / "budget.claudia"


@pytest.fixture
def owner(path):
    return create_document(path, name="budget", app="computes", owner="Anna", password=PASSWORD, kdf=CHEAP)


def signing_key_of(path, keys, name):
    return next(p.signing_key for p in read_people(path, keys) if p.name == name)


# --- the first key is kept --------------------------------------------------------------------------------------


@pytest.mark.must_not_break("E2.14")
def test_a_document_keeps_the_first_public_key_it_gets_and_takes_the_same_key_again_without_change(path, owner):
    """The key risk of keeping public keys in documents: a second open must not replace or duplicate the key that the
    document already trusts for the person (D2202, D2207)."""
    assert signing_key_of(path, owner.keys, "Anna") == b""

    assert set_signing_key(path, owner.keys, "Anna", ANNA_PUBLIC) is True
    assert signing_key_of(path, owner.keys, "Anna") == ANNA_PUBLIC

    assert set_signing_key(path, owner.keys, "Anna", ANNA_PUBLIC) is False
    assert signing_key_of(path, owner.keys, "Anna") == ANNA_PUBLIC


def test_a_different_key_for_the_same_person_is_refused_and_the_first_one_stays(path, owner):
    set_signing_key(path, owner.keys, "Anna", ANNA_PUBLIC)
    with pytest.raises(SigningKeyTaken):
        set_signing_key(path, owner.keys, "Anna", OTHER_PUBLIC)
    assert signing_key_of(path, owner.keys, "Anna") == ANNA_PUBLIC


def test_the_key_is_given_to_that_person_only(path, owner):
    add_user(path, owner.keys, "Vera", "Another-Pass-7!", Role.EDITOR)
    set_signing_key(path, owner.keys, "Vera", ANNA_PUBLIC)
    assert signing_key_of(path, owner.keys, "Vera") == ANNA_PUBLIC
    assert signing_key_of(path, owner.keys, "Anna") == b""


def test_nobody_of_that_name_is_a_key_error(path, owner):
    with pytest.raises(KeyError):
        set_signing_key(path, owner.keys, "Nobody", ANNA_PUBLIC)


def test_the_content_key_is_enough_to_read_and_to_write_it(path, owner):
    content_only = {Part.CONTENT: owner.keys[Part.CONTENT]}
    assert set_signing_key(path, content_only, "Anna", ANNA_PUBLIC) is True
    assert signing_key_of(path, content_only, "Anna") == ANNA_PUBLIC


def test_without_the_content_key_nothing_is_written(path, owner):
    with pytest.raises(PermissionError):
        set_signing_key(path, {Part.HISTORY: owner.keys[Part.HISTORY]}, "Anna", ANNA_PUBLIC)


def test_a_sealed_copy_carries_the_key(path, owner, tmp_path):
    set_signing_key(path, owner.keys, "Anna", ANNA_PUBLIC)
    copy = tmp_path / "copy.claudia"
    copy.write_bytes(sealed_copy(path, "Anna", PASSWORD))
    assert signing_key_of(copy, owner.keys, "Anna") == ANNA_PUBLIC


# --- only a public key, as OpenPGP packets ----------------------------------------------------------------------


@pytest.mark.must_not_break("E2.14")
def test_a_secret_key_is_never_kept(path, owner):
    """The key risk of D2201 on the server's side: whatever a client sends, a secret key does not end up in the
    document. A secret key starts with a secret-key packet, which is refused before anything is written."""
    with pytest.raises(ValueError, match="secret"):
        set_signing_key(path, owner.keys, "Anna", ANNA_SECRET)
    assert signing_key_of(path, owner.keys, "Anna") == b""


def test_a_secret_subkey_behind_a_public_primary_key_is_refused():
    # Tag 6 (public key, new format, 1 byte) followed by tag 7 (secret subkey, new format, 1 byte).
    with pytest.raises(ValueError, match="secret"):
        check_public_key(bytes([0xC6, 0x01, 0x04, 0xC7, 0x01, 0x04]))


def test_new_format_packets_as_openpgp_js_writes_them_are_read():
    # Tag 6 with a two-octet length (192 bytes), then a user id (tag 13) with a one-octet length.
    body = bytes(192)
    check_public_key(bytes([0xC6, 0xC0, 0x00]) + body + bytes([0xCD, 0x03]) + b"abc")


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        (b"", "empty"),
        (b"-----BEGIN PGP PUBLIC KEY BLOCK-----\n", "not OpenPGP packets"),
        (bytes([0xCD, 0x03]) + b"abc", "does not start with a public key"),
        (bytes([0x98, 0x40, 0x04]), "cut off"),
        (bytes([0xC6, 0xFF, 0x00, 0x00]), "cut off"),
        (bytes([0xC6, 0xE1]) + bytes(2), "partial"),
        (bytes([0x9B]) + bytes(4), "unknown length"),
    ],
)
def test_what_is_not_a_public_key_is_refused_with_a_reason(data, reason):
    with pytest.raises(ValueError, match=reason):
        check_public_key(data)


def test_a_key_larger_than_the_limit_is_refused():
    big = bytes([0xC6, 0xFF]) + (MAX_SIGNING_KEY_BYTES).to_bytes(4, "big") + bytes(MAX_SIGNING_KEY_BYTES)
    with pytest.raises(ValueError, match="too large"):
        check_public_key(big)


def test_the_gnupg_fixture_is_a_public_key():
    check_public_key(ANNA_PUBLIC)
    check_public_key(OTHER_PUBLIC)
