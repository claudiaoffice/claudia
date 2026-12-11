"""A download carries the fonts a document keeps only while a style asks for them (E3.13 slice g, D1044): the file a
person takes home does not grow with every font that was ever tried. The document on the server keeps them all."""

import base64
import hashlib

from starlette.testclient import TestClient
from test_server_app import Peer

from claudia_composes import TextModel
from claudia_document_file import KdfParams, read_fonts, unlock
from claudia_fonts.testing import make_font
from claudia_server.app import create_app
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.hub import Hub
from claudia_server.sealed import SealedDocuments

CHEAP = KdfParams(iterations=1, memory_kib=64, lanes=1)
ANN, ANN_PW = "Annabelle", "Correct-Horse-9"


def font(tmp_path, family):
    return make_font(tmp_path / f"{family.replace(' ', '')}.ttf", family).read_bytes()


def fonts_in_download(tmp_path, peer):
    answer = peer.request("download_claudia", {"password": ANN_PW})
    assert answer["ok"], answer
    copy = tmp_path / "copy" / "plan.claudia"
    copy.parent.mkdir(exist_ok=True)
    copy.write_bytes(base64.b64decode(answer["result"]["data"]))
    return set(read_fonts(copy, unlock(copy, ANN, ANN_PW).keys))


def use(peer, family, style="body"):
    answer = peer.request("change_style", {"style": style, "set": {"font-family": family}})
    assert answer["ok"], answer


def test_a_download_leaves_out_a_kept_font_no_style_asks_for_any_more(tmp_path):
    store = SealedDocuments(tmp_path / "docs", TextModel, kdf=CHEAP)
    with TestClient(create_app(Hub(store, methods=composes_methods), store)) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        serif, sans = font(tmp_path, "Source Serif 4"), font(tmp_path, "Kept Sans")
        store.keep_fonts("plan", [serif, sans])
        use(ann, "Source Serif 4")
        use(ann, "Kept Sans", style="title")
        assert fonts_in_download(tmp_path, ann) == {hashlib.sha256(serif).hexdigest(), hashlib.sha256(sans).hexdigest()}
        use(ann, "Fraunces", style="title")
        assert fonts_in_download(tmp_path, ann) == {hashlib.sha256(serif).hexdigest()}
        assert len(store.kept_fonts("plan")) == 2, "the server's copy never shrinks by itself"
        ann.close()


def test_a_download_with_the_history_keeps_the_fonts_a_checkpoint_asked_for(tmp_path):
    store = SealedDocuments(tmp_path / "docs", TextModel, kdf=CHEAP)
    with TestClient(create_app(Hub(store, methods=composes_methods), store)) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        serif = font(tmp_path, "Source Serif 4")
        store.keep_fonts("plan", [serif])
        use(ann, "Source Serif 4")
        assert ann.request("save_checkpoint", {"label": "Draft 1"})["ok"]
        use(ann, "Fraunces")
        assert fonts_in_download(tmp_path, ann) == {hashlib.sha256(serif).hexdigest()}
        ann.close()
