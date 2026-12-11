"""What a method answers and what an event carries are declared on the server and described with its protocol (D2161,
E3.2), so that clients can be typed from the one source, as they are for the parameters."""

from typing import TypedDict

from claudia_server.protocol import Effect, MethodTable, core_methods
from claudia_server.wire_shapes import closed


def test_a_method_that_declares_its_answer_is_described_with_it():
    ping = core_methods.describe()["methods"]["ping"]
    assert ping["result"]["type"] == "object"
    assert set(ping["result"]["properties"]) == {"revision", "branch"}


def test_a_declared_answer_is_closed_so_no_field_the_server_sends_goes_unseen():
    assert core_methods.describe()["methods"]["ping"]["result"]["additionalProperties"] is False


def test_what_a_session_reads_at_every_load_is_declared():
    methods = core_methods.describe()["methods"]
    for name in ("ping", "log", "chat_log", "history", "checkpoints", "branches"):
        assert "result" in methods[name], name


def test_the_table_reads_the_declaration_from_the_handlers_return_annotation():
    @closed
    class Answer(TypedDict):
        count: int
        name: str | None

    table = MethodTable()

    @table.method("declared", effect=Effect.READ)
    def _declared(ctx) -> Answer:
        return {"count": 1, "name": None}

    @table.method("listed", effect=Effect.READ)
    def _listed(ctx) -> list[Answer]:
        return []

    @table.method("loose", effect=Effect.READ)
    def _loose(ctx) -> dict:
        return {}

    @table.method("bare", effect=Effect.READ)
    def _bare(ctx):
        return {}

    methods = table.describe()["methods"]
    assert methods["declared"]["result"]["required"] == ["count", "name"]
    assert methods["listed"]["result"]["type"] == "array"
    assert "result" not in methods["loose"] and "result" not in methods["bare"]


def test_an_event_that_declares_its_data_is_described_with_it_next_to_its_text():
    described = core_methods.describe()
    data = described["event_data"]
    assert {"command", "history", "chat"} <= set(data) <= set(described["events"])
    assert data["history"]["properties"]["type"]["const"] == "history"
    assert isinstance(described["events"]["history"], str)  # the text stays what it was


def test_a_viewer_is_sent_only_the_revision_of_a_command_so_the_rest_of_it_is_not_required():
    command = core_methods.describe()["event_data"]["command"]
    assert sorted(command["required"]) == ["revision", "type"]
    assert {"author", "label", "summary", "time", "origin"} <= set(command["properties"])


def test_a_value_misfits_its_shape_when_a_field_is_missing_extra_or_of_another_type():
    from claudia_server.wire_shapes import Revisioned, misfit

    assert misfit(Revisioned, {"revision": "main:3", "branch": "main"}) is None
    assert misfit(Revisioned, {"revision": None, "branch": "main"}) is None
    assert "branch" in misfit(Revisioned, {"revision": "main:3"})
    assert "colour" in misfit(Revisioned, {"revision": "main:3", "branch": "main", "colour": "red"})
    assert "revision" in misfit(Revisioned, {"revision": 3, "branch": "main"})


def test_the_table_says_what_a_method_declares_it_answers():
    from claudia_server.wire_shapes import Revisioned

    assert core_methods.answers_of("ping") is Revisioned
    assert core_methods.answers_of("snapshot") is None and core_methods.answers_of("no_such_method") is None
