"""Persisting the server's own settings and its administrators under its state folder."""

import sys

import pytest

from claudia_server.admin import AdminDirectory
from claudia_server.server_settings import (
    AiSettings,
    FontSettings,
    ServerSettings,
    TypesetSettings,
    checked_got_fonts_limit,
    load_admins,
    load_settings,
    save_admins,
    save_settings,
)


def test_fresh_settings_when_nothing_was_ever_saved(tmp_path):
    settings = load_settings(tmp_path, default_max_documents=99)
    assert settings.max_documents == 99
    assert settings.access_secret is None
    assert settings.ai == AiSettings()
    assert settings.typeset == TypesetSettings()
    assert settings.changed == {}


def test_settings_round_trip_through_disk(tmp_path):
    settings = ServerSettings(
        max_documents=5,
        access_secret="a-long-enough-secret",
        ai=AiSettings(model_dir="/models/qwen", device="GPU", max_tokens=256, timeout=60.0),
        typeset=TypesetSettings(xelatex="/usr/bin/xelatex", pdftocairo=None),
    )
    settings.note_changed("max_documents", "tobi")
    save_settings(tmp_path, settings)

    loaded = load_settings(tmp_path, default_max_documents=1)
    assert loaded.max_documents == 5
    assert loaded.access_secret == "a-long-enough-secret"
    assert loaded.ai == settings.ai
    assert loaded.typeset == settings.typeset
    assert loaded.changed["max_documents"].by == "tobi"


def test_the_settings_file_is_private(tmp_path):
    save_settings(tmp_path, ServerSettings(max_documents=1))
    path = tmp_path / "admin" / "settings.json"
    assert path.is_file()
    if sys.platform != "win32":  # Windows has no POSIX permission bits to check
        assert (path.stat().st_mode & 0o777) == 0o600


def test_a_damaged_settings_file_does_not_stop_the_server(tmp_path):
    folder = tmp_path / "admin"
    folder.mkdir()
    (folder / "settings.json").write_text("not json", encoding="utf-8")
    settings = load_settings(tmp_path, default_max_documents=7)
    assert settings.max_documents == 7


def test_public_dict_never_carries_the_access_secret_itself():
    settings = ServerSettings(max_documents=5, access_secret="a-long-enough-secret")
    public = settings.to_public_dict()
    assert public["access_secret_set"] is True
    assert "access_secret" not in public
    assert "a-long-enough-secret" not in repr(public)


def test_admins_round_trip_through_disk(tmp_path):
    admins = AdminDirectory(cost=2**4)
    admins.add("tobi", "correct horse battery", added="2026-01-01T00:00:00.000Z")
    save_admins(tmp_path, admins)

    restored = AdminDirectory()
    load_admins(tmp_path, restored)
    assert restored.verify("tobi", "correct horse battery") is not None


def test_loading_admins_when_none_were_ever_saved_leaves_the_directory_empty(tmp_path):
    directory = AdminDirectory()
    load_admins(tmp_path, directory)
    assert len(directory) == 0


def test_a_damaged_admins_file_leaves_the_directory_empty_rather_than_stopping_the_server(tmp_path):
    folder = tmp_path / "admin"
    folder.mkdir()
    (folder / "admins.json").write_text("not json", encoding="utf-8")
    directory = AdminDirectory()
    load_admins(tmp_path, directory)
    assert len(directory) == 0


# -- the tools behind containers (D392) -------------------------------------------------------------------
def test_the_tools_of_containers_are_empty_until_an_administrator_sets_them(tmp_path):
    from claudia_server.server_settings import RenderSettings

    assert load_settings(tmp_path, default_max_documents=1).render == RenderSettings()


def test_the_tools_survive_the_disk_and_a_file_from_before_them_still_loads(tmp_path):
    from claudia_server.server_settings import RenderSettings

    settings = ServerSettings(
        max_documents=5,
        render=RenderSettings(
            tools={"typst": "/opt/typst/typst", "mmdc": {"path": "/opt/mmdc", "chrome": "/usr/bin/chrome"}},
            plugins_dir="/srv/plugins",
        ),
    )
    save_settings(tmp_path, settings)
    assert load_settings(tmp_path, default_max_documents=1).render == settings.render
    old = settings.dump()
    del old["render"]
    assert ServerSettings.load(old).render == RenderSettings()
    assert settings.to_public_dict()["render"]["plugins_dir"] == "/srv/plugins"


# -- Server settings ▸ Fonts: getting open fonts (D1803) --------------------------------------------------------------


def test_getting_open_fonts_is_on_with_a_limit_of_2_gb_on_a_fresh_server(tmp_path):
    fonts = load_settings(tmp_path, default_max_documents=1).fonts
    assert fonts == FontSettings(get_open_fonts=True, got_fonts_limit=2 * 1024**3)


def test_the_switch_and_the_limit_survive_the_disk_and_a_file_from_before_them_still_loads(tmp_path):
    settings = ServerSettings(max_documents=5, fonts=FontSettings(get_open_fonts=False, got_fonts_limit=500 * 1024**2))
    save_settings(tmp_path, settings)
    assert load_settings(tmp_path, default_max_documents=1).fonts == settings.fonts
    old = settings.dump()
    del old["fonts"]
    assert ServerSettings.load(old).fonts == FontSettings()
    assert settings.to_public_dict()["fonts"] == {"get_open_fonts": False, "got_fonts_limit": 500 * 1024**2}


def test_a_limit_of_100_mb_or_more_is_taken(tmp_path):
    assert checked_got_fonts_limit(100 * 1024**2) == 100 * 1024**2
    assert checked_got_fonts_limit(500 * 1024**2) == 500 * 1024**2


def test_a_limit_below_100_mb_or_not_a_whole_number_is_refused_in_words():
    for value in (100 * 1024**2 - 1, 0, -5, 2.5e9, "2 GB", True, None):
        with pytest.raises(ValueError, match="at least 100 MB"):
            checked_got_fonts_limit(value)
