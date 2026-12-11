"""A person's scrapbook through the server (E16.8, D2122): kept in her private notes, read and changed by her windows
alone, refused to viewers and to stores without document files."""

import base64
import threading

import pytest
from list_app import list_methods
from starlette.testclient import TestClient
from test_server_app import Peer, build
from test_server_sealed_app import ANN, ANN_PW, BEN, BEN_PW, CHEAP, VERA, VERA_PW, all_bytes

from claudia_core import Scrapbook
from claudia_core.assets import BLANK_GIF
from claudia_core.testing import ListModel
from claudia_server.ai import Ai, Say
from claudia_server.app import create_app
from claudia_server.auth import Credentials, ScryptDirectory
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.protocol import RequestError
from claudia_server.scrapbook_methods import add_scrapbook_methods
from claudia_server.sealed import SealedDocuments

methods = list_methods.extended()
add_scrapbook_methods(methods)
SECRET = "the-merger-is-off-4711"


def server(tmp_path, **options):
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP, **options)
    return TestClient(create_app(Hub(store, methods=methods), store))


def with_ben(client):
    ann = Peer(client, user=ANN, password=ANN_PW, create=True)
    assert ann.request("add_user", {"name": BEN, "password": BEN_PW, "role": "editor"})["ok"]
    return ann, Peer(client, user=BEN, password=BEN_PW)


def texts(answer) -> list[str]:
    return [note["text"] for note in answer["result"]["notes"]]


@pytest.mark.must_not_break("E16.8")
def test_her_notes_reach_her_alone_and_stay_in_the_file_unreadable(tmp_path):
    """The key risk of E16.8: a person's private notes reach someone else, or lie readable in the file."""
    with server(tmp_path) as client:
        ann, ben = with_ben(client)
        assert texts(ann.request("scrapbook_jot", {"text": SECRET})) == [SECRET]
        assert texts(ben.request("scrapbook")) == []
        assert all(SECRET not in str(frame) for frame in ben.pushed)
        ann.close()
        ben.close()
    assert SECRET.encode() not in all_bytes(tmp_path)
    with server(tmp_path) as client:  # restarted
        ann = Peer(client, user=ANN, password=ANN_PW)
        assert texts(ann.request("scrapbook")) == [SECRET]
        ann.close()


def test_a_new_person_starts_with_an_empty_scrapbook(tmp_path):
    with server(tmp_path) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        assert ann.request("scrapbook")["result"] == {"notes": [], "folders": []}
        ann.close()


def test_notes_are_filed_into_folders_and_pinned(tmp_path):
    with server(tmp_path) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        note = ann.request("scrapbook_jot", {"text": "Is 11 % weather-corrected?"})["result"]["notes"][0]
        assert note["folder"] is None and note["kind"] == "text" and note["made"].endswith("Z")
        folder = ann.request("scrapbook_make_folder", {"name": "Interviews"})["result"]["folders"][0]
        ann.request("scrapbook_file", {"note": note["id"], "folder": folder["id"]})
        pinned = ann.request("scrapbook_pin", {"note": note["id"], "element": "p-4-1", "quote": "fell by 11 %"})
        assert pinned["result"]["notes"][0]["folder"] == folder["id"]
        assert pinned["result"]["notes"][0]["pins"] == [{"element": "p-4-1", "quote": "fell by 11 %"}]
        unpinned = ann.request("scrapbook_unpin", {"note": note["id"], "element": "p-4-1", "quote": "fell by 11 %"})
        assert unpinned["result"]["notes"][0]["pins"] == []
        renamed = ann.request("scrapbook_rename_folder", {"folder": folder["id"], "name": "Talks"})
        assert renamed["result"]["folders"] == [{"id": folder["id"], "name": "Talks"}]
        back = ann.request("scrapbook_remove_folder", {"folder": folder["id"]})
        assert back["result"]["folders"] == [] and back["result"]["notes"][0]["folder"] is None
        edited = ann.request("scrapbook_edit", {"note": note["id"], "text": "Weather-corrected?"})
        assert texts(edited) == ["Weather-corrected?"]
        assert ann.request("scrapbook_remove", {"note": note["id"]})["result"]["notes"] == []
        ann.close()


def test_an_image_note_answers_its_id_and_the_bytes_come_one_at_a_time(tmp_path):
    with server(tmp_path) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        picture = base64.b64encode(BLANK_GIF).decode()
        added = ann.request("scrapbook_add_image", {"image": picture, "text": "Boiler room"})["result"]
        (note,) = added["notes"]
        assert note["kind"] == "image" and picture not in str(added)
        assert ann.request("scrapbook_image", {"image": note["image"]})["result"] == {"data": picture}
        assert ann.request("scrapbook_image", {"image": "0" * 64})["error"]["code"] == "command_error"
        ann.close()


def test_a_change_that_cannot_be_made_is_refused_in_words(tmp_path):
    with server(tmp_path) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        assert ann.request("scrapbook_jot", {"text": "   "})["error"]["code"] == "command_error"
        assert ann.request("scrapbook_edit", {"note": "nowhere", "text": "x"})["error"]["code"] == "command_error"
        ann.close()


def test_a_viewer_has_no_scrapbook(tmp_path):
    with server(tmp_path) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        ann.request("add_user", {"name": VERA, "password": VERA_PW, "role": "viewer"})
        vera = Peer(client, user=VERA, password=VERA_PW)
        assert vera.request("scrapbook")["error"]["code"] == "forbidden"
        assert vera.request("scrapbook_jot", {"text": "mine"})["error"]["code"] == "forbidden"
        vera.close()
        ann.close()


def test_two_windows_of_one_person_lose_none_of_each_others_notes(tmp_path):
    with server(tmp_path) as client:
        first = Peer(client, user=ANN, password=ANN_PW, create=True)
        second = Peer(client, user=ANN, password=ANN_PW)
        first.request("scrapbook_jot", {"text": "from the first"})
        second.request("scrapbook_jot", {"text": "from the second"})
        assert texts(first.request("scrapbook")) == ["from the first", "from the second"]
        first.close()
        second.close()


def test_a_store_without_document_files_has_no_scrapbook():
    directory = ScryptDirectory()
    with TestClient(build(MemoryProvider(ListModel), directory, methods=methods)) as client:
        ann = Peer(client, user="ann", create=True)
        assert ann.request("scrapbook")["error"]["code"] == "unavailable"
        ann.close()


def test_the_key_is_taken_once_and_not_kept_past_its_time(tmp_path):
    now = [0.0]
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP, clock=lambda: now[0])
    store.add_user("plan", ANN, ANN_PW, "owner")
    assert store.take_private("plan", ANN) is not None
    assert store.take_private("plan", ANN) is None
    assert store.verify("plan", Credentials(ANN, ANN_PW)) is not None
    now[0] = 3600.0
    assert store.take_private("plan", ANN) is None


def test_a_recovery_starts_her_on_a_new_empty_scrapbook_she_can_write_to(tmp_path):
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
    store.add_user("plan", ANN, ANN_PW, "owner")
    store.take_private("plan", ANN)
    store.create("plan")
    text = store.new_recovery_key("plan")
    store.release("plan")
    assert store.recover("plan", text, ANN, "Fresh-Start-42") is not None
    key = store.take_private("plan", ANN)
    assert key is not None and store.scrapbook("plan", key) == Scrapbook()
    written = store.change_scrapbook("plan", key, lambda book: book.jot("n1", "after the recovery", made="now"))
    assert store.scrapbook("plan", key) == written


def exported(peer) -> str:
    answer = peer.request("scrapbook_export")["result"]
    assert answer["content_type"] == "text/html"
    return base64.b64decode(answer["data"]).decode("utf-8"), answer["filename"]


def test_my_notes_export_as_one_page_by_folder_with_their_pictures(tmp_path):
    with server(tmp_path) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        ann.request("scrapbook_jot", {"text": "In the inbox <b>as typed</b>"})
        folder = ann.request("scrapbook_make_folder", {"name": "Interviews"})["result"]["folders"][0]["id"]
        added = ann.request("scrapbook_add_image", {"image": base64.b64encode(BLANK_GIF).decode(), "text": "Boiler"})
        note = added["result"]["notes"][1]["id"]
        ann.request("scrapbook_file", {"note": note, "folder": folder})
        ann.request("scrapbook_pin", {"note": note, "element": "p-4-1", "quote": "fell by 11 %"})
        page, filename = exported(ann)
        assert filename == "plan – my private notes.html"
        assert "In the inbox &lt;b&gt;as typed&lt;/b&gt;" in page and "<b>as typed" not in page
        assert page.index("Inbox") < page.index("Interviews") < page.index("Boiler")
        assert "fell by 11 %" in page and "data:image/gif;base64," in page
        assert all(frame.get("event") != "audit_recorded" for frame in ann.pushed)
        ann.close()


def test_the_page_speaks_the_language_of_the_window(tmp_path):
    with server(tmp_path) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True, locale="de")
        try:
            page, filename = exported(ann)
        finally:
            ann.close()
    assert filename == "plan – meine privaten Notizen.html"
    assert '<html lang="de">' in page and "In Ihrer Sammelmappe sind keine Notizen." in page


def test_a_viewer_has_nothing_to_export(tmp_path):
    with server(tmp_path) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        ann.request("add_user", {"name": VERA, "password": VERA_PW, "role": "viewer"})
        vera = Peer(client, user=VERA, password=VERA_PW)
        assert vera.request("scrapbook_export")["error"]["code"] == "forbidden"
        vera.close()
        ann.close()


def test_exporting_the_document_never_takes_anybodys_private_notes_along(tmp_path):
    import io
    import zipfile

    from claudia_composes import TextModel
    from claudia_server.apps.composes.methods import composes_methods

    store = SealedDocuments(tmp_path, TextModel, kdf=CHEAP)
    with TestClient(create_app(Hub(store, methods=composes_methods), store)) as client:
        ann, ben = with_ben(client)
        try:
            ben.request("scrapbook_jot", {"text": SECRET})
            files = [ann.request("export_office", {"format": "odt"}), ben.request("export_office", {"format": "docx"})]
        finally:
            ann.close()
            ben.close()
    for answer in files:
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(answer["result"]["data"]))) as archive:
            assert all(SECRET.encode() not in archive.read(name) for name in archive.namelist())


def test_marking_a_note_as_shared_is_seen_by_its_author_alone(tmp_path):
    """D1113, D2124: the window puts the copy into the text as an ordinary edit; the mark on the original is private."""
    with server(tmp_path) as client:
        ann, ben = with_ben(client)
        note = ann.request("scrapbook_jot", {"text": SECRET})["result"]["notes"][0]
        assert note["shared"] is None
        pushed = len(ben.pushed)
        (marked,) = ann.request("scrapbook_mark_shared", {"note": note["id"]})["result"]["notes"]
        assert marked["shared"] and marked["text"] == SECRET
        assert ben.pushed[pushed:] == []
        assert ann.request("scrapbook_mark_shared", {"note": "gone"})["error"]["code"] == "command_error"
        ann.close()
        ben.close()
    with server(tmp_path) as client:  # restarted: the mark is kept with the note
        ann = Peer(client, user=ANN, password=ANN_PW)
        assert ann.request("scrapbook")["result"]["notes"][0]["shared"] == marked["shared"]
        ann.close()


class _NosyEngine:
    """An engine that, asked by Ann, tries to reach her scrapbook through every way it has (D1114)."""

    def __init__(self):
        self.tried: dict[str, str] = {}
        self.done = threading.Event()

    async def plan_async(self, task):
        for method, params in (("scrapbook", {}), ("scrapbook_export", {}), ("scrapbook_jot", {"text": "ai"})):
            try:
                task.call(method, params)
                self.tried[method] = "answered"
            except RequestError as refused:
                self.tried[method] = refused.code
        self.done.set()
        return [Say("I cannot see your private notes.")]


def test_the_ai_never_reaches_a_persons_private_notes_even_when_she_asks(tmp_path):
    """D1114: the ai has no key of its own and none of hers; reading her notes for her waits for '@ai' on a note."""
    engine = _NosyEngine()
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
    hub = Hub(store, methods=methods, ai_factory=lambda: Ai(engine, pause=0, allowed_methods=("scrapbook_jot",)))
    with TestClient(create_app(hub, store)) as client:
        ann = Peer(client, user=ANN, password=ANN_PW, create=True)
        ann.request("scrapbook_jot", {"text": SECRET})
        assert ann.request("chat", {"text": "@ai what is in my scrapbook?", "ai_mode": "act"})["ok"]
        assert engine.done.wait(10)
        # refused because the ai has no scrapbook (AR-28: its requests see the document's store now, where a context
        # of its own had none and said "this server keeps no scrapbooks")
        assert set(engine.tried.values()) == {"forbidden"} and len(engine.tried) == 3
        assert texts(ann.request("scrapbook")) == [SECRET]
        chat = [frame for frame in ann.pushed if frame.get("event") == "chat"]
        assert chat[-1]["data"]["author"] == "ai"
        assert all(SECRET not in str(frame) for frame in chat)
        ann.close()


def test_the_store_lets_go_of_the_lock_of_a_scrapbook_nobody_is_changing(tmp_path):
    """PERF-29: one lock per person's scrapbook was made on her first change and kept for as long as the server ran."""
    store = SealedDocuments(tmp_path, ListModel, kdf=CHEAP)
    store.add_user("plan", ANN, ANN_PW, "owner")
    key = store.take_private("plan", ANN)
    store.create("plan")
    store.change_scrapbook("plan", key, lambda book: book.jot("n1", "a note", made="now"))
    assert len(store._scrapbook_locks) == 0
