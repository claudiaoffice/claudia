"""Glasses and glosses in composes on the server (E17.6, E17.3; D1840, D1841, D1857;
``specs/composes/glasses.feature``, ``specs/composes/spelling-glasses.feature``): who wears which glasses, the
reading after an edit pauses, glosses sent to her window only, alternatives on request, dismissals. Run on the small
test language packages."""

from __future__ import annotations

import asyncio
import json

import pytest

from claudia_composes import InsertText, SetLanguage, SplitParagraph, TextModel
from claudia_core.testing import ListModel
from claudia_language import Stated, read_languages
from claudia_language.testing import write_packages
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.auth import Account
from claudia_server.glasses import GlassesDesk, Gloss, SpellingGlasses, dismissal_of
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.i18n import msg
from claudia_server.languages import LanguageService

ANN = Account("ann", "editor")
BEN = Account("ben", "editor")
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

    def glosses(self):
        return [f["data"] for f in self.frames if f.get("event") == "glosses"]


@pytest.fixture
def languages(tmp_path):
    return LanguageService.from_folder(write_packages(tmp_path / "languages"))


async def _text(languages, words="meine neue Adress ist", *, app_model=TextModel):
    hub = Hub(MemoryProvider(app_model), methods=composes_methods)
    hub.languages = languages
    hosted = await hub.open("brief", create=True)
    if hosted.glasses is not None:
        hosted.glasses.delay = 0
        hosted.document.execute(SetLanguage("de"), author="ann")
        hosted.document.execute(InsertText("b1", 0, words), author="ann")
        await hosted.glasses.settled()
    return hosted


def _words(frame):
    return [g["words"] for g in frame["glosses"]]


def test_putting_spelling_glasses_on_answers_the_glosses_of_the_whole_text(languages):
    async def scenario():
        hosted = await _text(languages)
        ann = Client(hosted, ANN)
        answer = await ann.ask("glasses_wear", {"on": ["spelling"]})
        assert answer["ok"], answer
        [frame] = answer["result"]["paragraphs"]
        assert (frame["paragraph"], frame["text"]) == ("b1", "meine neue Adress ist")
        [gloss] = frame["glosses"]
        assert gloss | {"note": None} == {
            "glasses": "spelling",
            "start": 11,
            "end": 17,
            "words": "Adress",
            "kind": "misspelled",
            "note": None,
            "language": "de",
            "degree": None,
            "alternatives": True,
            "action": None,
        }
        assert gloss["note"] == {
            "template": "“{word}” is not a {language} word",
            "params": {"word": "Adress", "language": "de"},
        }
        assert (await ann.ask("glasses"))["result"] == {
            "on": ["spelling"],
            "dismissed": [],
            "kept": "browser",  # a memory store keeps no private notes (D1857)
            "known": ["spelling"],
        }

    asyncio.run(scenario())


def test_only_the_window_that_wears_the_glasses_is_sent_glosses_and_another_s_typing_updates_them(languages):
    async def scenario():
        hosted = await _text(languages)
        ann, ben = Client(hosted, ANN), Client(hosted, BEN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        hosted.document.execute(InsertText("b1", 21, " Hausflurr"), author="ben")
        await hosted.glasses.settled()
        [frame] = ann.glosses()
        assert frame["text"] == "meine neue Adress ist Hausflurr"
        assert _words(frame) == ["Adress", "Hausflurr"]
        assert ben.glosses() == []
        assert all("gloss" not in json.dumps(f) for f in ben.frames if f.get("event") != "joined")

    asyncio.run(scenario())


def test_a_paragraph_whose_glosses_did_not_change_is_not_sent_again(languages):
    async def scenario():
        hosted = await _text(languages)
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        hosted.document.execute(SplitParagraph("b1", 21, "b2", "body"), author="ann")
        hosted.document.execute(InsertText("b2", 0, "Haus"), author="ann")
        await hosted.glasses.settled()
        assert ann.glosses() == []  # b1's text is as it was, and the new b2 has nothing to gloss

    asyncio.run(scenario())


def test_a_correction_takes_its_gloss_away(languages):
    async def scenario():
        hosted = await _text(languages)
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        hosted.document.execute(InsertText("b1", 17, "e"), author="ann")
        await hosted.glasses.settled()
        assert ann.glosses()[-1] == {"paragraph": "b1", "text": "meine neue Adresse ist", "glosses": []}

    asyncio.run(scenario())


def test_taking_the_glasses_off_ends_the_glosses(languages):
    async def scenario():
        hosted = await _text(languages)
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        answer = await ann.ask("glasses_wear", {"on": []})
        assert answer["result"] == {"on": [], "paragraphs": []}
        hosted.document.execute(InsertText("b1", 21, " Hausflurr"), author="ann")
        await hosted.glasses.settled()
        assert ann.glosses() == []

    asyncio.run(scenario())


def test_alternatives_are_worked_out_on_request_and_a_viewer_is_offered_none(languages):
    async def scenario():
        hosted = await _text(languages)
        ann, vera = Client(hosted, ANN), Client(hosted, VERA)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        answer = await vera.ask("glasses_wear", {"on": ["spelling"]})
        assert _words(answer["result"]["paragraphs"][0]) == ["Adress"]  # a viewer wears glasses too (D1840)
        params = {"paragraph": "b1", "start": 11, "end": 17}
        assert (await ann.ask("gloss_alternatives", params))["result"]["alternatives"][0] == "Adresse"
        assert (await vera.ask("gloss_alternatives", params))["result"] == {"alternatives": []}
        assert (await ann.ask("gloss_alternatives", {**params, "start": 0, "end": 5}))["result"] == {"alternatives": []}
        assert (await ann.ask("gloss_alternatives", {**params, "paragraph": "nowhere"}))["result"] == {
            "alternatives": []
        }

    asyncio.run(scenario())


def test_a_viewer_is_sent_her_glosses_when_the_text_changes(languages):
    async def scenario():
        hosted = await _text(languages)
        vera = Client(hosted, VERA)
        await vera.ask("glasses_wear", {"on": ["spelling"]})
        hosted.document.execute(InsertText("b1", 21, " Hausflurr"), author="ann")
        await hosted.glasses.settled()
        assert _words(vera.glosses()[-1]) == ["Adress", "Hausflurr"]

    asyncio.run(scenario())


def test_a_dismissed_gloss_stays_away_until_its_words_change(languages):
    async def scenario():
        hosted = await _text(languages)
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        answer = await ann.ask(
            "gloss_dismiss", {"paragraph": "b1", "start": 11, "end": 17, "words": "Adress", "glasses": "spelling"}
        )
        assert answer["result"] == {
            "dismissed": {"glasses": "spelling", "paragraph": "b1", "start": 11, "end": 17, "words": "Adress"}
        }
        await hosted.glasses.settled()
        assert ann.glosses()[-1]["glosses"] == []
        hosted.document.execute(InsertText("b1", 16, "e"), author="ann")  # "Adreses"
        await hosted.glasses.settled()
        assert _words(ann.glosses()[-1]) == ["Adreses"]

    asyncio.run(scenario())


def test_what_she_dismissed_comes_with_her_glasses_and_goes_when_she_takes_them_off(languages):
    async def scenario():
        hosted = await _text(languages)
        ann = Client(hosted, ANN)
        dismissed = [{"glasses": "spelling", "paragraph": "b1", "start": 11, "end": 17, "words": "Adress"}]
        answer = await ann.ask("glasses_wear", {"on": ["spelling"], "dismissed": [*dismissed, "nonsense"]})
        assert answer["result"]["paragraphs"] == []
        assert hosted.glasses.dismissed(ann.connection) == {("spelling", "b1", 11, 17, "Adress")}
        await ann.ask("glasses_wear", {"on": []})
        assert hosted.glasses.dismissed(ann.connection) == set()
        answer = await ann.ask("glasses_wear", {"on": ["spelling"]})
        assert _words(answer["result"]["paragraphs"][0]) == ["Adress"]

    asyncio.run(scenario())


def test_glasses_leave_nothing_in_the_document_or_its_history(languages):
    async def scenario():
        hosted = await _text(languages)
        before = (hosted.document.revision, len(hosted.document.log.path(hosted.document.revision)))
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        await ann.ask("gloss_dismiss", {"paragraph": "b1", "start": 11, "end": 17, "words": "Adress"})
        assert (hosted.document.revision, len(hosted.document.log.path(hosted.document.revision))) == before

    asyncio.run(scenario())


def test_a_window_that_closes_wears_nothing_more(languages):
    async def scenario():
        hosted = await _text(languages)
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        ann.connection.close()
        assert hosted.glasses.wearing(ann.connection) == set()
        hosted.document.execute(InsertText("b1", 21, " Hausflurr"), author="ben")
        await hosted.glasses.settled()  # nobody wears glasses: nothing is read

    asyncio.run(scenario())


def test_unknown_glasses_the_ai_and_documents_without_glasses_are_refused(languages):
    async def scenario():
        hosted = await _text(languages)
        ann = Client(hosted, ANN)
        answer = await ann.ask("glasses_wear", {"on": ["spelling", "crystal-ball"]})
        assert answer["error"]["code"] == "invalid" and "crystal-ball" in answer["error"]["message"]
        ai = Client(hosted, Account.for_ai(frozenset({"glasses"})))
        assert (await ai.ask("glasses"))["error"]["code"] == "forbidden"

    asyncio.run(scenario())


def test_a_document_no_glasses_read_has_no_desk():
    async def scenario():
        hub = Hub(MemoryProvider(ListModel))
        hosted = await hub.open("plan", create=True)
        assert hosted.glasses is None

    asyncio.run(scenario())


def test_a_server_without_languages_leaves_no_gloss(languages):
    async def scenario():
        hosted = await _text(None)
        ann = Client(hosted, ANN)
        answer = await ann.ask("glasses_wear", {"on": ["spelling"]})
        assert answer["result"] == {"on": ["spelling"], "paragraphs": []}
        assert (await ann.ask("gloss_alternatives", {"paragraph": "b1", "start": 11, "end": 17}))["result"] == {
            "alternatives": []
        }

    asyncio.run(scenario())


# ---------------------------------------------------------------------------------------- the desk on its own
def test_a_reading_whose_paragraph_changed_meanwhile_is_not_used(languages):
    """D1841: late results are dropped; the paragraph is read again on the next pass."""
    model = TextModel()
    text = {"now": "meine neue Adress ist"}

    def paragraphs():
        from claudia_core.paragraphs import Paragraph

        return [Paragraph("b1", "body", text["now"])]

    async def run(work):
        result = work()
        text["now"] = "meine neue Adresse ist"  # she typed while it was read
        return result

    desk = GlassesDesk(paragraphs, lambda: "de", lambda: languages, run=run, delay=0)
    sent: list = []

    class Window:
        def deliver(self, frame):
            sent.append(frame)

    async def scenario():
        answer = await desk.wear(Window(), ["spelling"])
        assert answer == []  # the one reading was of words that are no longer there
        assert model is not None

    asyncio.run(scenario())


def test_the_cache_reads_a_paragraph_s_text_once_whoever_wears_the_glasses(languages):
    read = []

    class Counting(SpellingGlasses):
        def read(self, paragraph, words, packages, stated):
            read.append(paragraph.text)
            return super().read(paragraph, words, packages, stated)

    from claudia_core.paragraphs import Paragraph

    desk = GlassesDesk(
        lambda: [Paragraph("b1", "body", "meine Adress")],
        lambda: "de",
        lambda: languages,
        glasses={"spelling": Counting()},
    )

    class Window:
        def deliver(self, frame):
            pass

    async def scenario():
        await desk.wear(Window(), ["spelling"])
        await desk.wear(Window(), ["spelling"])
        assert read == ["meine Adress"]

    asyncio.run(scenario())


def test_spelling_checks_each_word_in_its_detected_language_with_the_stated_region(tmp_path):
    from claudia_core.paragraphs import Paragraph
    from claudia_language import builtin_detectors, read_words

    packages = read_languages(write_packages(tmp_path))
    glasses = SpellingGlasses()
    paragraph = Paragraph("b1", "body", "the colour is the color")
    words = read_words(paragraph.text, Stated("en-US"), packages, builtin_detectors()["stated"])
    assert [g.words for g in glasses.read(paragraph, words, packages, Stated("en-US"))] == ["colour"]
    assert [g.words for g in glasses.read(paragraph, words, packages, Stated("en"))] == ["color"]  # plain en is en-GB
    assert glasses.alternatives("colr", "en", packages, "en-US")[:1] == ["color"]


def test_a_gloss_names_what_a_dismissal_names():
    gloss = Gloss("spelling", "b1", 0, 6, "Adress", "misspelled", msg("x"))
    assert gloss.key == ("spelling", "b1", 0, 6, "Adress")
    assert (
        dismissal_of({"glasses": "spelling", "paragraph": "b1", "start": 0, "end": 6, "words": "Adress"}) == gloss.key
    )
    for bad in (
        None,
        [],
        {"glasses": "spelling"},
        {"glasses": 1, "paragraph": "b1", "start": 0, "end": 6, "words": ""},
    ):
        assert dismissal_of(bad) is None
    assert dismissal_of({"glasses": "s", "paragraph": "b", "start": True, "end": 6, "words": ""}) is None


# ----------------------------------------------------- kept in her private notes, or her browser (D1857)
class Notes:
    """A store that keeps private notes, in memory: one scrapbook per document and person."""

    def __init__(self):
        from claudia_core import Scrapbook

        self.books: dict[tuple[str, str], Scrapbook] = {}
        self._empty = Scrapbook

    def take_private(self, doc_id, name):
        return name  # the key is her name here

    def scrapbook(self, doc_id, private):
        return self.books.get((doc_id, private), self._empty())

    def change_scrapbook(self, doc_id, private, change):
        self.books[(doc_id, private)] = change(self.scrapbook(doc_id, private))
        return self.books[(doc_id, private)]


async def _kept_text(languages, notes):
    hub = Hub(MemoryProvider(TextModel), methods=composes_methods, directory=notes)
    hub.languages = languages
    hosted = await hub.open("brief", create=True)
    hosted.glasses.delay = 0
    hosted.document.execute(SetLanguage("de"), author="ann")
    hosted.document.execute(InsertText("b1", 0, "meine neue Adress ist"), author="ann")
    return hosted


def test_her_glasses_are_kept_in_her_private_notes_and_come_back_in_another_window(languages):
    async def scenario():
        notes = Notes()
        hosted = await _kept_text(languages, notes)
        first = Client(hosted, ANN)
        assert (await first.ask("glasses"))["result"]["kept"] == "document"
        await first.ask("glasses_wear", {"on": ["spelling"]})
        first.connection.close()
        again = Client(hosted, ANN)  # another browser, another day
        assert (await again.ask("glasses"))["result"] == {
            "on": ["spelling"],
            "dismissed": [],
            "kept": "document",
            "known": ["spelling"],
        }
        assert (await Client(hosted, BEN).ask("glasses"))["result"]["on"] == []  # Ben's are his own

    asyncio.run(scenario())


def test_a_dismissal_is_kept_lapses_when_its_words_change_and_goes_with_the_glasses(languages):
    async def scenario():
        notes = Notes()
        hosted = await _kept_text(languages, notes)
        ann = Client(hosted, ANN)
        await ann.ask("glasses_wear", {"on": ["spelling"]})
        await ann.ask("gloss_dismiss", {"paragraph": "b1", "start": 11, "end": 17, "words": "Adress"})
        kept = (await Client(hosted, ANN).ask("glasses"))["result"]["dismissed"]
        assert kept == [{"glasses": "spelling", "paragraph": "b1", "start": 11, "end": 17, "words": "Adress"}]
        hosted.document.execute(InsertText("b1", 16, "e"), author="ben")
        assert (await Client(hosted, ANN).ask("glasses"))["result"]["dismissed"] == []  # lapsed (D1842)
        await ann.ask("glasses_wear", {"on": []})
        assert notes.scrapbook("brief", "ann").glasses.on == ()
        assert notes.scrapbook("brief", "ann").glasses.dismissed == ()

    asyncio.run(scenario())


def test_a_viewer_keeps_her_glasses_in_her_browser(languages):
    async def scenario():
        notes = Notes()
        hosted = await _kept_text(languages, notes)
        vera = Client(hosted, VERA)
        assert (await vera.ask("glasses"))["result"]["kept"] == "browser"
        await vera.ask("glasses_wear", {"on": ["spelling"]})
        assert (await vera.ask("glasses"))["result"]["on"] == ["spelling"]  # what this window wears now
        assert notes.books == {}

    asyncio.run(scenario())


def test_dismissing_without_glasses_on_keeps_nothing(languages):
    async def scenario():
        notes = Notes()
        hosted = await _kept_text(languages, notes)
        ann = Client(hosted, ANN)
        answer = await ann.ask("gloss_dismiss", {"paragraph": "b1", "start": 11, "end": 17, "words": "Adress"})
        assert answer["ok"]
        assert notes.books == {}

    asyncio.run(scenario())


def test_a_word_the_detector_was_unsure_of_that_another_language_has_is_not_glossed(tmp_path):
    """E17.3: correct words of another language are never marked, also when the detector leaned the wrong way."""
    from claudia_core.paragraphs import Paragraph
    from claudia_language import WordLanguage
    from claudia_language._detection import Detection

    packages = read_languages(write_packages(tmp_path))
    paragraph = Paragraph("b1", "body", "Haus Adress")
    unsure = Detection((WordLanguage(0, 4, "en", 0.5), WordLanguage(5, 11, "en", 0.5)), "test 1")
    sure = Detection((WordLanguage(0, 4, "en", 0.95), WordLanguage(5, 11, "en", 0.95)), "test 1")
    assert [g.words for g in SpellingGlasses().read(paragraph, unsure, packages, Stated("en"))] == ["Adress"]
    assert [g.words for g in SpellingGlasses().read(paragraph, sure, packages, Stated("en"))] == ["Haus", "Adress"]


def test_a_text_in_a_language_the_server_has_no_package_for_is_not_checked(tmp_path):
    """spelling-glasses.feature: a server with only the German package checks no English word."""

    async def scenario():
        write_packages(tmp_path / "languages")
        only = tmp_path / "only-german"
        only.mkdir()
        for package in (tmp_path / "languages").iterdir():
            if package.name.startswith("de"):
                package.rename(only / package.name)
        german = LanguageService.from_folder(only)
        hub = Hub(MemoryProvider(TextModel), methods=composes_methods)
        hub.languages = german
        hosted = await hub.open("letter", create=True)
        hosted.glasses.delay = 0
        hosted.document.execute(SetLanguage("en-GB"), author="ann")
        hosted.document.execute(InsertText("b1", 0, "my adress is in London"), author="ann")
        await hosted.glasses.settled()
        ann = Client(hosted, ANN)
        answer = await ann.ask("glasses_wear", {"on": ["spelling"]})
        assert answer["result"]["on"] == ["spelling"]
        assert [g for p in answer["result"]["paragraphs"] for g in p["glosses"]] == []

    asyncio.run(scenario())
