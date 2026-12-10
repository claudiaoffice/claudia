"""PERF-31: a file brought to the server is opened as a zip once to find what it is, not once by each probe (what
kind of file, the details an office file carries, who made an export)."""

import io
import json
import zipfile

import pytest
from test_server_formats import made

from claudia_server.uploads import UploadDesk


def openings(monkeypatch: pytest.MonkeyPatch, data: bytes, name: str) -> int:
    """How often probing ``data`` opens it as a zip."""
    count, opening = 0, zipfile.ZipFile.__init__

    def counted(self, *args, **kwargs) -> None:  # noqa: ANN001, ANN002, ANN003 - zipfile's own signature
        nonlocal count
        count += 1
        opening(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(zipfile.ZipFile, "__init__", counted)
        UploadDesk().probe(name, data)
    return count


def an_export() -> bytes:
    """The head of a Claudia export (D1270): its ``format`` first, and who made it."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("format", "claudia-export 1\n")
        archive.writestr("export.json", json.dumps({"app": "computes", "exporter": "Ann", "exported_at": "2026-12-10"}))
    return out.getvalue()


@pytest.mark.parametrize("fmt", ["docx", "odt"])
def test_an_office_file_is_opened_once_to_find_what_it_is_and_what_it_says_of_itself(fmt, monkeypatch):
    assert openings(monkeypatch, made(fmt), f"report.{fmt}") == 1


def test_an_export_is_opened_once_to_find_what_it_is_and_who_made_it(monkeypatch):
    upload = UploadDesk().probe("budget.claudia-export", an_export())
    assert (upload.app, upload.made_by) == ("computes", "Ann")
    assert openings(monkeypatch, an_export(), "budget.claudia-export") == 1
