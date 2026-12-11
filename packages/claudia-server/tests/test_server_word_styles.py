"""Word styles over the wire (E9.35, D2242): `apply_word_style` puts a word style on a selection, replacing what was
there, and takes it off when it already covers all of it; typing takes the word style chosen with nothing selected
(`replace_text`'s `word_style`), or that of the character before."""

from __future__ import annotations

import asyncio
import json

from claudia_composes import InsertText, SplitParagraph, TextModel
from claudia_core import TypedStyle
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
    hosted.document.execute(InsertText("b1", 0, "a very warm night"), author="ann")
    hosted.document.execute(SplitParagraph("b1", 17, "b2", "body"), author="ann")
    hosted.document.execute(InsertText("b2", 0, "the heat island"), author="ann")
    return hosted


def styles(hosted, paragraph):
    return [(r.length, r.word_style) for r in hosted.document.model.paragraph(paragraph).runs]


def test_applying_replaces_what_was_there_and_applying_again_takes_it_off():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        await ann.ask("apply_word_style", {"ranges": [{"paragraph": "b1", "start": 2, "end": 6}], "style": "emphasis"})
        assert styles(hosted, "b1") == [(2, None), (4, "emphasis"), (11, None)]
        # Strong over "very warm night": Emphasis and plain words both become Strong
        whole = [{"paragraph": "b1", "start": 2, "end": 17}]
        await ann.ask("apply_word_style", {"ranges": whole, "style": "strong"})
        assert styles(hosted, "b1") == [(2, None), (15, "strong")]
        # Strong again over words all in Strong: it comes off
        await ann.ask("apply_word_style", {"ranges": whole, "style": "strong"})
        assert styles(hosted, "b1") == [(17, None)]
        await ann.ask("undo")
        assert styles(hosted, "b1") == [(2, None), (15, "strong")]

    asyncio.run(scenario())


def test_a_selection_over_two_paragraphs_is_one_step_and_none_takes_word_styles_off():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        ranges = [{"paragraph": "b1", "start": 7, "end": 17}, {"paragraph": "b2", "start": 0, "end": 3}]
        await ann.ask("apply_word_style", {"ranges": ranges, "style": "code"})
        assert styles(hosted, "b2") == [(3, "code"), (12, None)]
        await ann.ask("apply_word_style", {"ranges": ranges, "style": None})
        assert styles(hosted, "b1") == [(17, None)] and styles(hosted, "b2") == [(15, None)]
        await ann.ask("undo")
        await ann.ask("undo")
        assert styles(hosted, "b1") == [(17, None)]

    asyncio.run(scenario())


def test_a_paragraph_style_is_refused_on_words_and_a_viewer_applies_nothing():
    async def scenario():
        hosted = await _text()
        ann, vera = Client(hosted, ANN), Client(hosted, VERA)
        refused = await ann.ask(
            "apply_word_style", {"ranges": [{"paragraph": "b1", "start": 0, "end": 1}], "style": "body"}
        )
        assert refused["error"]["code"] == "command_error"
        assert "not a word style" in refused["error"]["message"]
        answer = await vera.ask(
            "apply_word_style", {"ranges": [{"paragraph": "b1", "start": 0, "end": 1}], "style": "strong"}
        )
        assert "error" in answer
        assert styles(hosted, "b1") == [(17, None)]

    asyncio.run(scenario())


def test_typing_takes_the_word_style_chosen_with_nothing_selected_or_the_one_before():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        await ann.ask("apply_word_style", {"ranges": [{"paragraph": "b2", "start": 4, "end": 15}], "style": "strong"})
        # typing on after "island" continues Strong
        at_end = {"paragraph": "b2", "start": 15, "end_paragraph": "b2", "end": 15}
        await ann.ask("replace_text", {**at_end, "text": " effect"})
        assert styles(hosted, "b2") == [(4, None), (18, "strong")]
        # Strong switched off for what is typed next
        await ann.ask(
            "replace_text",
            {"paragraph": "b2", "start": 22, "end_paragraph": "b2", "end": 22, "text": "!", "word_style": False},
        )
        assert styles(hosted, "b2") == [(4, None), (18, "strong"), (1, None)]
        # and Emphasis switched on at the start
        await ann.ask(
            "replace_text",
            {
                "paragraph": "b2",
                "start": 0,
                "end_paragraph": "b2",
                "end": 0,
                "text": "Oh ",
                "word_style": "emphasis",
            },
        )
        assert styles(hosted, "b2")[0] == (3, "emphasis")
        refused = await ann.ask("replace_text", {**at_end, "text": "x", "word_style": "body"})
        assert refused["error"]["code"] == "command_error"

    asyncio.run(scenario())


def test_a_typed_word_style_is_kept_in_the_log():
    typed = InsertText("b1", 0, "x", word_style="code")
    assert typed.to_data()["word_style"] == "code"
    assert InsertText.from_data(typed.to_data(), None) == typed
    off = InsertText("b1", 0, "x", word_style=None)
    assert off.to_data()["word_style"] is None
    assert InsertText.from_data(off.to_data(), None) == off
    before = InsertText("b1", 0, "x")
    assert before.word_style is TypedStyle.AS_BEFORE
    assert "word_style" not in before.to_data()
    assert InsertText.from_data(before.to_data(), None) == before


def test_a_word_style_is_made_in_all_styles_and_deleted_with_none_for_its_words():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        made = await ann.ask(
            "create_word_style",
            {
                "name": "Key term",
                "purpose": "a term the text defines",
                "set": {"font-weight": "bolder", "color": "@accent"},
            },
        )
        style = made["result"]["style"]
        found = hosted.document.model.styles.get(style)
        assert (found.kind, found.name, found.purpose, found.css) == (
            "word",
            "Key term",
            "a term the text defines",
            {"font-weight": "bolder", "color": "@accent"},
        )
        await ann.ask("apply_word_style", {"ranges": [{"paragraph": "b1", "start": 2, "end": 6}], "style": style})
        await ann.ask("delete_style", {"style": style, "how": "none"})
        assert style not in hosted.document.model.styles
        assert styles(hosted, "b1") == [(17, None)]
        # a size, or a colour of its own, is no word style's
        refused = await ann.ask("create_word_style", {"name": "Big", "set": {"font-size": "20pt"}})
        assert refused["error"]["code"] == "command_error"
        taken = await ann.ask("create_word_style", {"name": "Strong"})
        assert taken["error"]["code"] == "command_error"

    asyncio.run(scenario())


# ------------------------------------------------------------------------------------------------- paste (D2243)
def test_a_paste_lays_its_word_styles_on_its_words_across_paragraphs_in_one_step():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        at_end = {"paragraph": "b2", "start": 15, "end_paragraph": "b2", "end": 15}
        # " 34 nights" with "34 nights" Strong, then a new paragraph "far more" with "far" Emphasis
        text = " 34 nights\nfar more"
        stretches = [[1, None], [9, "strong"], [1, None], [3, "emphasis"], [5, None]]
        answer = await ann.ask("replace_text", {**at_end, "text": text, "word_styles": stretches})
        assert "revision" in answer["result"]
        assert styles(hosted, "b2") == [(16, None), (9, "strong")]
        new = hosted.document.model.paragraphs[-1].id
        assert styles(hosted, new) == [(3, "emphasis"), (5, None)]
        await ann.ask("undo")
        assert styles(hosted, "b2") == [(15, None)]

    asyncio.run(scenario())


def test_a_paste_from_another_claudia_document_adds_the_word_style_it_lacks_and_uses_one_it_has():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        at_start = {"paragraph": "b1", "start": 0, "end_paragraph": "b1", "end": 0}
        definitions = [
            {"id": "key-term", "name": "Key term", "purpose": "a term", "css": {"font-weight": "bolder"}},
            {"id": "big", "name": "Big", "purpose": "", "css": {"font-size": "30pt"}},  # no word style's: left plain
            {"id": "strong-2", "name": "strong", "purpose": "", "css": {}},  # the same name: the document's own
        ]
        stretches = [[4, "key-term"], [1, None], [3, "big"], [1, None], [2, "strong-2"], [1, None]]
        await ann.ask(
            "replace_text", {**at_start, "text": "Term big ok ", "word_styles": stretches, "styles": definitions}
        )
        made = hosted.document.model.styles.get("key-term")
        assert (made.kind, made.name, made.purpose) == ("word", "Key term", "a term")
        assert "big" not in hosted.document.model.styles
        assert styles(hosted, "b1")[:4] == [(4, "key-term"), (5, None), (2, "strong"), (18, None)]
        await ann.ask("undo")
        assert "key-term" not in hosted.document.model.styles

    asyncio.run(scenario())


def test_word_styles_that_do_not_cover_the_paste_are_refused():
    async def scenario():
        hosted = await _text()
        ann = Client(hosted, ANN)
        at_start = {"paragraph": "b1", "start": 0, "end_paragraph": "b1", "end": 0}
        refused = await ann.ask("replace_text", {**at_start, "text": "abc", "word_styles": [[2, "strong"]]})
        assert refused["error"]["code"] == "invalid"
        assert styles(hosted, "b1") == [(17, None)]

    asyncio.run(scenario())
