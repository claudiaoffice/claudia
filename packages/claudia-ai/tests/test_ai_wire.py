"""What crosses to the AI server and back as JSON: a request, a turn, an error (D1970)."""

import json

import pytest

from claudia_ai import (
    FailureReason,
    ModelError,
    ModelTimeout,
    ProviderError,
    Request,
    ToolCall,
    ToolSpec,
    Turn,
    error_from_json,
    error_to_json,
    request_from_json,
    request_to_json,
    turn_from_json,
    turn_to_json,
)


def travelled(data):
    """``data`` after a trip as JSON text."""
    return json.loads(json.dumps(data))


def test_a_request_crosses_whole():
    request = Request(
        "ann",
        "sum it",
        "sheets: s1",
        (ToolSpec("cells", "cells(range)", "what is there", "look"),),
        ({"role": "user", "content": "earlier"}, {"role": "assistant", "content": "yes"}),
        ({"role": "assistant", "content": "round one"},),
        persona="brief",
        skills="how to sum",
    )
    assert request_from_json(travelled(request_to_json(request))) == request


def test_a_request_is_checked_as_it_is_read():
    with pytest.raises(ValueError, match="asker"):
        request_from_json({"text": "no asker"})
    with pytest.raises(ValueError, match="a request is an object"):
        request_from_json(["ann", "hi"])
    with pytest.raises(ValueError, match="tools are a list of objects"):
        request_from_json({"asker": "ann", "text": "hi", "tools": ["cells"]})
    with pytest.raises(ValueError, match="a tool cannot be read"):
        request_from_json({"asker": "ann", "text": "hi", "tools": [{"colour": "red"}]})
    with pytest.raises(ValueError, match="messages are a list"):
        request_from_json({"asker": "ann", "text": "hi", "history": "not a list"})


def test_a_turn_crosses_whole():
    turn = Turn("done", [ToolCall("set_cells", {"cells": [1]})], ["one dropped"], "raw text")
    assert turn_from_json(travelled(turn_to_json(turn))) == turn


def test_a_turn_that_cannot_be_read_says_so():
    with pytest.raises(ValueError, match="the model's turn cannot be read"):
        turn_from_json({"say": "no raw"})


@pytest.mark.parametrize(
    "error",
    [
        ModelError("the model failed: boom"),
        ModelTimeout("that took longer than 3 seconds"),
        ProviderError(FailureReason.RATE_LIMITED, "slow down"),
    ],
)
def test_an_error_crosses_as_its_kind(error):
    again = error_from_json(travelled(error_to_json(error)))
    assert type(again) is type(error) and str(again) == str(error)
    if isinstance(error, ProviderError):
        assert (again.reason, again.detail) == (error.reason, error.detail)


def test_an_error_of_a_kind_not_known_is_a_model_error_with_its_sentence():
    again = error_from_json({"kind": "busy", "sentence": "The ai is busy; try again in a moment."})
    assert type(again) is ModelError and str(again) == "The ai is busy; try again in a moment."
    provider = error_from_json({"kind": "provider", "sentence": "x", "reason": "no such reason"})
    assert isinstance(provider, ProviderError) and provider.reason is FailureReason.OTHER
