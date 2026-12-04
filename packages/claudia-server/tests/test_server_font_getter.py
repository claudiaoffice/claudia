"""The server's Gets of open fonts from font sources (E3.13 slice d; D1802, D1803, D1804): ``FontGetter`` with a fake
list of font sources whose files lie in the test's folder (``claudia_fonts.testing.write_font_sources``). Nothing
reaches the internet. The document's side (``get_fonts``, the rows, the history line) is
``test_server_font_getting.py``."""

from __future__ import annotations

import asyncio
import json
import threading

import pytest

from claudia_fonts import COLLECTION_FILE, Collection, FontSources, GetRefused
from claudia_fonts.testing import make_font, served_from, write_font_sources
from claudia_server.font_getting import FontGetter, tell_soon
from claudia_server.fonts import FontService
from claudia_server.server_settings import FontSettings


class Server:
    """A server with Fraunces shipped, a folder to add fonts to, its font settings, and a fake list of font sources
    whose downloads it counts."""

    def __init__(self, tmp_path, *, added=True):
        shipped = tmp_path / "shipped"
        shipped.mkdir()
        (shipped / COLLECTION_FILE).write_text(
            json.dumps({"format": 1, "name": "shipped", "licence": "OFL-1.1", "redistributable": True})
        )
        make_font(shipped / "Fraunces-Regular.ttf", "Fraunces")
        self.added = tmp_path / "added"
        self.fonts = FontService.from_folders(
            [], tmp_path / "webfonts", shipped=[shipped], added_root=self.added if added else None
        )
        self.settings = FontSettings()
        self.served = tmp_path / "served"
        self.sources = FontSources.from_data(write_font_sources(self.served))
        self.downloaded: list[str] = []

    def download(self, url: str) -> bytes:
        self.downloaded.append(url)
        return served_from(self.served)(url)

    def held_back(self, gate: threading.Event):
        """A download that waits until ``gate`` is set: a Get that is still running."""

        def download(url: str) -> bytes:
            gate.wait(timeout=30)
            return self.download(url)

        return download

    def getter(self, download=None) -> FontGetter:
        return FontGetter(
            self.fonts,
            lambda: self.settings,
            sources=lambda: self.sources,
            download=lambda _source: download or self.download,
        )

    def families(self) -> set[str]:
        return {f.family for f in self.fonts.catalogue.fonts()}


@pytest.fixture
def server(tmp_path):
    return Server(tmp_path)


def heard() -> tuple[list[tuple[str, int, int]], object]:
    said: list[tuple[str, int, int]] = []
    return said, lambda state, done, total: said.append((state, done, total))


REPORT, LETTER = object(), object()  # two documents, as the getter tells them apart


def get(getter: FontGetter, family: str, listener=lambda *_: None) -> None:
    asyncio.run(getter.get(getter.offer(family), listener, REPORT))


# -- what Get offers ------------------------------------------------------------------------------------------------
def test_get_offers_a_family_a_font_source_has_with_what_it_downloads(server):
    getter = server.getter()
    lato = getter.offer("Lato")
    assert (lato.family, lato.source.name) == ("Lato", "Google Fonts")
    lato_files = [p for p in server.served.rglob("*") if "/ofl/lato/" in p.as_posix()]
    assert lato.download_size == sum(len(p.read_bytes()) for p in lato_files)
    assert getter.offer("lato bold").family == "Lato"  # Word's style-linked name: the whole family
    assert getter.offer("Liberation Serif").source.name == "the Liberation fonts"
    assert getter.offer("Calibri") is None


def test_get_is_offered_nowhere_while_the_switch_is_off(server):
    server.settings.get_open_fonts = False
    assert server.getter().offer("Lato") is None
    assert not server.getter().on


def test_get_is_offered_nowhere_on_a_server_without_a_folder_to_add_fonts_to(tmp_path):
    """Edge case 25: as when switched off."""
    getter = Server(tmp_path, added=False).getter()
    assert getter.offer("Lato") is None
    assert not getter.on


def test_a_family_over_64_mb_is_not_offered(server):
    """Edge case 19 (D1803): Noto Sans CJK and the like."""
    data = write_font_sources(server.served / "large", google=("Noto Sans CJK",), liberation=())
    data["sources"][0]["families"][0]["files"][0][1] = 64 * 1024 * 1024
    server.sources = FontSources.from_data(data)
    assert server.getter().offer("Noto Sans CJK") is None


# -- a Get -----------------------------------------------------------------------------------------------------------
@pytest.mark.must_not_break("E3.13")
def test_a_get_adds_the_family_as_a_font_collection_of_its_own(server):
    """The key risk of Get: a family that comes from a font source is not on the server afterwards, or comes as
    something other than its own *Anywhere* collection that names nobody (D1804)."""
    said, listener = heard()
    get(server.getter(), "Lato", listener)
    assert "Lato" in server.families()
    [folder] = list(server.added.iterdir())
    record = Collection.from_folder(folder).record
    assert (record.name, record.licence, record.redistributable, record.got) == (
        "Lato · Google Fonts",
        "OFL-1.1",
        True,
        True,
    )
    assert record.added_by == ""
    assert record.version == "google/fonts@0123456789ab"
    assert record.source == "https://github.com/google/fonts/tree/0123456789abcdef0123456789abcdef01234567"
    assert sorted(p.name for p in folder.iterdir()) == [
        "Lato-Bold.ttf",
        "Lato-Regular.ttf",
        "OFL.txt",
        COLLECTION_FILE,
    ]
    assert said[0][:2] == ("getting", 0)
    assert said[-1][0] == "getting" and said[-1][1] == said[-1][2]
    assert len(server.downloaded) == 3  # two fonts and the licence file


def test_a_family_from_a_release_archive_is_got_the_same_way(server):
    get(server.getter(), "Liberation Serif")
    assert "Liberation Serif" in server.families()
    [folder] = list(server.added.iterdir())
    assert Collection.from_folder(folder).record.name == "Liberation Serif · the Liberation fonts"
    assert (folder / "LICENSE").is_file()


@pytest.mark.parametrize(
    ("spoil", "code"),
    [
        (lambda s: (s.served / "raw.githubusercontent.com").rename(s.served / "elsewhere"), "unreachable"),
        (
            lambda s: next((s.served / "raw.githubusercontent.com").rglob("Lato-Bold.ttf")).write_bytes(
                b"not the one in the list"
            ),
            "not-expected",
        ),
    ],
)
def test_a_get_that_fails_adds_nothing_and_leaves_no_folder_behind(server, spoil, code):
    spoil(server)
    with pytest.raises(GetRefused) as refused:
        get(server.getter(), "Lato")
    assert refused.value.code == code
    assert "Lato" not in server.families()
    assert not server.added.exists() or not any(server.added.iterdir())


def test_the_space_for_got_fonts_full_refuses_before_downloading(server):
    """D1803: the fonts got so far and the family's download may not pass the limit."""
    getter = server.getter()
    get(getter, "Lato")
    server.settings.got_fonts_limit = server.fonts.got_bytes() + getter.offer("Lora").download_size - 1
    server.downloaded.clear()
    with pytest.raises(GetRefused) as refused:
        get(getter, "Lora")
    assert refused.value.code == "space-full"
    assert server.downloaded == []


def test_a_family_the_server_has_is_not_downloaded_again(server):
    getter = server.getter()
    get(getter, "Lato")
    server.downloaded.clear()
    get(getter, "Lato")
    assert server.downloaded == []


# -- the register (D1802) ----------------------------------------------------------------------------------------------
def test_two_gets_of_one_family_at_once_download_it_once_and_both_hear_it(server):
    getter = server.getter()
    first, second = heard(), heard()

    async def both() -> None:
        lato = getter.offer("Lato")
        await asyncio.gather(getter.get(lato, first[1], REPORT), getter.get(getter.offer("lato"), second[1], LETTER))

    asyncio.run(both())
    assert len(server.downloaded) == 3
    assert len(list(server.added.iterdir())) == 1
    assert {state for state, _, _ in first[0]} == {"getting"}
    assert {state for state, _, _ in second[0]} == {"waiting"}
    assert second[0][-1][1] == second[0][-1][2]  # the one who waits hears the download arrive too


def test_a_new_getter_has_an_empty_register_and_files_already_held_are_not_added_twice(server):
    """A restart loses the register: a Get the old one started is not waited for. When the old one ends after all,
    the files another collection holds by then are not added a second time."""
    gate = threading.Event()
    old, new = server.getter(server.held_back(gate)), server.getter()

    async def restarted() -> None:
        started = asyncio.create_task(old.get(old.offer("Lato"), lambda *_: None, REPORT))
        await asyncio.sleep(0)  # the old Get registers itself and waits for its download
        await new.get(new.offer("Lato"), lambda *_: None, REPORT)
        assert "Lato" in server.families()
        assert not started.done()
        gate.set()
        await started

    asyncio.run(restarted())
    assert len(list(server.added.iterdir())) == 1


def test_a_second_window_of_the_same_document_hears_getting_not_waiting(server):
    """Waiting is for another document's Get (board panel B)."""
    getter = server.getter()
    first, second = heard(), heard()

    async def both() -> None:
        lato = getter.offer("Lato")
        await asyncio.gather(getter.get(lato, first[1], REPORT), getter.get(lato, second[1], REPORT))

    asyncio.run(both())
    assert {state for state, _, _ in second[0]} == {"getting"}
    assert len(server.downloaded) == 3


def test_a_get_that_starts_while_its_family_is_removed_waits_for_the_removal(server):
    """Edge case 22: the removal holds the family, so a Get never finds files in a collection being deleted."""
    getter = server.getter()

    async def removing() -> None:
        async with getter.removing({"Lato"}):
            started = asyncio.create_task(getter.get(getter.offer("Lato"), lambda *_: None, REPORT))
            await asyncio.sleep(0)
            assert not started.done()
            assert server.downloaded == []
        await started
        assert len(server.downloaded) == 3

    asyncio.run(removing())


def test_a_get_thread_that_outlives_its_loop_does_not_raise():
    """At shutdown the loop closes before a Get's thread has said all it has."""
    loop = asyncio.new_event_loop()
    loop.close()
    tell_soon(loop, lambda _done: None, 1)


def test_a_removal_waits_for_a_get_of_the_family_to_end(server):
    """Edge case 22: ``settled`` is what Remove collection… waits on."""
    gate = threading.Event()
    getter = server.getter(server.held_back(gate))

    async def removing() -> None:
        running = asyncio.create_task(getter.get(getter.offer("Lato"), lambda *_: None, REPORT))
        await asyncio.sleep(0)
        settled = asyncio.create_task(getter.settled({"LATO", "Lora"}))
        await asyncio.sleep(0)
        assert not settled.done()
        gate.set()
        await settled
        assert running.done()
        await getter.settled({"Lora"})  # nothing runs for it: at once

    asyncio.run(removing())
