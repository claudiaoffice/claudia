"""The server's language packages (E17.9, D1852, D1855, ``specs/server/language-packages.feature``): from
``--languages``, ``$CLAUDIA_LANGUAGES_DIR`` or ``STATE_DIR/languages``, checked at start and named in the banner, a
broken one left out with the reason, their data read when first asked."""

from __future__ import annotations

import pytest
from claudia_composes_io import text_to_docx
from starlette.testclient import TestClient

from claudia_composes import InsertText, TextModel
from claudia_core import Document, MemoryStore
from claudia_core.testing import ListModel
from claudia_language import PackageError, Stated, load_detectors
from claudia_language.testing import write_package, write_packages
from claudia_server.app import create_app
from claudia_server.auth import ScryptDirectory
from claudia_server.cli import UsageError, make_plan
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.hyphenation import HyphenationService, Language, PatternFile
from claudia_server.languages import LanguageService
from claudia_server.server_settings import ServerSettings, WritingSettings


@pytest.fixture(autouse=True)
def _no_installed_languages(monkeypatch):
    """The packages of an installation on this machine are not those of the test."""
    monkeypatch.delenv("CLAUDIA_LANGUAGES_DIR", raising=False)


def _plan(tmp_path, *more):
    return make_plan(["--no-tls", "--state-dir", str(tmp_path / "s"), *more])


def _language_lines(plan):
    return [line for line in plan.banner if "language" in line or "syllables" in line]


def test_the_server_says_at_start_which_languages_it_has(tmp_path):
    write_packages(tmp_path / "s" / "languages")
    lines = _language_lines(_plan(tmp_path))
    folder = tmp_path / "s" / "languages"
    assert lines[0] == f"languages for the writing tools: de (German), en (English), from {folder}"


def test_a_folder_given_on_the_command_line_is_read_instead(tmp_path):
    write_package(tmp_path / "elsewhere", "en")
    lines = _language_lines(_plan(tmp_path, "--languages", str(tmp_path / "elsewhere")))
    assert lines[0].startswith("languages for the writing tools: en (English), from ")


def test_an_installation_names_its_packages_in_the_environment(tmp_path, monkeypatch):
    """An installer brings the German and English packages and says where with ``CLAUDIA_LANGUAGES_DIR`` (D1855)."""
    write_packages(tmp_path / "installed")
    write_package(tmp_path / "s" / "languages", "de")
    monkeypatch.setenv("CLAUDIA_LANGUAGES_DIR", str(tmp_path / "installed"))
    lines = _language_lines(_plan(tmp_path))
    assert lines[0] == f"languages for the writing tools: de (German), en (English), from {tmp_path / 'installed'}"
    write_package(tmp_path / "given", "en")
    lines = _language_lines(_plan(tmp_path, "--languages", str(tmp_path / "given")))
    assert lines[0].startswith("languages for the writing tools: en (English), from ")  # the command line wins


def test_a_folder_in_the_environment_must_exist(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDIA_LANGUAGES_DIR", str(tmp_path / "missing"))
    with pytest.raises(UsageError, match="CLAUDIA_LANGUAGES_DIR"):
        _plan(tmp_path)


def test_a_server_without_packages_says_so_and_starts(tmp_path):
    [line, *_] = _language_lines(_plan(tmp_path))
    assert line.startswith("no language packages in ")
    assert "--languages DIR" in line


def test_a_folder_on_the_command_line_must_exist(tmp_path):
    with pytest.raises(UsageError, match="--languages"):
        _plan(tmp_path, "--languages", str(tmp_path / "missing"))


def test_a_broken_package_is_left_out_and_named(tmp_path):
    write_packages(tmp_path / "s" / "languages")
    (tmp_path / "s" / "languages" / "en" / "dictionary" / "en-GB.dic").unlink()
    lines = _language_lines(_plan(tmp_path))
    assert lines[0].startswith("languages for the writing tools: de (German), from ")
    assert "  not used, language package en: dictionary/en-GB.dic is missing" in lines


def test_the_server_reads_a_dictionary_when_first_asked_and_names_a_damaged_one_then(tmp_path):
    """The start does not wait for the data (D1855); what is damaged in a file is found on the first question."""
    write_packages(tmp_path)
    (tmp_path / "en" / "dictionary" / "en-GB.aff").write_bytes(b"SFX S Y 9\nSFX S\n")
    service = LanguageService.from_folder(tmp_path)
    assert service.languages.tags == ("de", "en")
    assert service.languages.dictionary_for("de").is_right("Adresse")
    with pytest.raises(PackageError, match="dictionary/en-GB could not be read"):
        service.languages.dictionary_for("en-GB").is_right("colour")


def test_a_dictionary_without_hyphenation_patterns_is_named(tmp_path):
    root = write_packages(tmp_path)
    german = Language("de", (), "German", "MIT", PatternFile("de.pat.txt", "https://e/p", "0" * 64, 1), None)
    service = LanguageService.from_folder(root, HyphenationService((german,), {}))
    lines = service.banner()
    assert "  en-GB: no hyphenation patterns for en-GB, so its syllables are not counted" in lines
    assert not any(line.startswith("  de-DE") for line in lines)
    assert service.languages.dictionary_for("de").is_right("Adresse")


def test_the_server_lists_its_languages_and_where_their_data_comes_from(tmp_path):
    """Help ▸ About ▸ Data and licences reads this (E17.9, D1852, D1854): the sources of the packages the server has."""
    write_package(tmp_path, "de")
    service = LanguageService.from_folder(tmp_path)
    client = TestClient(create_app(Hub(MemoryProvider(ListModel)), ScryptDirectory(), languages=service))
    answer = client.get("/api/languages")
    assert answer.status_code == 200
    assert answer.headers["cache-control"] == "no-cache"
    data = answer.json()
    assert data["format"] == 1
    [german] = data["languages"]
    assert (german["tag"], german["name"], german["dictionaries"]) == ("de", "German", ["de-DE"])
    assert [(s["source"], s["licence"]) for s in german["sources"]] == [
        ("igerman98", "GPL-2.0-or-later"),
        ("OpenThesaurus", "LGPL-2.1-or-later"),
    ]
    assert german["sources"][0]["url"] == "https://www.j3e.de/ispell/igerman98/"


def test_a_server_without_packages_lists_none(tmp_path):
    client = TestClient(
        create_app(Hub(MemoryProvider(ListModel)), ScryptDirectory(), languages=LanguageService.from_folder(tmp_path))
    )
    assert client.get("/api/languages").json() == {"format": 1, "languages": []}


# ------------------------------------------------------------------------------- the language detector (E17.2, D1856)
_STICKY = """
from claudia_language import ClaudiaDetector, Weights

class Sticky(ClaudiaDetector):
    name, version, weights = "claudia-sticky", "1", Weights(switch=-100.0, switch_at_break=-100.0)
"""


def test_the_server_names_its_detectors_at_start_and_which_it_uses(tmp_path):
    write_packages(tmp_path / "s" / "languages")
    (tmp_path / "s" / "detectors").mkdir(parents=True)
    (tmp_path / "s" / "detectors" / "sticky.py").write_text(_STICKY, encoding="utf-8")
    (tmp_path / "s" / "detectors" / "broken.py").write_text("raise RuntimeError('half written')\n", "utf-8")
    lines = _plan(tmp_path).banner
    assert "language detectors: claudia (in use), stated, dictionary, letters, claudia-sticky" in lines
    assert "  not used, detector file broken.py: RuntimeError: half written" in lines


def _service(tmp_path, writing):
    detectors, left_out = load_detectors(tmp_path / "detectors")
    return LanguageService.from_folder(
        write_packages(tmp_path / "languages"), detectors=detectors, left_out=left_out, settings=lambda: writing
    )


def test_the_server_reads_words_with_the_detector_the_settings_name_and_a_change_applies_at_once(tmp_path):
    (tmp_path / "detectors").mkdir()
    (tmp_path / "detectors" / "sticky.py").write_text(_STICKY, encoding="utf-8")
    writing = WritingSettings()
    service = _service(tmp_path, writing)
    text = "meine neue car ist"
    detection = service.read_words(text, Stated("de"))
    assert (detection.detector, detection.words[2].language) == ("claudia 1", "en")
    writing.detector = "claudia-sticky"  # as Server settings ▸ Writing tools changes it: no restart
    detection = service.read_words(text, Stated("de"))
    assert (detection.detector, detection.words[2].language) == ("claudia-sticky 1", "de")


def test_a_detector_the_server_does_not_have_means_claudia_and_the_banner_says_so(tmp_path):
    service = _service(tmp_path, WritingSettings(detector="gone"))
    assert service.read_words("meine neue", Stated("de")).detector == "claudia 1"
    assert "  the server settings name the detector 'gone', which this server does not have" in service.banner()


def test_the_writing_settings_are_kept_with_the_others():
    settings = ServerSettings(max_documents=5, writing=WritingSettings(detector="claudia-sticky"))
    assert ServerSettings.load(settings.dump()).writing.detector == "claudia-sticky"
    assert settings.to_public_dict()["writing"] == {"detector": "claudia-sticky"}
    assert ServerSettings.load({"max_documents": 5}).writing.detector == "claudia"


def test_detecting_changes_nothing_in_the_document(tmp_path):
    """D1843: what the detector finds is the glasses' alone; never in the document, its history or an export."""
    doc = Document(TextModel(), store=MemoryStore())
    doc.execute(InsertText("b1", 0, "meine neue Adress ist the house"), author="ann")
    before = (doc.revision, len(doc.log.path(doc.revision)), text_to_docx(doc.model))
    service = _service(tmp_path, WritingSettings())
    detection = service.read_words("meine neue Adress ist the house", Stated("de"))
    assert [w.language for w in detection.words] == ["de", "de", "de", "de", "en", "en"]
    assert (doc.revision, len(doc.log.path(doc.revision)), text_to_docx(doc.model)) == before


# ------------------------------------------------------------------- Server settings ▸ Writing tools (E17.2, D1856)
_CODE, _PASSWORD = "K7QM-4TXR-92HB", "correct horse battery"


def _admin_app(tmp_path, detectors_folder=None):
    from claudia_server.admin import AdminDirectory
    from claudia_server.admin_api import AdminContext, AiRuntime
    from claudia_server.admin_sessions import AdminSessions
    from claudia_server.setup_code import SetupCode

    settings = ServerSettings(max_documents=5)
    detectors, left_out = load_detectors(detectors_folder)
    service = LanguageService.from_folder(
        write_packages(tmp_path / "languages"),
        detectors=detectors,
        left_out=left_out,
        settings=lambda: settings.writing,
    )
    admin = AdminContext(
        admins=AdminDirectory(cost=2**4),
        sessions=AdminSessions(),
        settings=settings,
        state_dir=tmp_path,
        ai_runtime=AiRuntime(models=(ListModel,), enabled=True),
        exposed=True,
        setup_code=SetupCode.of(_CODE),
        languages=service,
    )
    app = create_app(Hub(MemoryProvider(ListModel)), ScryptDirectory(), admin=admin, languages=service)
    return app, admin, service


def _signed_in(client):
    answer = client.post("/api/admin/setup", json={"name": "tobi", "password": _PASSWORD, "code": _CODE})
    return {"Authorization": f"Bearer {answer.json()['token']}"}


def test_the_settings_page_lists_the_detectors_and_the_one_in_use(tmp_path):
    (tmp_path / "detectors").mkdir()
    (tmp_path / "detectors" / "sticky.py").write_text(_STICKY, encoding="utf-8")
    (tmp_path / "detectors" / "broken.py").write_text("raise RuntimeError('half written')\n", "utf-8")
    app, _, _ = _admin_app(tmp_path, tmp_path / "detectors")
    with TestClient(app) as client:
        body = client.get("/api/admin/settings", headers=_signed_in(client)).json()
    assert body["writing"] == {"detector": "claudia"}
    assert body["detectors"] == {
        "available": [
            {"name": "claudia", "version": "1"},
            {"name": "stated", "version": "1"},
            {"name": "dictionary", "version": "1"},
            {"name": "letters", "version": "1"},
            {"name": "claudia-sticky", "version": "1"},
        ],
        "in_use": "claudia",
        "left_out": [{"file": "broken.py", "why": "RuntimeError: half written"}],
    }


def test_an_administrator_switches_the_detector_and_the_next_text_is_read_by_it(tmp_path):
    (tmp_path / "detectors").mkdir()
    (tmp_path / "detectors" / "sticky.py").write_text(_STICKY, encoding="utf-8")
    app, admin, service = _admin_app(tmp_path, tmp_path / "detectors")
    with TestClient(app) as client:
        answer = client.put(
            "/api/admin/settings/writing", headers=_signed_in(client), json={"detector": "claudia-sticky"}
        )
    assert answer.status_code == 200
    assert answer.json()["detectors"]["in_use"] == "claudia-sticky"
    assert answer.json()["changed"]["writing"]["by"] == "tobi"
    assert service.read_words("meine neue car ist", Stated("de")).detector == "claudia-sticky 1"  # no restart
    from claudia_server.server_settings import load_settings

    assert load_settings(tmp_path, default_max_documents=1).writing.detector == "claudia-sticky"


@pytest.mark.parametrize("bad", ["gone", "", None, 3])
def test_a_detector_the_server_does_not_have_is_refused_and_nothing_changes(tmp_path, bad):
    app, admin, _ = _admin_app(tmp_path)
    with TestClient(app) as client:
        answer = client.put("/api/admin/settings/writing", headers=_signed_in(client), json={"detector": bad})
    assert answer.status_code == 400
    assert "no language detector named" in answer.json()["detail"]
    assert admin.settings.writing.detector == "claudia"


def test_the_writing_setting_needs_an_administrator(tmp_path):
    app, _, _ = _admin_app(tmp_path)
    with TestClient(app) as client:
        assert client.put("/api/admin/settings/writing", json={"detector": "stated"}).status_code in (401, 403)


def test_a_server_without_languages_lists_no_detectors(tmp_path):
    from claudia_server.admin_api import AdminContext, _detectors

    context = AdminContext.__new__(AdminContext)
    object.__setattr__(context, "languages", None)
    assert _detectors(context) == {"available": [], "in_use": None, "left_out": []}
