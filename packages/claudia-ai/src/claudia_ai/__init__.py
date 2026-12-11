"""claudia-ai: the language model behind the ai, the prompt, and the reading of its answers (E7.1).

model            LanguageModel (the interface), ModelError
openvino_model   OpenVinoModel: a model run by OpenVINO GenAI on this machine (``pip install claudia-ai[openvino]``)
agent            Agent: what the model is asked and how its answer is read (a placeholder for the real agent, E7.5)
claude           ClaudeModel: Anthropic's Claude behind the same interface, with the reasons it can fail (E7.11)
runner           ModelRunner: one model, one question at a time, on a worker thread, with a time limit
wire             a request, a turn and an error as JSON, as they cross to the AI server and back (D1970)
server           the AI server, the local model behind a REST API (``claudia-ai[server]``; not imported here)

The package knows nothing of documents or of claudia's protocol: ``claudia_server`` connects it to the user ``ai``.
"""

from ._version import __version__
from .agent import CALL_LIMIT, Agent, Request, ToolCall, ToolSpec, Turn
from .claude import ClaudeModel, FailureReason, ProviderError
from .model import Counting, LanguageModel, Message, ModelError, ModelTimeout
from .openvino_model import DEFAULT_DEVICE, OpenVinoModel
from .runner import Answerer, ModelRunner
from .wire import (
    error_from_json,
    error_to_json,
    request_from_json,
    request_to_json,
    turn_from_json,
    turn_to_json,
)

__all__ = [
    "__version__",
    "CALL_LIMIT",
    "ClaudeModel",
    "DEFAULT_DEVICE",
    "FailureReason",
    "Agent",
    "Answerer",
    "Counting",
    "LanguageModel",
    "Message",
    "ModelError",
    "ModelRunner",
    "ModelTimeout",
    "OpenVinoModel",
    "ProviderError",
    "Request",
    "ToolCall",
    "ToolSpec",
    "Turn",
    "error_from_json",
    "error_to_json",
    "request_from_json",
    "request_to_json",
    "turn_from_json",
    "turn_to_json",
]
