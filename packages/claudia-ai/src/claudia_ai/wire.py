"""A request, the model's turn and its errors as JSON: what crosses to the AI server and back (D1970).

The same shapes cross the link between a document process and the main process. Whoever reads them checks them as it
reads: a reader never unpickles what another process sends, and a request is built from strings only.
"""

from __future__ import annotations

from dataclasses import asdict

from .agent import Request, ToolCall, ToolSpec, Turn
from .claude import FailureReason, ProviderError
from .model import ModelError, ModelTimeout


def request_to_json(request: Request) -> dict:
    """``request`` as JSON data."""
    data = asdict(request)
    data["history"] = [dict(item) for item in request.history]
    data["exchange"] = [dict(item) for item in request.exchange]
    return data


def request_from_json(data: object) -> Request:
    """The request :func:`request_to_json` wrote, checked as it is read. ``ValueError`` if it cannot be read."""
    if not isinstance(data, dict):
        raise ValueError("a request is an object")  # noqa: TRY004 - one error for whatever cannot be read
    if not isinstance(data.get("asker"), str) or not isinstance(data.get("text"), str):
        raise ValueError("a request has an asker and a text")
    tools = data.get("tools") or []
    if not isinstance(tools, list) or not all(isinstance(tool, dict) for tool in tools):
        raise ValueError("tools are a list of objects")
    try:
        specs = tuple(ToolSpec(**{str(k): str(v) for k, v in tool.items()}) for tool in tools)
    except TypeError as exc:
        raise ValueError(f"a tool cannot be read: {exc}") from exc
    return Request(
        asker=data["asker"],
        text=data["text"],
        context=str(data.get("context", "")),
        tools=specs,
        history=_messages(data.get("history", [])),
        exchange=_messages(data.get("exchange", [])),
        persona=str(data.get("persona", "")),
        skills=str(data.get("skills", "")),
    )


def _messages(found: object) -> tuple[dict[str, str], ...]:
    if not isinstance(found, list):
        raise ValueError("messages are a list")  # noqa: TRY004 - one error for whatever cannot be read
    return tuple({str(k): str(v) for k, v in item.items()} for item in found if isinstance(item, dict))


def turn_to_json(turn: Turn) -> dict:
    """``turn`` as JSON data."""
    return asdict(turn)


def turn_from_json(data: dict) -> Turn:
    """The turn :func:`turn_to_json` wrote. ``ValueError`` if it cannot be read."""
    try:
        calls = [ToolCall(str(call["method"]), dict(call["params"])) for call in data.get("calls", [])]
        return Turn(str(data["say"]), calls, [str(problem) for problem in data.get("problems", [])], str(data["raw"]))
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"the model's turn cannot be read: {exc}") from exc


def error_to_json(error: ModelError) -> dict:
    """A model's error as JSON data: its kind, the sentence for the person who asked and, from a provider, the
    reason and the detail for the administrator."""
    if isinstance(error, ModelTimeout):
        return {"kind": "timeout", "sentence": str(error)}
    if isinstance(error, ProviderError):
        return {"kind": "provider", "sentence": str(error), "reason": error.reason.value, "detail": error.detail}
    return {"kind": "error", "sentence": str(error)}


def error_from_json(data: dict) -> ModelError:
    """The error :func:`error_to_json` wrote. A kind this reader does not know (``busy``, say) is a ``ModelError``
    with the sentence it came with."""
    sentence = str(data.get("sentence", ""))
    match data.get("kind"):
        case "timeout":
            return ModelTimeout(sentence)
        case "provider":
            try:
                reason = FailureReason(data.get("reason"))
            except ValueError:
                reason = FailureReason.OTHER
            return ProviderError(reason, str(data.get("detail", "")))
        case _:
            return ModelError(sentence)
