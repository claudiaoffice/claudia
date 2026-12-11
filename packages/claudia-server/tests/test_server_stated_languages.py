"""Stating the language of a paragraph or a few words over the wire (E17.7, D1843; ``specs/composes/language.feature``):
`set_paragraph_language` and `set_words_language`, one step each for everybody, editors only, people only."""

from __future__ import annotations

import asyncio
import json

from claudia_composes import InsertText, SplitParagraph, TextModel
from claudia_core import SetLanguage
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.auth import Account
from claudia_server.hub import Hub, MemoryProvider

ANN = Account("ann", "editor")
VERA = Account("vera", "viewer")


class Client:
    def __init__(self, hosted, account):
        self.frames: list[dict] = []
        self.connection = hosted.connect(account, lambda text: self.frames.append(json.loads(text)))
        self._next = 0

    async def ask(self, method, params=None):
        self._next += 1
        asked = self._next
        self.connection.handle(json.dumps({"id": asked, "method": method, "params": params or {}}))
        for _ in range(200):
            answer = next((f for f in self.frames if f.get("id") == asked), None)
            if answer is not None:
                return answer
            await asyncio.sleep(0.01)
        raise AssertionError(f"{method} was not answered")


async def _text():
    hosted = await Hub(MemoryProvider(TextModel), methods=composes_methods).open("letter", create=True)
    hosted.document.execute(SetLanguage("de"), author="ann")
    hosted.document.execute(InsertText("b1", 0, "Sie sagte: take care"), author="ann")
    hosted.document.execute(SplitParagraph("b1", 20, "b2", "body"), author="ann")
    hosted.document.execute(InsertText("b2", 0, "Thank you"), author="ann")
    return hosted


def test_an_editor_states_a_paragraph_s_language_in_one_step():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        answer = await ann.ask("set_paragraph_language", {"paragraphs": ["b2"], "language": "en-gb"})
        assert "revision" in answer["result"]
        assert hosted.document.model.paragraph("b2").language == "en-GB"
        await ann.ask("undo")
        assert hosted.document.model.paragraph("b2").language is None

    asyncio.run(scenario())


def test_an_editor_states_a_few_words_and_no_language_is_zxx():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        await ann.ask("set_words_language", {"ranges": [{"paragraph": "b1", "start": 11, "end": 20}], "language": "en"})
        await ann.ask("set_words_language", {"ranges": [{"paragraph": "b2", "start": 0, "end": 5}], "language": "zxx"})
        runs = [(r.length, r.language) for r in hosted.document.model.paragraph("b1").runs]
        assert runs == [(11, None), (9, "en")]
        assert hosted.document.model.paragraph("b2").runs[0].language == "zxx"

    asyncio.run(scenario())


def test_words_across_two_paragraphs_are_stated_in_one_step():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        ranges = [{"paragraph": "b1", "start": 11, "end": 20}, {"paragraph": "b2", "start": 0, "end": 5}]
        await ann.ask("set_words_language", {"ranges": ranges, "language": "en"})
        await ann.ask("undo")
        assert all(r.language is None for p in ("b1", "b2") for r in hosted.document.model.paragraph(p).runs)

    asyncio.run(scenario())


def test_a_tag_that_is_no_language_and_an_empty_request_are_refused():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        bad = await ann.ask("set_paragraph_language", {"paragraphs": ["b1"], "language": "not a tag!"})
        assert bad["error"]["code"] == "command_error"
        empty = await ann.ask("set_words_language", {"ranges": [], "language": "en"})
        assert empty["error"]["code"] == "invalid"

    asyncio.run(scenario())


def test_a_viewer_and_the_ai_cannot_state_a_language():
    async def scenario():
        hosted = await _text()
        vera = Client(hosted, VERA)
        answer = await vera.ask("set_paragraph_language", {"paragraphs": ["b1"], "language": "en"})
        assert answer["error"]["code"] == "forbidden"
        ai = Client(hosted, Account.for_ai(frozenset({"set_paragraph_language"})))
        answer = await ai.ask("set_paragraph_language", {"paragraphs": ["b1"], "language": "en"})
        assert answer["error"]["code"] == "forbidden"

    asyncio.run(scenario())


def test_everybody_is_told_of_a_stated_language():
    async def scenario():
        hosted = await _text()
        ann, ben = Client(hosted, ANN), Client(hosted, Account("ben", "editor"))
        await ann.ask("set_paragraph_language", {"paragraphs": ["b2"], "language": "en"})
        said = json.dumps(ben.frames)  # the event is sent to everybody before the answer to Ann
        assert '"type": "languages"' in said and '"language": "en"' in said

    asyncio.run(scenario())
