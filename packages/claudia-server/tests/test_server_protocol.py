"""The wire protocol without a web framework: which requests exist, what they accept, what they do (E3.1).

Ported from the demo's protocol tests and rewritten for the kernel: one generic method table that every app extends,
edits carry the revision they were made against, and the errors of the kernel have their own codes.
"""

import base64
import json
from pathlib import Path

import pytest
from list_app import list_methods

from claudia_composes import TextModel
from claudia_computes import WorkbookModel
from claudia_core import Document, MemoryStore, Revision
from claudia_core.testing import Insert, Interval, Remove
from claudia_creates import SlideModel
from claudia_document_file import read_export
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.apps.computes.methods import computes_methods
from claudia_server.apps.creates.methods import creates_methods
from claudia_server.auth import Account
from claudia_server.protocol import (
    DEFAULT_LOCALE,
    ERROR_CODES,
    Context,
    Effect,
    Limits,
    MethodTable,
    RequestError,
    core_methods,
    normalize_locale,
    parse_request,
)


def ctx_for(doc, account, *, users=("ann", "ben"), limits=None, locale="en"):
    return Context(doc, account, limits or Limits(), users=lambda: list(users), lock_seconds=30.0, locale=locale)


def call(doc, account, name, params=None, *, table=list_methods, **options):
    return table.dispatch(ctx_for(doc, account, **options), name, params)


INSERT = {"index": 0, "value": 5}


# ------------------------------------------------------------------------------------------ the table
def test_every_method_is_documented_and_described():
    description = core_methods.describe(Limits())
    assert description["protocol"] == 3 and description["errors"].keys() == ERROR_CODES.keys()
    for name, info in description["methods"].items():
        assert info["doc"], f"{name} has no description"
    assert {
        "ping",
        "snapshot",
        "changes_since",
        "undo",
        "redo",
        "save_checkpoint",
        "checkpoints",
        "branches",
        "history",
        "presence",
        "lock",
        "unlock",
        "chat",
        "users",
    } <= set(description["methods"])
    json.dumps(description)  # it is served as JSON


def test_the_description_names_every_event_the_server_can_send():
    """A client (the web tests' fake server, E11.7) checks an event against it: the state events of the apps are in it,
    each with a word on what it is, and the ones that are documented keep their own."""
    from claudia_server.audience import EVENT_RULES
    from claudia_server.protocol import EVENTS, STATE_EVENT

    events = core_methods.describe(Limits())["events"]
    assert events.keys() == set(EVENT_RULES) | set(EVENTS)
    assert events["cells"] == STATE_EVENT and events["command"] == EVENTS["command"]


def test_restoring_and_switching_are_not_on_the_wire_yet():
    """Who may restore a checkpoint or switch the line in a live session is not decided (E3.1 notes)."""
    assert "restore" not in core_methods.names() and "switch" not in core_methods.names()


@pytest.mark.must_not_break("E11.13")
def test_a_method_registered_twice_fails_at_start_up():
    """The key risk of E11.13 (AR-24): a later registration of a name quietly replaced the earlier one, so which
    method a person reached depended on the order an app's table was built in."""
    table = core_methods.extended()
    with pytest.raises(ValueError, match="ping"):
        table.method("ping", effect=Effect.READ)(lambda ctx: "again")


def test_a_method_that_says_it_replaces_another_replaces_it():
    def mine(ctx):
        """Mine."""

    table = core_methods.extended()
    table.method("ping", effect=Effect.READ, replaces=True)(mine)
    assert table.describe(Limits())["methods"]["ping"]["doc"] == "Mine."
    assert core_methods.describe(Limits())["methods"]["ping"]["doc"] != "Mine.", "the table it extends keeps its own"


def test_a_method_that_says_it_replaces_another_needs_one_to_replace():
    with pytest.raises(ValueError, match="nothing_here"):
        MethodTable().method("nothing_here", effect=Effect.READ, replaces=True)(lambda ctx: None)


def test_a_table_includes_the_methods_of_another_once():
    def mine(ctx):
        """Mine."""

    own = MethodTable()
    own.method("mine", effect=Effect.READ)(mine)
    table = core_methods.extended()
    table.include(own)
    assert table.describe(Limits())["methods"]["mine"]["doc"] == "Mine."
    with pytest.raises(ValueError, match="mine"):
        table.include(own)


@pytest.mark.parametrize("table", [composes_methods, computes_methods, creates_methods])
def test_every_app_exports_through_one_door(table, doc, ann):
    """``export_office`` is registered the same way for all three apps (AR-24): a late read that leaves the document
    in a readable form, refused for a format of another app with the same words."""
    exported = table.describe(Limits())["methods"]["export_office"]
    assert exported["effect"] == "read" and exported["late"] is True
    with pytest.raises(RequestError) as refused:
        table.dispatch(ctx_for(doc, ann), "export_office", {"format": "pdf"})
    assert refused.value.code == "bad_request" and 'format must be "' in refused.value.message


# ---------------------------------------------------------------------------------------- reading
def test_ping_snapshot_and_lines(doc, ann):
    doc.execute(Insert(0, 7), author="ben")
    assert call(doc, ann, "ping") == {"revision": "main:1", "branch": "main"}
    snap = call(doc, ann, "snapshot")
    assert snap["state"] == {"items": [7]} and snap["revision"] == "main:1" and snap["app"] == "test-list"
    assert call(doc, ann, "branches") == [{"name": "main", "head": "main:1", "active": True, "forked_from": None}]


def test_the_empty_document_has_no_revision(doc, ann):
    assert call(doc, ann, "ping")["revision"] is None


def test_changes_since_brings_a_replica_up_to_date(doc, ann):
    for i in range(3):
        doc.execute(Insert(i, i), author="ben")
    entries = call(doc, ann, "changes_since", {"revision": "main:1"})
    assert [e["rev"] for e in entries] == ["main:2", "main:3"] and entries[0]["command"]["k"] == "list.Insert"
    assert len(call(doc, ann, "changes_since", {})) == 3  # nothing known yet: everything


def test_changes_since_a_revision_of_an_abandoned_line_says_reload(doc, ann):
    doc.execute(Insert(0, 1), author="ben")
    doc.save_checkpoint("ben", "good")
    doc.execute(Insert(0, 2), author="ben")  # main:3
    doc.restore_checkpoint(1, author="ben")
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "changes_since", {"revision": "main:3"})
    assert caught.value.code == "stale"


# ------------------------------------------------------------------------------------------ locale (E5.7, D31)
def test_normalize_locale_accepts_a_wellformed_tag_and_falls_back_on_anything_else():
    for tag in ("en", "de-DE", "pt-BR", "zh-Hans"):
        assert normalize_locale(tag) == tag
    for bad in (None, 7, "", "x", "de_DE", "not a locale!", "x" * 36):
        assert normalize_locale(bad) == DEFAULT_LOCALE


def test_context_locale_defaults_and_is_carried_through_to_a_method(doc, ann):
    assert ctx_for(doc, ann).locale == DEFAULT_LOCALE
    table = core_methods.extended()

    @table.method("echo_locale", "", write=False, effect=Effect.READ)
    def _echo(ctx):
        """Report the connection's own locale, for the test."""
        return {"locale": ctx.locale}

    ctx = Context(doc, ann, Limits(), users=lambda: ["ann"], lock_seconds=30.0, locale="de-DE")
    assert table.dispatch(ctx, "echo_locale", None) == {"locale": "de-DE"}


def test_set_locale_changes_the_language_of_the_window_and_normalizes_it(doc, ann):
    """D323: the person switches the interface language while connected; the next answer is in it."""
    chosen = []
    ctx = Context(doc, ann, Limits(), users=lambda: ["ann"], lock_seconds=30.0, set_locale=chosen.append)
    assert core_methods.dispatch(ctx, "set_locale", {"locale": "de"}) == {"locale": "de"}
    assert core_methods.dispatch(ctx, "set_locale", {"locale": "not a locale!"}) == {"locale": DEFAULT_LOCALE}
    assert chosen == ["de", DEFAULT_LOCALE]


def test_a_viewer_may_set_their_own_locale(doc):
    viewer = Account("vera", "viewer")
    assert core_methods.dispatch(ctx_for(doc, viewer), "set_locale", {"locale": "de"}) == {"locale": "de"}


def test_request_error_detail_is_only_in_to_dict_when_given():
    assert RequestError("locked", "x").to_dict() == {"code": "locked", "message": "x"}
    assert RequestError("locked", "x", detail="region_held").to_dict() == {
        "code": "locked",
        "message": "x",
        "detail": "region_held",
    }


# ---------------------------------------------------------------------------------------- writing
def test_an_apps_method_executes_its_change_as_the_account(doc, ann):
    result = call(doc, ann, "insert", INSERT)
    assert result == {"revision": "main:1"} and doc.model.items == [5]
    assert doc.log.get(Revision("main", 1)).author == "ann"


def test_an_edit_with_the_base_the_client_saw(doc, ann):
    doc.execute(Insert(0, 1), author="ben")
    call(doc, ann, "insert", {**INSERT, "base": "main:1"})
    assert doc.model.items == [5, 1]


def test_an_edit_in_flight_during_a_restore_is_refused_with_stale(doc, ann):
    doc.execute(Insert(0, 1), author="ben")  # main:1
    doc.save_checkpoint("ben", "good")  # main:2
    doc.execute(Insert(0, 2), author="ben")  # main:3
    doc.restore_checkpoint(1, author="ben")
    before = doc.model.serialize()
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "insert", {**INSERT, "base": "main:3"})
    assert caught.value.code == "stale" and "reload" in caught.value.message.lower()
    assert caught.value.detail == "stale_edit"
    assert doc.model.serialize() == before


def test_a_change_the_model_refuses_changes_nothing(doc, ann):
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "remove", {"index": 9})
    assert caught.value.code == "command_error" and doc.revision is None


def test_no_method_takes_a_change_in_its_stored_form():
    """D2016: a person's change comes in only through an app's named methods and their checks. There is no method
    that runs a change sent as `{k, s, d}` (the protocol's `apply` until 2026-11-26: SEC-25, SEC-30)."""
    for table in (core_methods, composes_methods, computes_methods, creates_methods):
        assert "apply" not in table.names()
        methods = table.describe(Limits())["methods"]
        assert not [name for name, info in methods.items() for p in info["params"] if p["name"] == "command"]


def test_a_lock_held_by_a_colleague_refuses_the_edit(doc, ann, ben):
    doc.lock("ben", [Interval(0, 1)], ttl=30)
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "insert", INSERT)
    assert caught.value.code == "locked" and "ben" in caught.value.message
    assert caught.value.detail == "region_held"
    call(doc, ben, "insert", INSERT)  # his own lock does not stop him


def test_viewers_may_read_but_not_write(doc, vera):
    assert call(doc, vera, "snapshot")["state"] == {"items": []}
    for name, params in (
        ("insert", INSERT),
        ("undo", None),
        ("redo", None),
        ("chat", {"text": "hi"}),
        ("save_checkpoint", None),
        ("lock", {"regions": []}),
        ("unlock", None),
    ):
        with pytest.raises(RequestError) as caught:
            call(doc, vera, name, params)
        assert caught.value.code == "forbidden", name


# ------------------------------------------------------------------------- SEC-10: an account's own allow-list
def test_an_account_may_be_restricted_to_an_allow_list_of_write_methods(doc, ann):
    restricted = Account(ann.user, ann.role, allowed_methods=frozenset({"insert"}))
    call(doc, restricted, "insert", INSERT)  # "insert" is in its allow-list
    assert doc.model.items == [5]
    with pytest.raises(RequestError) as caught:
        call(doc, restricted, "undo")  # "undo" is not
    assert caught.value.code == "forbidden" and "undo" in caught.value.message
    assert doc.model.items == [5], "the refused call changed nothing"
    assert call(doc, restricted, "ping")["revision"] == "main:1", "reading is never limited by the allow-list"


def test_an_ordinary_account_has_no_allow_list_and_is_limited_only_by_its_role(doc, ann):
    assert ann.allowed_methods is None
    call(doc, ann, "insert", INSERT)
    call(doc, ann, "undo")
    assert doc.model.items == []


SENDERS = Path(__file__).with_name("command_senders.json")


def test_every_kind_of_change_is_in_the_reviewed_list_with_who_may_send_it():
    """D2007: a new kind of change cannot come in unreviewed: it is added to tests/command_senders.json as "person" (an
    app's method makes it for a person) or "server" (made only through the server's own methods)."""
    reviewed = json.loads(SENDERS.read_text(encoding="utf-8"))
    actual = {}
    for model in (TextModel, WorkbookModel, SlideModel):
        for kind in model.registry.schemas():
            actual[kind] = model.registry.class_of(kind).sender
    assert set(actual) - set(reviewed) == set(), (
        "a new kind of change: say who may send it in tests/command_senders.json"
    )
    assert set(reviewed) - set(actual) == set(), (
        "a kind of change was removed: remove it from tests/command_senders.json"
    )
    assert {kind: sender for kind, sender in actual.items() if sender != reviewed[kind]} == {}, (
        "declared and reviewed differ"
    )


# --------------------------------------------------------------------------------------- undo / redo
def test_undo_and_redo_are_per_account(doc, ann, ben):
    call(doc, ann, "insert", INSERT)
    call(doc, ben, "insert", {"index": 1, "value": 6})
    assert call(doc, ann, "history") == {
        "can_undo": True,
        "can_redo": False,
        "undo_label": "Insert 5",
        "redo_label": "",
    }
    assert call(doc, ann, "undo")["applied"] is True and doc.model.items == [6]
    assert call(doc, ann, "history")["can_redo"] is True
    assert call(doc, ann, "redo")["applied"] is True and doc.model.items == [5, 6]
    assert call(doc, ann, "undo")["applied"] is True and call(doc, ann, "undo") == {"applied": False, "revision": None}


def test_undo_that_would_overwrite_a_colleague_is_a_conflict(doc, ann, ben):
    call(doc, ann, "insert", INSERT)
    doc.execute(Remove(0), author="ben")  # ben removed the element ann inserted
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "undo")
    assert caught.value.code == "conflict" and "ben" in caught.value.message
    assert caught.value.detail == "undo_conflict"


def test_a_refused_undo_or_redo_is_said_in_the_readers_language(doc, ann, ben):
    """UX-121: the sentence around a refused undo was made in English by the kernel, so a German reader got it in
    English. It now carries its template, as a model's refusal does, and is said in her language."""
    from claudia_server.i18n import localized

    call(doc, ann, "insert", INSERT)
    doc.execute(Remove(0), author="ben")
    with pytest.raises(RequestError) as undoing:
        call(doc, ann, "undo")
    assert localized(undoing.value.message, "de") == (
        "ben hat das nach Ihnen geändert (Remove). „Insert 5“ rückgängig zu machen, würde diese Arbeit überschreiben."
    )
    assert localized(undoing.value.message, "en") == (
        "ben changed this after you (Remove). Undoing “Insert 5” would overwrite their work."
    )


def test_undo_into_a_lock_is_refused(doc, ann, ben):
    call(doc, ann, "insert", INSERT)
    doc.lock("ben", [Interval(0, 1)], ttl=30)
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "undo")
    assert caught.value.code == "locked"


# ---------------------------------------------------------------------------------------- checkpoints
def test_checkpoints_are_saved_and_listed(doc, ann):
    call(doc, ann, "insert", INSERT)
    assert call(doc, ann, "save_checkpoint", {"label": "first"})["saved"] is True
    assert call(doc, ann, "save_checkpoint", {})["saved"] is False  # nothing changed
    listed = call(doc, ann, "checkpoints")
    assert [(c["number"], c["label"], c["author"]) for c in listed] == [(1, "first", "ann")]


# --------------------------------------------------------------------------------- presence and locks
def test_presence_is_allowed_for_viewers_and_shows_where_one_is(doc, vera, ann):
    seen = []
    doc.subscribe(seen.append)
    call(doc, vera, "presence", {"regions": [{"kind": "interval", "start": 0, "end": 2}]})
    assert doc.presence.of("vera").regions == (Interval(0, 2),)
    assert any(getattr(e, "message", None) and e.message.kind == "presence" for e in seen)


def test_presence_regions_are_validated(doc, ann):
    for bad in ("x", [1], [{"kind": "interval"}], [{"kind": "interval", "start": 0, "end": 1}] * 17):
        with pytest.raises(RequestError) as caught:
            call(doc, ann, "presence", {"regions": bad})
        assert caught.value.code == "bad_request", bad


def test_a_lock_is_taken_held_and_released(doc, ann, ben):
    call(doc, ann, "lock", {"regions": [{"kind": "interval", "start": 0, "end": 1}]})
    with pytest.raises(RequestError) as caught:
        call(doc, ben, "lock", {"regions": [{"kind": "interval", "start": 0, "end": 3}]})
    assert caught.value.code == "locked"
    call(doc, ann, "unlock")
    call(doc, ben, "lock", {"regions": [{"kind": "interval", "start": 0, "end": 3}]})
    assert doc.presence.of("ben") is not None


# --------------------------------------------------------------------------------------------- chat
def test_an_owners_export_holds_the_chat_she_may_read_and_no_other_private_message(doc, ann):
    """SEC-24 (D2008): an export with history holds the messages for everybody and the private ones its exporter sent
    or received, not the private messages between other people, which she cannot read in the document either."""
    people = ("ann", "ben", "cleo")
    ben, cleo = Account("ben", "editor"), Account("cleo", "editor")
    call(doc, ann, "chat", {"text": "for everybody"}, users=people)
    call(doc, ann, "chat", {"text": "@ben from ann"}, users=people)
    call(doc, ben, "chat", {"text": "@ann from ben"}, users=people)
    call(doc, ben, "chat", {"text": "@cleo between ben and cleo"}, users=people)
    call(doc, cleo, "chat", {"text": "@ben between cleo and ben"}, users=people)
    data = base64.b64decode(call(doc, ann, "export_claudia", {"include_history": True})["data"])
    exported = [
        json.loads(line)["d"]["text"] for line in read_export(data).chat or [] if json.loads(line)["t"] == "chat"
    ]
    assert exported == ["for everybody", "from ann", "from ben"]
    assert [m["text"] for m in call(doc, ann, "chat_log")] == exported  # what she reads in the document


def test_chat_is_posted_with_the_connected_users_for_addressing(doc, ann):
    result = call(doc, ann, "chat", {"text": "@ben please check 3"}, users=("ann", "ben"))
    assert result["to"] == "ben" and result["text"] == "please check 3" and doc.chat[0].author == "ann"
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "chat", {"text": "@zoe hello"}, users=("ann", "ben"))
    assert caught.value.code == "command_error" and "zoe is not here" in caught.value.message
    assert call(doc, ann, "users", users=("ben", "ann")) == ["ben", "ann"]


# ----------------------------------------------------------------------------------- parameter checks
def test_malformed_params_are_bad_requests(doc, ann):
    for name, params in (
        ("insert", {"index": "x", "value": 5}),
        ("insert", {}),
        ("insert", {**INSERT, "base": 5}),
        ("insert", {**INSERT, "base": "nonsense"}),
        ("insert", {**INSERT, "extra": 1}),
        ("ping", {"unexpected": 1}),
        ("ping", [1]),
        ("chat", {"text": 5}),
    ):
        with pytest.raises(RequestError) as caught:
            call(doc, ann, name, params)
        assert caught.value.code == "bad_request", (name, params)


def test_defaults_and_nulls(doc, ann):
    call(doc, ann, "insert", {**INSERT, "base": None})
    call(doc, ann, "save_checkpoint", {"label": None})
    assert doc.checkpoints[0].label == "Checkpoint 1"
    assert call(doc, ann, "ping", None)["branch"] == "main"


def test_unknown_method_and_non_string_method(doc, ann):
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "launch_missiles")
    assert caught.value.code == "unknown_method"
    with pytest.raises(RequestError) as caught:
        call(doc, ann, 7)
    assert caught.value.code == "bad_request"


def test_limits(doc, ann):
    limits = Limits(max_text=10)
    with pytest.raises(RequestError, match="at most 10 characters"):
        call(doc, ann, "chat", {"text": "x" * 11}, limits=limits)
    call(doc, ann, "chat", {"text": "x" * 10}, limits=limits)


def test_parse_request():
    limits = Limits(max_message_bytes=100)
    assert parse_request('{"id": 3, "method": "ping", "params": {"a": 1}}', limits) == (3, "ping", {"a": 1})
    assert parse_request(b'{"id": "abc", "method": "ping"}', limits) == ("abc", "ping", None)
    for raw in (
        "not json",
        "[1]",
        '{"id": true}',
        '{"id": 1.5}',
        '{"id": 1e30}',
        '{"id": "' + "x" * 101 + '"}',
        "x" * 101,
    ):
        with pytest.raises(RequestError) as caught:
            parse_request(raw, limits)
        assert caught.value.code == "bad_request", raw


# --------------------------------------------------------------------------------------- extension
def test_an_app_extends_a_copy_of_the_table_with_its_own_methods_and_types(doc, ann):
    table = core_methods.extended()

    @table.kind("even")
    def _even(value, limits):
        if not isinstance(value, int) or value % 2:
            raise ValueError("must be an even number")
        return value

    @table.method("double", "n:even", write=True, effect=Effect.COMMAND)
    def _double(ctx, n):
        """Twice n, for the test."""
        return {"result": n * 2}

    assert call(doc, ann, "double", {"n": 4}, table=table) == {"result": 8}
    with pytest.raises(RequestError, match="even"):
        call(doc, ann, "double", {"n": 3}, table=table)
    assert "double" in table.describe(Limits())["methods"] and "even" in table.describe(Limits())["param_types"]
    assert "double" not in core_methods.names(), "the core table must not change when an app extends its copy"


# ------------------------------------------------------------------------------------------ help (E13.1, E13.3)
def _app_document(model_cls):
    """A real document of one app, for a `help_search` scoped by `ctx.document.model.app` — not `doc` (UX-13),
    whose `ListModel` has no help topics of its own and so cannot tell a correctly scoped answer from a wrong one."""
    return Document(model_cls(), store=MemoryStore())


def test_help_search_only_returns_topics_meant_for_the_documents_own_app(ann):
    """UX-13: composes has no function-catalog topics of its own; computes' must not leak into its results."""
    found = call(_app_document(TextModel), ann, "help_search", table=composes_methods)
    ids = {topic["id"] for topic in found}
    assert not ids & {"computes.writing-a-formula", "computes.looking-up-a-value", "computes.summing-with-a-condition"}


def test_help_search_still_finds_a_topic_shared_by_several_apps(ann):
    """A topic that lists more than one app in its `apps` front matter (typeset's LaTeX guide) stays visible from
    each of them; UX-13's fix narrows by app, it does not narrow to one app only."""
    found = call(_app_document(TextModel), ann, "help_search", table=composes_methods)
    assert any(topic["id"] == "typeset.configure-latex" for topic in found)


def test_help_search_finds_the_real_computes_topics_from_a_computes_document(ann):
    found = call(_app_document(WorkbookModel), ann, "help_search", {"query": "formula"}, table=computes_methods)
    assert any(topic["id"] == "computes.writing-a-formula" for topic in found)
    assert set(found[0]) == {"id", "title", "apps", "tags"}


def test_help_search_with_no_query_gives_every_topic_for_that_app(ann):
    assert len(call(_app_document(WorkbookModel), ann, "help_search", table=computes_methods)) >= 4


def test_help_topic_gives_the_full_text_by_id(doc, ann):
    topic = call(doc, ann, "help_topic", {"id": "computes.writing-a-formula"})
    assert topic["title"] == "How do I write a formula?"
    assert "=A1+A2" in topic["body"]


def test_help_is_in_the_language_of_the_connection_where_it_has_been_translated(ann):
    """E13.8, D323: the connection's own locale picks the translation; English is what is there without one."""
    computes = _app_document(WorkbookModel)
    german = call(computes, ann, "help_search", {"query": "Formel"}, table=computes_methods, locale="de")
    assert "Wie schreibe ich eine Formel?" in [topic["title"] for topic in german]
    english = call(computes, ann, "help_search", {"query": "formula"}, table=computes_methods, locale="en")
    assert "How do I write a formula?" in [topic["title"] for topic in english]
    topic = call(
        computes, ann, "help_topic", {"id": "computes.writing-a-formula"}, table=computes_methods, locale="de-AT"
    )
    assert (topic["language"], topic["title"]) == ("de", "Wie schreibe ich eine Formel?")
    assert "=A1+A2" in topic["body"]


def test_help_in_a_language_without_translations_is_english(ann):
    topic = call(_app_document(WorkbookModel), ann, "help_topic", {"id": "computes.writing-a-formula"}, locale="fr")
    assert (topic["language"], topic["title"]) == ("en", "How do I write a formula?")


def test_help_topic_is_not_scoped_by_app_unlike_search(ann):
    """`help_topic` opens one topic by an id a (now scoped) `help_search` result gave; it is deliberately not
    re-filtered by the asking document's own app, the same way a direct link still works wherever it is followed
    from — composes may still open a computes topic it was given the id of."""
    topic = call(
        _app_document(TextModel), ann, "help_topic", {"id": "computes.writing-a-formula"}, table=composes_methods
    )
    assert topic["title"] == "How do I write a formula?"


def test_help_topic_refuses_an_unknown_id(doc, ann):
    with pytest.raises(RequestError) as caught:
        call(doc, ann, "help_topic", {"id": "no.such.topic"})
    assert caught.value.code == "command_error"


def test_a_viewer_may_read_help_too(ann):
    computes_doc = _app_document(WorkbookModel)
    vera = Account("vera", "viewer")
    assert call(computes_doc, vera, "help_search", table=computes_methods) == call(
        computes_doc, ann, "help_search", table=computes_methods
    )


def test_help_search_finds_composes_own_new_topics(ann):
    found = call(_app_document(TextModel), ann, "help_search", {"query": "style"}, table=composes_methods)
    ids = {topic["id"] for topic in found}
    assert "composes.editing-a-style" in ids
