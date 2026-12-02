"""The one way the tests run LibreOffice (claudia_test_documents.libreoffice, E10.32)."""

from __future__ import annotations

import subprocess

import pytest

from claudia_odf_io import new_package
from claudia_opc_io import read_parts
from claudia_test_documents import libreoffice

_DECLARED = 'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
_TEXT = 'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'


def a_text(words: str) -> bytes:
    content = (
        f'<?xml version="1.0" encoding="UTF-8"?><office:document-content {_DECLARED} {_TEXT} office:version="1.3">'
        f"<office:body><office:text><text:p>{words}</text:p></office:text></office:body></office:document-content>"
    )
    styles = f'<?xml version="1.0" encoding="UTF-8"?><office:document-styles {_DECLARED} office:version="1.3"/>'
    return new_package("text", content.encode(), styles.encode())


def test_a_file_comes_back_as_libreoffice_saved_it(tmp_path):
    saved = libreoffice.round_trip(a_text("Hello"), "hello.odt", "odt", tmp_path)
    assert b"Hello" in read_parts(saved)["content.xml"]
    assert libreoffice.round_trip(a_text("Hello"), "hello.odt", "txt:Text", tmp_path / "again").endswith(b"Hello\n")


def test_without_libreoffice_the_test_is_skipped_and_says_why(monkeypatch, tmp_path):
    monkeypatch.setattr(libreoffice.shutil, "which", lambda _: None)
    with pytest.raises(pytest.skip.Exception, match="LibreOffice"):
        libreoffice.round_trip(b"", "nothing.odt", "odt", tmp_path)


def test_a_run_that_writes_nothing_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(libreoffice.shutil, "which", lambda _: "/usr/bin/soffice")
    monkeypatch.setattr(libreoffice.subprocess, "run", lambda *_, **__: subprocess.CompletedProcess([], 0))
    with pytest.raises(RuntimeError, match="nothing.odt"):
        libreoffice.round_trip(b"", "nothing.odt", "odt", tmp_path)
