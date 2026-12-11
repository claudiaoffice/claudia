"""The glasses read stated languages (E17.7, D1843, D1858; ``specs/composes/language.feature``): a paragraph in its
own language, a few words in theirs, no language never glossed, and the paragraph gloss that states a language. Run on
the small test language packages; the paragraph gloss with a detector that is sure of every word."""

from __future__ import annotations

import asyncio
import json

import pytest

from claudia_composes import InsertText, SetLanguage, SetParagraphLanguage, SetWordsLanguage, SplitParagraph, TextModel
from claudia_core.paragraphs import Paragraph, Run
from claudia_language import NO_LANGUAGE, Detection, Stated, WordLanguage, read_languages
from claudia_language.testing import write_packages
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.auth import Account
from claudia_server.glasses import SpellingGlasses, statement_of
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.languages import LanguageService

ANN = Account("ann", "editor")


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

    def last_glosses(self, paragraph="b1"):
        frames = [f["data"] for f in self.frames if f.get("event") == "glosses" and f["data"]["paragraph"] == paragraph]
        return frames[-1]["glosses"] if frames else None


class SureOf:
    """A detector that is sure every word is in ``language``, as the stated ``detect`` contract asks."""

    name, version = "sure", "1"

    def __init__(self, language):
        self.language = language

    def detect(self, text, words, stated, languages):
        return [WordLanguage(w.start, w.end, self.language, 1.0) for w in words]


@pytest.fixture
def folder(tmp_path):
    return write_packages(tmp_path / "languages")


async def _text(service, *paragraphs):
    hub = Hub(MemoryProvider(TextModel), methods=composes_methods)
    hub.languages = service
    hosted = await hub.open("brief", create=True)
    hosted.glasses.delay = 0
    hosted.document.execute(SetLanguage("de"), author="ann")
    hosted.document.execute(InsertText("b1", 0, paragraphs[0]), author="ann")
    for n, words in enumerate(paragraphs[1:], start=2):
        at = len(hosted.document.model.paragraph(f"b{n - 1}").text)
        hosted.document.execute(SplitParagraph(f"b{n - 1}", at, f"b{n}", "body"), author="ann")
        hosted.document.execute(InsertText(f"b{n}", 0, words), author="ann")
    await hosted.glasses.settled()
    return hosted


def _words(glosses):
    return [g["words"] for g in glosses]


# ------------------------------------------------------------------------------------------------- stated languages
def test_a_paragraph_stated_english_is_read_in_english_with_english_alternatives(folder):
    async def scenario():
        hosted = await _text(LanguageService.from_folder(folder), "meine neue Adresse", "my adress")
        hosted.document.execute(SetParagraphLanguage(("b2",), "en"), author="ann")
        ann = Client(hosted, ANN)
        answer = await ann.ask("glasses_wear", {"on": ["spelling"]})
        [frame] = answer["result"]["paragraphs"]
        assert frame["paragraph"] == "b2"
        [gloss] = frame["glosses"]
        assert (gloss["words"], gloss["language"]) == ("adress", "en")
        alternatives = await ann.ask("gloss_alternatives", {"paragraph": "b2", "start": 3, "end": 9})
        assert alternatives["result"]["alternatives"][0] == "address"

    asyncio.run(scenario())


def test_stating_a_paragraph_s_language_reads_it_again(folder):
    async def scenario():
        hosted = await _text(LanguageService.from_folder(folder), "my adress")
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        await ann.ask("set_paragraph_language", {"paragraphs": ["b1"], "language": "en"})
        await hosted.glasses.settled()
        assert [(g["words"], g["language"]) for g in ann.last_glosses()] == [("adress", "en")]

    asyncio.run(scenario())


def test_words_of_no_language_are_never_glossed(folder):
    async def scenario():
        hosted = await _text(LanguageService.from_folder(folder), "meine neue Adress ist")
        ann = Client(hosted, ANN)
        answer = await ann.ask("glasses_wear", {"on": ["spelling"]})
        assert _words(answer["result"]["paragraphs"][0]["glosses"]) == ["Adress"]
        ranges = [{"paragraph": "b1", "start": 11, "end": 17}]
        await ann.ask("set_words_language", {"ranges": ranges, "language": NO_LANGUAGE})
        await hosted.glasses.settled()
        assert ann.last_glosses() == []

    asyncio.run(scenario())


def test_a_few_words_stated_english_are_checked_in_english(folder):
    async def scenario():
        hosted = await _text(LanguageService.from_folder(folder), "meine Adresse: the colr")
        hosted.document.execute(SetWordsLanguage.of("b1", 15, 23, "en-US"), author="ann")
        ann = Client(hosted, ANN)
        answer = await ann.ask("glasses_wear", {"on": ["spelling"]})
        glosses = answer["result"]["paragraphs"][0]["glosses"]
        assert [(g["words"], g["language"]) for g in glosses] == [("colr", "en")]
        alternatives = await ann.ask("gloss_alternatives", {"paragraph": "b1", "start": 19, "end": 23})
        assert alternatives["result"]["alternatives"][0] == "color"  # the stated region's dictionary

    asyncio.run(scenario())


def test_what_is_stated_for_a_paragraph_is_its_own_language_else_the_document_s_and_the_words_apart():
    plain = Paragraph("b1", "body", "abc", (Run(3, "ann"),))
    assert statement_of(plain, "de") == ("de", ())
    words = Paragraph("b1", "body", "abc", (Run(1, "ann"), Run(2, "ann", language="zxx")), language="en")
    assert statement_of(words, "de") == ("en", ((1, 3, "zxx"),))


# ------------------------------------------------------------------------------------------------- the paragraph gloss
ENGLISH = "the house is my house also"


@pytest.fixture(scope="module")
def packages(tmp_path_factory):
    return read_languages(write_packages(tmp_path_factory.mktemp("languages")))


def _read(packages, text, language, stated, confidence=1.0, every=None):
    """The spelling glasses' reading of ``text``, each word in ``language`` (or as ``every`` says) at ``confidence``."""
    paragraph = Paragraph("b1", "body", text)
    found, at = [], 0
    for word in text.split(" "):
        found.append(WordLanguage(at, at + len(word), (every or {}).get(word, language), confidence))
        at += len(word) + 1
    return SpellingGlasses().read(paragraph, Detection(tuple(found), "test 1"), packages, stated)


def test_a_paragraph_the_detector_is_sure_is_english_gets_one_gloss_that_sets_its_language(packages):
    [gloss] = _read(packages, ENGLISH + " adresss", "en", Stated("de"), every={"adresss": "de"})
    assert (gloss.kind, gloss.start, gloss.end, gloss.language) == ("language", 0, len(ENGLISH) + 8, "en")
    assert gloss.note.template == "This paragraph seems to be {language}"
    assert gloss.to_data()["action"] == {
        "label": {"template": "Set its language to {language}", "params": {"language": "en"}},
        "method": "set_paragraph_language",
        "params": {"paragraphs": ["b1"], "language": "en"},
    }
    assert not gloss.alternatives  # none of its words is glossed as German either


def test_a_few_words_of_another_language_unsure_words_or_a_paragraph_of_no_language_get_no_paragraph_gloss(packages):
    assert _read(packages, "the house", "en", Stated("de")) == []  # too few words
    mixed = {"meine": "de", "neue": "de"}
    assert [g.kind for g in _read(packages, ENGLISH + " meine neue", "en", Stated("de"), every=mixed)] == []  # 6 of 8
    assert _read(packages, ENGLISH, "en", Stated("de"), confidence=0.6) == []
    assert _read(packages, ENGLISH, "en", Stated(NO_LANGUAGE)) == []
    assert _read(packages, ENGLISH, "en", Stated(None)) == []
    assert _read(packages, ENGLISH, "en", Stated("en-US")) == []  # it is what it says it is


def test_words_stated_on_their_own_are_not_counted_for_the_paragraph(packages):
    assert _read(packages, ENGLISH, "en", Stated("de", ((0, len(ENGLISH), "en"),))) == []


def test_taking_the_paragraph_gloss_states_the_language_in_one_step_and_the_gloss_is_gone(folder):
    async def scenario():
        service = LanguageService.from_folder(folder, detectors={"claudia": SureOf("en")})
        hosted = await _text(service, ENGLISH)
        ann = Client(hosted, ANN)
        answer = await ann.ask("glasses_wear", {"on": ["spelling"]})
        [gloss] = answer["result"]["paragraphs"][0]["glosses"]
        action = gloss["action"]
        await ann.ask(action["method"], action["params"])
        await hosted.glasses.settled()
        assert hosted.document.model.paragraph("b1").language == "en"
        assert ann.last_glosses() == []
        await ann.ask("undo")
        await hosted.glasses.settled()
        assert hosted.document.model.paragraph("b1").language is None
        assert [g["kind"] for g in ann.last_glosses()] == ["language"]

    asyncio.run(scenario())


def test_a_paragraph_gloss_is_dismissed_like_any_other(folder):
    async def scenario():
        service = LanguageService.from_folder(folder, detectors={"claudia": SureOf("en")})
        hosted = await _text(service, ENGLISH)
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        dismissal = {"glasses": "spelling", "paragraph": "b1", "start": 0, "end": len(ENGLISH), "words": ENGLISH}
        await ann.ask("gloss_dismiss", dismissal)
        await hosted.glasses.settled()
        assert ann.last_glosses() == []
        assert hosted.document.model.paragraph("b1").language is None

    asyncio.run(scenario())
