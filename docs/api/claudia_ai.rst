claudia-ai API reference
========================

.. module:: claudia_ai

The language model behind the ai (E7.1): the interface to a model, the OpenVINO model, the prompt and the reading
of the answer, and the runner that gives the whole server one model and one question at a time. The package knows
nothing of documents or protocols; ``claudia_server`` connects it to the user ``ai`` (see :doc:`../server`). Like the
apps it is a first version and not yet under the API snapshot rule (E11.5).

The model
---------

.. autoclass:: claudia_ai.LanguageModel
.. autoclass:: claudia_ai.OpenVinoModel
.. autoclass:: claudia_ai.ModelError
.. autodata:: claudia_ai.DEFAULT_DEVICE
.. py:data:: claudia_ai.Message

   One message of a conversation: ``{"role": "system" | "user" | "assistant", "content": text}``.

The agent
---------

.. autoclass:: claudia_ai.Agent
.. autoclass:: claudia_ai.Request
.. autoclass:: claudia_ai.Turn
.. autoclass:: claudia_ai.ToolSpec
.. autoclass:: claudia_ai.ToolCall
.. autodata:: claudia_ai.CALL_LIMIT

The runner
----------

.. autoclass:: claudia_ai.ModelRunner
.. autoclass:: claudia_ai.Answerer

The AI server
-------------

.. automodule:: claudia_ai.server
   :no-index:

.. autoclass:: claudia_ai.server.ModelService
.. autofunction:: claudia_ai.server.create_app
.. autoexception:: claudia_ai.server.Refused
.. autofunction:: claudia_ai.server.main

On the wire
~~~~~~~~~~~

What crosses to the AI server and back, and between a document process and the main process.

.. autofunction:: claudia_ai.request_to_json
.. autofunction:: claudia_ai.request_from_json
.. autofunction:: claudia_ai.turn_to_json
.. autofunction:: claudia_ai.turn_from_json
.. autofunction:: claudia_ai.error_to_json
.. autofunction:: claudia_ai.error_from_json

A model that can tell its window and count a conversation (D1971):

.. autoclass:: claudia_ai.Counting

A provider other than the local model (E7.11):

.. autoclass:: claudia_ai.ClaudeModel
.. autoclass:: claudia_ai.claude.Transport
.. autoclass:: claudia_ai.claude.Response

Further names
-------------

The rest of what ``claudia_ai.__all__`` lists, by the module that defines it.

.. rubric:: ``claudia_ai.claude``

.. autoclass:: claudia_ai.FailureReason
.. autoexception:: claudia_ai.ProviderError

.. rubric:: ``claudia_ai.model``

.. autoexception:: claudia_ai.ModelTimeout
