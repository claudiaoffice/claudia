"""How a window gets its signing desk (E2.14 #914): only where signing can work, and with the shell's own dialogs."""

from pathlib import Path

import pytest

from claudia_shell_gtk.signing_window import MAX_KEY_FILE_BYTES, read_key_file


def test_a_key_file_is_read_whole(tmp_path: Path) -> None:
    file = tmp_path / "key.asc"
    file.write_bytes(b"-----BEGIN PGP PRIVATE KEY BLOCK-----")
    assert read_key_file(file) == b"-----BEGIN PGP PRIVATE KEY BLOCK-----"


def test_a_file_too_large_to_be_a_key_is_not_read(tmp_path: Path) -> None:
    file = tmp_path / "film.mkv"
    file.write_bytes(b"x" * (MAX_KEY_FILE_BYTES + 1))
    assert read_key_file(file) is None


def test_a_file_that_cannot_be_read_is_none(tmp_path: Path) -> None:
    assert read_key_file(tmp_path / "missing.asc") is None


@pytest.mark.gtk
def test_without_a_built_signing_page_a_window_does_not_offer_signing(tmp_path, monkeypatch) -> None:
    from claudia_shell_gtk._gi import Gtk
    from claudia_shell_gtk.signing_window import signing_desk_for

    monkeypatch.setenv("CLAUDIA_SIGNING_PAGE_DIR", str(tmp_path))  # an empty folder: no page there
    assert signing_desk_for(Gtk.Window(), dialogs=None, send=lambda _message: None) is None
