"""A signer gives the open document her OpenPGP public key (E2.14 #914, D2201, D2207).

The desktop app calls ``set_signing_key`` when somebody with signing turned on opens a document. Who the key belongs to
is the person of the connection, never a name in the request; every role may give her own key, the ai may not; the
first key a document gets for a person stays (D2202). The fixture keys are throwaway GnuPG keys from
``claudia-document-file``'s tests.
"""

import base64
from pathlib import Path

import pytest
from starlette.testclient import TestClient
from test_server_app import Peer

from claudia_core.testing import ListModel
from claudia_document_file import KdfParams, read_people, unlock
from claudia_server.app import create_app
from claudia_server.auth import ScryptDirectory
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.sealed import SealedDocuments

CHEAP = KdfParams(iterations=1, memory_kib=64, lanes=1)
ANN, ANN_PW = "Annabelle", "Correct-Horse-9"
BEN, BEN_PW = "Bertram", "Battery-Staple-7"
VERA, VERA_PW = "Cornelia", "Purple-Monkey-5"
FIXTURES = Path(__file__).parents[2] / "claudia-document-file" / "tests" / "fixtures" / "signing"
PUBLIC = (FIXTURES / "anna.pub.pgp").read_bytes()
OTHER = (FIXTURES / "anna-other.pub.pgp").read_bytes()
SECRET = (FIXTURES / "anna.sec.pgp").read_bytes()


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


@pytest.fixture
def world(tmp_path):
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
    client = TestClient(create_app(Hub(store), store)).__enter__()
    ann = Peer(client, user=ANN, password=ANN_PW, create=True)
    ann.request("add_user", {"name": BEN, "password": BEN_PW, "role": "editor"})
    ann.request("add_user", {"name": VERA, "password": VERA_PW, "role": "viewer"})
    peers = [ann]
    yield client, ann, peers, tmp_path
    for peer in peers:
        peer.close()
    client.__exit__(None, None, None)


def join(client, peers, user, password):
    peer = Peer(client, user=user, password=password)
    peers.append(peer)
    return peer


def kept_keys(tmp_path):
    """The signing keys in the document file, read with the owner's keys as a reader of the file would."""
    path = next(tmp_path.rglob("*.claudia"))
    keys = unlock(path, ANN, ANN_PW).keys
    return {p.name: p.signing_key for p in read_people(path, keys)}


@pytest.mark.must_not_break("E2.14")
def test_my_public_key_is_kept_with_me_once_and_the_second_time_changes_nothing(world):
    """The key risk on the wire: opening a document again must neither add a second key nor replace the first."""
    _, ann, _, tmp_path = world
    first = ann.request("set_signing_key", {"key": b64(PUBLIC)})
    assert first["ok"] and first["result"] == {"kept": True}
    again = ann.request("set_signing_key", {"key": b64(PUBLIC)})
    assert again["ok"] and again["result"] == {"kept": False}
    assert kept_keys(tmp_path)[ANN] == PUBLIC


@pytest.mark.parametrize(("user", "password"), [(BEN, BEN_PW), (VERA, VERA_PW)])
def test_editors_and_viewers_give_their_own_key_too(world, user, password):
    client, _, peers, tmp_path = world
    answer = join(client, peers, user, password).request("set_signing_key", {"key": b64(PUBLIC)})
    assert answer["ok"], answer
    keys = kept_keys(tmp_path)
    assert keys[user] == PUBLIC
    assert keys[ANN] == b""


def test_another_key_for_me_is_refused_and_the_first_stays(world):
    _, ann, _, tmp_path = world
    ann.request("set_signing_key", {"key": b64(PUBLIC)})
    answer = ann.request("set_signing_key", {"key": b64(OTHER)})
    assert answer["ok"] is False and answer["error"]["code"] == "signing_key_taken"
    assert kept_keys(tmp_path)[ANN] == PUBLIC


@pytest.mark.must_not_break("E2.14")
def test_a_secret_key_sent_by_mistake_is_refused_and_not_kept(world):
    """D2201 on the server: whatever a client sends, no secret key ends up in the document."""
    _, ann, _, tmp_path = world
    answer = ann.request("set_signing_key", {"key": b64(SECRET)})
    assert answer["ok"] is False and answer["error"]["code"] == "bad_request"
    assert "secret" in answer["error"]["message"]
    assert kept_keys(tmp_path)[ANN] == b""


@pytest.mark.parametrize("key", ["not base64!", b64(b"-----BEGIN PGP PUBLIC KEY BLOCK-----")])
def test_what_is_not_a_binary_public_key_is_a_bad_request(world, key):
    _, ann, _, tmp_path = world
    answer = ann.request("set_signing_key", {"key": key})
    assert answer["ok"] is False and answer["error"]["code"] == "bad_request"
    assert kept_keys(tmp_path)[ANN] == b""


def test_a_server_that_keeps_no_document_files_has_no_signing_keys(tmp_path):
    client = TestClient(create_app(Hub(MemoryProvider(ListModel)), ScryptDirectory())).__enter__()
    try:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        answer = ann.request("set_signing_key", {"key": b64(PUBLIC)})
        assert answer["ok"] is False and answer["error"]["code"] == "unavailable"
        ann.close()
    finally:
        client.__exit__(None, None, None)
