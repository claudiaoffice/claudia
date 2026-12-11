"""Hosting documents: which are open, who is connected, what each of them receives (ported from the demo's hub tests).

No sockets: a connection is given a ``send`` callable, here a list, exactly as the WebSocket endpoint does.
"""

import asyncio
import json

import pytest
from list_app import list_methods

from claudia_core import Revision
from claudia_core.testing import FakeClock, Insert, Interval, ListModel
from claudia_server.auth import Account
from claudia_server.hub import Hub, HubError, MemoryProvider
from claudia_server.protocol import Effect, Limits, core_methods

INSERT = {"index": 0, "value": 5}


class Client:
    """A connected person: everything the server sent is in ``frames``."""

    def __init__(self, hosted, account, *, locale=None):
        self.frames: list[dict] = []
        kwargs = {} if locale is None else {"locale": locale}
        self.connection = hosted.connect(account, lambda text: self.frames.append(json.loads(text)), **kwargs)
        self._next = 0

    def request(self, method, params=None):
        self._next += 1
        self.connection.handle(json.dumps({"id": self._next, "method": method, "params": params}))
        return self.frames[-1]

    def events(self, name):
        return [f["data"] for f in self.frames if f.get("event") == name]

    def forget(self):
        self.frames.clear()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def provider(clock):
    return MemoryProvider(ListModel, clock=clock.time, lock_clock=clock.lock_time)


@pytest.fixture
def make_hub(provider, clock):
    def make(**options):
        options.setdefault("clock", clock.lock_time)
        options.setdefault("methods", list_methods)
        return Hub(provider, **options)

    return make


@pytest.fixture
def hub(make_hub):
    return make_hub()


@pytest.fixture
def hosted(hub):
    return asyncio.run(hub.open("plan", create=True))


# ------------------------------------------------------------------------------------------ documents
def test_create_open_and_not_found(hub):
    async def scenario():
        with pytest.raises(HubError) as missing:
            await hub.open("plan")
        assert missing.value.code == "not_found"
        created = await hub.open("plan", create=True)
        assert await hub.open("plan") is created, "one open document per id"
        assert hub.exists("plan") and not hub.exists("other")

    asyncio.run(scenario())


def test_creation_can_be_switched_off(make_hub):
    hub = make_hub(allow_create=False)
    with pytest.raises(HubError) as refused:
        asyncio.run(hub.open("plan", create=True))
    assert refused.value.code == "not_found"


@pytest.mark.parametrize("bad", ["", "../etc/passwd", "a/b", "a b", "x" * 65, ".hidden", "-dash", "a\nb", 7, None])
def test_document_ids_cannot_escape_or_surprise(hub, bad):
    with pytest.raises(HubError) as refused:
        asyncio.run(hub.open(bad, create=True))
    assert refused.value.code == "bad_request"


def test_a_document_that_cannot_be_opened_is_a_bad_request_not_a_crash(provider, make_hub):
    def broken(doc_id):
        raise ValueError("the file is damaged")

    provider.create("plan")
    provider.open = broken
    with pytest.raises(HubError) as refused:
        asyncio.run(make_hub().open("plan"))
    assert refused.value.code == "bad_request" and "damaged" in refused.value.message


def test_a_reopened_document_has_its_state_and_history(provider, make_hub, ann):
    async def scenario():
        first = make_hub()
        hosted = await first.open("plan", create=True)
        Client(hosted, ann).request("insert", INSERT)
        return await make_hub().open("plan")  # another hub on the same storage, as after a restart

    again = asyncio.run(scenario())
    assert again.document.model.items == [5] and again.document.revision == Revision("main", 1)
    assert again.document.history_for("ann").can_undo, "undo steps come back with the log"


# ------------------------------------------------------------------------------------------ requests
def test_every_request_gets_exactly_one_response(hosted, ann):
    client = Client(hosted, ann)
    client.forget()
    for raw in ('{"id": 1, "method": "ping"}', "not json", '{"id": 2, "method": "nope"}', '{"id": 3}', "[]"):
        before = len(client.frames)
        client.connection.handle(raw)
        assert len(client.frames) == before + 1 and "ok" in client.frames[-1], raw
    assert client.frames[1]["error"]["code"] == "bad_request" and client.frames[2]["error"]["code"] == "unknown_method"


def test_the_welcome_describes_the_document_and_the_people_in_it(hosted):
    ann, ben = Account("ann", "owner"), Account("ben", "editor")
    first = Client(hosted, ann)
    second = Client(hosted, ben)
    first.request("insert", INSERT)
    first.request("save_checkpoint", {"label": "start"})
    welcome = Client(hosted, Account("cleo", "viewer")).connection.welcome()
    assert (welcome["user"], welcome["role"], welcome["doc"], welcome["app"]) == ("cleo", "viewer", "plan", "test-list")
    assert welcome["revision"] == "main:2" and welcome["branch"] == "main" and welcome["limits"]["max_text"] > 0
    assert sorted(p["user"] for p in welcome["people"]) == ["ann", "ben"]
    assert welcome["checkpoints"] == [], "a viewer's welcome carries no history (D1261)"
    assert [c["label"] for c in first.connection.welcome()["checkpoints"]] == ["start"]
    assert second.connection.id != first.connection.id and first.connection.color != second.connection.color


def test_welcome_carries_the_connections_own_locale_and_falls_back_on_a_malformed_one(hosted):
    """E5.7, D31: the locale travels with the connection, not the document — each window gets its own back."""
    plain = Client(hosted, Account("ann", "owner"))
    assert plain.connection.welcome()["locale"] == "en"
    german = Client(hosted, Account("ben", "editor"), locale="de-DE")
    assert german.connection.welcome()["locale"] == "de-DE"
    garbled = Client(hosted, Account("cleo", "viewer"), locale="not a locale!")
    assert garbled.connection.welcome()["locale"] == "en"


def test_internal_errors_do_not_leak_details(hosted, ann):
    table = core_methods.extended()

    @table.method("boom", effect=Effect.READ)
    def _boom(ctx):
        """Fails."""
        raise RuntimeError("secret path /srv/keys")

    hosted.methods = table
    client = Client(hosted, ann)
    frame = client.request("boom")
    assert frame["error"] == {"code": "internal", "message": "internal server error"}
    assert client.request("ping")["ok"], "the connection survives"


def test_a_result_that_cannot_be_sent_becomes_an_internal_error(hosted, ann):
    table = core_methods.extended()

    @table.method("nan", effect=Effect.READ)
    def _nan(ctx):
        """Returns a value JSON cannot carry."""
        return {"x": float("nan")}

    hosted.methods = table
    assert Client(hosted, ann).request("nan")["error"]["code"] == "internal"


# ------------------------------------------------------------------------------------------ updates
def test_events_reach_everyone_and_arrive_before_the_response(hosted):
    ann, ben = Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    ann.forget(), ben.forget()
    response = ann.request("insert", INSERT)
    assert response["ok"] and ann.frames[-1] is response, "the response is last"
    assert [e["revision"] for e in ann.events("command")] == ["main:1"] and ben.events("command")[0]["author"] == "ann"
    assert ann.frames.index(next(f for f in ann.frames if f.get("event") == "command")) < len(ann.frames) - 1


def test_history_events_go_to_their_author_only(hosted):
    ann, ben = Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    ann.forget(), ben.forget()
    ann.request("insert", INSERT)
    assert ann.events("history")[-1]["undo_label"] == "Insert 5" and ben.events("history") == []


def test_each_user_has_their_own_undo_history(hosted):
    ann, ben = Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    ann.request("insert", INSERT)
    ben.request("insert", {"index": 1, "value": 6})
    assert ann.request("undo")["result"]["applied"] and hosted.document.model.items == [6]
    assert ben.request("history")["result"]["can_undo"] is True


def test_viewers_see_everything_but_cannot_write(hosted):
    ann, vera = Client(hosted, Account("ann", "owner")), Client(hosted, Account("vera", "viewer"))
    ann.request("insert", INSERT)
    assert vera.events("command")
    assert vera.request("insert", INSERT)["error"]["code"] == "forbidden"


def test_a_broken_client_never_breaks_the_edit(hosted):
    ann = Client(hosted, Account("ann", "owner"))

    def dead(text):
        raise BrokenPipeError

    broken = hosted.connect(Account("ben", "editor"), dead)
    assert ann.request("insert", INSERT)["ok"]
    assert broken.broken, "the transport is told to drop it"
    assert ann.request("insert", INSERT)["ok"]


def test_chat_for_one_person_reaches_only_sender_and_recipient(hosted):
    ann, ben, cleo = (Client(hosted, Account(n, "editor")) for n in ("ann", "ben", "cleo"))
    ann.request("chat", {"text": "@ben the secret"})
    ann.request("chat", {"text": "hello everybody"})
    assert [c["text"] for c in ben.events("chat")] == ["the secret", "hello everybody"]
    assert [c["text"] for c in ann.events("chat")] == ["the secret", "hello everybody"]
    assert [c["text"] for c in cleo.events("chat")] == ["hello everybody"]


def test_a_restore_moves_everybody_and_edits_in_flight_are_refused(hosted):
    ann, ben = Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    ann.request("insert", INSERT)
    ann.request("save_checkpoint", {"label": "good"})
    ann.request("insert", INSERT)
    seen_by_ben = ben.request("ping")["result"]["revision"]  # main:3
    ann.forget(), ben.forget()
    hosted.document.restore_checkpoint(1, author="ann")  # the server-side act (the wire method waits for the rules)
    for client in (ann, ben):
        assert [e["new"] for e in client.events("branch")] == ["restore-1"] and client.events("rebuilt")
    stale = ben.request("insert", {**INSERT, "base": seen_by_ben})
    assert stale["error"]["code"] == "stale" and hosted.document.model.items == [5]
    assert ben.request("snapshot")["result"]["branch"] == "restore-1"
    assert ben.request("insert", {**INSERT, "base": ben.request("ping")["result"]["revision"]})["ok"]


# ------------------------------------------------------------------------------------------ people
def test_joining_and_leaving_are_announced(hosted):
    ann = Client(hosted, Account("ann", "owner"))
    ann.forget()
    ben = Client(hosted, Account("ben", "editor"))
    assert ann.events("joined") == [{"id": ben.connection.id, "user": "ben", "color": ben.connection.color}]
    ben.connection.close()
    assert ann.events("left") == [{"id": ben.connection.id, "user": "ben"}]
    assert hosted.users() == ["ann"]


def test_closing_unsubscribes_but_keeps_the_undo_steps(hosted):
    ann = Client(hosted, Account("ann", "owner"))
    ann.request("insert", INSERT)
    ann.connection.close()
    ann.forget()
    hosted.document.execute(Insert(0, 1), author="ben")
    assert ann.frames == [] and hosted.document.history_for("ann").can_undo
    ann.connection.close()  # closing twice is harmless


def test_connection_limit_counts_people(make_hub):
    hub = make_hub(max_connections=2)
    hosted = asyncio.run(hub.open("plan", create=True))
    Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    with pytest.raises(HubError) as refused:
        hosted.connect(Account("cleo", "editor"), lambda text: None)
    assert refused.value.code == "unavailable"
    hosted.connect(Account.for_ai(), lambda text: None)  # the ai is not a person


def test_limits_come_from_the_hub(make_hub):
    hosted = asyncio.run(make_hub(limits=Limits(max_text=5)).open("plan", create=True))
    client = Client(hosted, Account("ann", "owner"))
    assert client.connection.welcome()["limits"]["max_text"] == 5
    assert client.request("chat", {"text": "toolong"})["error"]["code"] == "bad_request"


def test_colours_are_reused_only_when_everybody_is_taken(hosted):
    clients = [Client(hosted, Account(f"user{i}", "editor")) for i in range(9)]
    assert len({c.connection.color for c in clients[:8]}) == 8
    clients[3].connection.close()
    assert Client(hosted, Account("later", "editor")).connection.color == clients[3].connection.color


# ---------------------------------------------------------------------------------- presence and locks
def test_presence_is_shared_but_not_echoed(hosted):
    ann, ben = Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    ann.forget(), ben.forget()
    ben.request("presence", {"regions": [{"kind": "interval", "start": 0, "end": 2}]})
    shown = ann.events("ephemeral")
    assert shown and shown[0]["kind"] == "presence" and shown[0]["sender"] == "ben" and ben.events("ephemeral") == []
    assert [p["user"] for p in Client(hosted, Account("cleo", "viewer")).connection.welcome()["presence"]] == ["ben"]


def test_a_lock_rejects_everybody_else_and_ends_with_the_last_connection_of_its_owner(hosted):
    ann, ben = Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    ben.request("lock", {"regions": [{"kind": "interval", "start": 0, "end": 1}]})
    assert ann.request("insert", INSERT)["error"]["code"] == "locked"
    second_window = Client(hosted, Account("ben", "editor"))
    ben.connection.close()
    assert ann.request("insert", INSERT)["error"]["code"] == "locked", "his other window keeps it"
    second_window.connection.close()
    assert ann.request("insert", INSERT)["ok"]
    assert hosted.document.presence.of("ben") is None


def test_a_lock_lapses_when_its_owner_goes_quiet(make_hub, clock):
    hub = make_hub(edit_timeout=30)
    hosted = asyncio.run(hub.open("plan", create=True))
    ann, ben = Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    ben.request("lock", {"regions": [{"kind": "interval", "start": 0, "end": 1}]})
    ann.forget()
    clock.advance(29)
    hub.sweep()
    assert ann.request("insert", INSERT)["error"]["code"] == "locked"
    clock.advance(2)
    hub.sweep()
    assert ann.events("ephemeral")[-1]["data"]["locked"] is False, "others are told the lock is gone"
    assert ann.request("insert", INSERT)["ok"]
    assert hosted.document.presence.of("ben") is not None, "his presence stays"


def test_a_lock_moves_with_the_edits_of_others(hosted):
    ann, ben = Client(hosted, Account("ann", "owner")), Client(hosted, Account("ben", "editor"))
    ann.request("insert", INSERT)
    ann.request("insert", {"index": 1, "value": 6})
    ben.request("lock", {"regions": [{"kind": "interval", "start": 1, "end": 2}]})
    assert ann.request("insert", INSERT)["ok"]  # inserted in front of his element
    assert hosted.document.presence.of("ben").regions == (Interval(2, 3),)


# ------------------------------------------------------------------------------------------ housekeeping
def test_idle_documents_are_unloaded_but_busy_ones_are_not(make_hub, clock):
    hub = make_hub(idle_unload=60)
    quiet = asyncio.run(hub.open("quiet", create=True))
    busy = asyncio.run(hub.open("busy", create=True))
    present = Client(busy, Account("ann", "owner"))
    clock.advance(61)
    hub.sweep()
    assert hub.is_loaded("busy") and not hub.is_loaded("quiet")
    assert asyncio.run(hub.open("quiet")) is not quiet, "it is loaded again from storage"
    present.connection.close()
    clock.advance(61)
    hub.sweep()
    assert not hub.is_loaded("busy")


def test_start_and_stop_run_the_housekeeping(make_hub, clock):
    """The running hub sweeps by itself: an idle document is let go without anybody calling ``sweep``. (It slept
    30 ms and checked nothing; PROC-66.)"""

    async def scenario():
        hub = make_hub(sweep_interval=0.01, idle_unload=60)
        await hub.open("quiet", create=True)
        clock.advance(61)
        await hub.start()
        for _ in range(1000):  # polls for at most ten seconds; a running sweep needs one interval
            if not hub.is_loaded("quiet"):
                break
            await asyncio.sleep(0.01)
        swept = not hub.is_loaded("quiet")  # before stop, which lets go of everything anyway
        await hub.stop()
        await hub.stop()  # twice is harmless
        return swept

    assert asyncio.run(scenario()), "the housekeeping let go of the idle document"


def test_a_documents_worker_is_reachable_and_stopped_with_the_hub(make_hub):
    async def scenario():
        hub = make_hub()
        jobs = hub.executor_for("plan")
        assert await jobs.snapshot("export", pow, 2, 10) == 1024
        assert hub.executor_for("plan") is jobs and hub.executor_for("other") is not jobs
        await hub.stop()  # ends every document's worker; harmless to call again
        await hub.stop()

    asyncio.run(scenario())


def test_the_hub_ends_a_documents_worker_before_it_lets_the_document_go(make_hub, provider):
    """CODE-141: a heavy result that came back while the documents were being let go was committed to a store
    already closed, and lost. Stopping the workers first fails the jobs still running instead, before any store
    closes; what they would have made is computed again after the restart."""
    happened = []

    async def scenario():
        hub = make_hub()
        await hub.open("plan", create=True)
        jobs = hub.executor_for("plan")
        stop = jobs.stop

        async def stopped():
            happened.append("worker stopped")
            await stop()

        jobs.stop = stopped
        release = provider.release
        provider.release = lambda doc_id: (happened.append(f"{doc_id} let go"), release(doc_id))[1]
        await hub.stop()

    asyncio.run(scenario())
    assert happened == ["worker stopped", "plan let go"]


def test_a_worker_made_while_the_hub_stops_is_stopped_too(make_hub, provider):
    """CODE-141, from the review: a request that made a document's worker while the documents were being let go of
    (an import) left a worker that nothing stopped."""
    stopped = []

    async def scenario():
        hub = make_hub()
        await hub.open("plan", create=True)
        release = provider.release

        def releasing(doc_id):
            late = hub.executor_for("imported")
            stop = late.stop

            async def recorded():
                stopped.append("imported")
                await stop()

            late.stop = recorded
            release(doc_id)

        provider.release = releasing
        await hub.stop()

    asyncio.run(scenario())
    assert stopped == ["imported"]


def test_the_hub_bounds_the_heavy_jobs_of_its_documents_by_its_tokens(make_hub):
    from claudia_server.document_executor import LocalTokens

    tokens = LocalTokens(3)
    hub = make_hub(tokens=tokens)
    assert hub.executor_for("plan").tokens is tokens


def test_a_workbook_document_gets_a_heavy_dispatcher_on_its_own_executor():
    """Only a workbook has heavy formula calls to dispatch (D37, D1314); ``ListModel`` (every other test in this
    file) has no ``calc`` at all, so this one builds its own hub on ``WorkbookModel`` instead."""
    from claudia_computes import WorkbookModel

    async def scenario():
        hub = Hub(MemoryProvider(WorkbookModel))
        hosted = await hub.open("book", create=True)
        assert hosted.heavy_dispatch is not None
        assert hosted.heavy_dispatch.executor is hosted.executor is hub.executor_for("book")

    asyncio.run(scenario())


def test_a_non_workbook_document_gets_no_heavy_dispatcher(hosted):
    assert hosted.heavy_dispatch is None


# ------------------------------------------------------------------------------------ a picture's path (E10.8, SEC-27)
def _picture_everyone_reads(source_path):
    """Ann imports a picture with ``source_path``; what Ann (owner), Ben (editor) and Vera (viewer) are each given of
    it: the import record in the pushed ``objects`` event and in the ``slide`` answer, and as JSON text the
    ``snapshot``'s state and an export's content, and for Ann the history of an owner's export."""
    import base64
    import struct

    from claudia_creates import SlideModel
    from claudia_document_file import read_export
    from claudia_server.apps.creates.methods import creates_methods

    header = b"GIF89a" + struct.pack("<HHBBB", 20, 10, 0, 0, 0)
    frame = b"\x2c" + struct.pack("<HHHH", 0, 0, 20, 10) + b"\x00" + b"\x02\x01\x00\x00"
    gif = base64.b64encode(header + frame + b"\x3b").decode("ascii")
    hub = Hub(MemoryProvider(SlideModel), methods=creates_methods)
    hosted = asyncio.run(hub.open("talk", create=True))
    people = {
        "ann": Client(hosted, Account("ann", "owner")),
        "ben": Client(hosted, Account("ben", "editor")),
        "vera": Client(hosted, Account("vera", "viewer")),
    }
    picture = {"slide": "s1", "x": 0, "y": 0, "w": 400, "h": 200, "data": gif, "alt": "a chart"}
    people["ann"].request("add_image", picture | {"source_name": "chart.gif", "source_path": source_path})

    def exported(client, **params):
        return read_export(base64.b64decode(client.request("export_claudia", params)["result"]["data"]))

    seen = {}
    for name, client in people.items():
        (pushed,) = client.events("objects")[-1]["changed"]
        (answered,) = client.request("slide", {"slide": "s1"})["result"]["objects"]
        state = client.request("snapshot")["result"]["state"]
        seen[name] = {
            "event": pushed["imported"],
            "slide": answered["imported"],
            "snapshot": json.dumps(state),
            "export": json.dumps(exported(client).state),
        }
    seen["ann"]["history"] = b"".join(exported(people["ann"], include_history=True).history or []).decode()
    return seen


def test_a_saved_picture_path_is_the_same_for_everyone_who_can_open_the_document():
    path = "/Users/ann/Documents/chart.gif"
    seen = _picture_everyone_reads(path)
    for name, parts in seen.items():
        assert parts["event"]["source_path"] == path, name
        assert parts["slide"]["source_path"] == path, name
        assert json.dumps(path) in parts["snapshot"], name
        assert json.dumps(path) in parts["export"], name


def test_a_picture_imported_without_its_path_has_no_path_anywhere():
    seen = _picture_everyone_reads("")
    for name, parts in seen.items():
        assert parts["event"]["source_path"] is None, name
        assert parts["slide"]["source_path"] is None, name
        for where, part in parts.items():
            text = (part if isinstance(part, str) else json.dumps(part)).replace(" ", "")
            assert '"source_path":""' not in text, (name, where)
    assert "source_path" in seen["ann"]["history"], "the history does hold the picture's import record"


def test_a_late_answer_is_written_as_json_once(make_hub, monkeypatch):
    """PERF-31: a late answer was turned into JSON to check that it can be sent, and then again to send it; an
    export's answer can be large. It is written once, and the text checked is the text sent."""
    import claudia_server.hub as hub_module
    from claudia_server.protocol import Later

    written = []
    as_text = hub_module._as_text
    monkeypatch.setattr(hub_module, "_as_text", lambda frame: written.append(frame) or as_text(frame))

    async def scenario():
        hosted = await make_hub().open("plan", create=True)
        frames = []
        connection = hosted.connect(Account("ann", "owner"), lambda text: frames.append(json.loads(text)))
        written.clear()

        async def work():
            return {"file": "x" * 1000}

        connection._answer_later(7, Later(work()))
        await asyncio.gather(*connection._late)
        return frames

    frames = asyncio.run(scenario())
    assert frames[-1] == {"id": 7, "ok": True, "result": {"file": "x" * 1000}}
    assert [frame.get("id") for frame in written] == [7]


def test_the_hub_stops_noticing_heavy_formulas_before_it_ends_the_workers():
    """CODE-141, "the hub stops taking heavy results": a workbook's dispatcher no longer watches for heavy work."""
    from claudia_computes import WorkbookModel

    closed = []

    async def scenario():
        hub = Hub(MemoryProvider(WorkbookModel))
        hosted = await hub.open("book", create=True)
        close = hosted.heavy_dispatch.close
        hosted.heavy_dispatch.close = lambda: (closed.append("book"), close())[1]
        await hub.stop()

    asyncio.run(scenario())
    assert closed == ["book"]
