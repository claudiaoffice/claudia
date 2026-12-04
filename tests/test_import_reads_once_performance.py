"""Performance guard for importing (PERF-18): ``read`` unpacks its file for the model and what the model does not show
together, once, not once for each. Counted openings of the package (a ``zipfile.ZipFile``), on the largest test
document of each format; the fonts a file carries are read on their own (``fonts_in``) and counted with the model."""

from __future__ import annotations

import zipfile
from collections.abc import Callable

import pytest
from test_one_reading_per_import import FILES, FORMATS

LARGEST = {suffix: max((p for p in FILES if p.suffix == suffix), key=lambda p: p.stat().st_size) for suffix in FORMATS}


def openings(monkeypatch: pytest.MonkeyPatch, reading: Callable[[], object]) -> int:
    """How often ``reading`` opens a zip package."""
    count, opening = 0, zipfile.ZipFile.__init__

    def counted(self, *args, **kwargs) -> None:  # noqa: ANN001, ANN002, ANN003 - zipfile's own signature
        nonlocal count
        count += 1
        opening(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(zipfile.ZipFile, "__init__", counted)
        reading()
    return count


@pytest.mark.parametrize("suffix", sorted(FORMATS))
def test_reading_a_file_opens_it_no_more_often_than_reading_its_model_and_fonts(suffix, monkeypatch):
    office_format, to_model, _ = FORMATS[suffix]
    data = LARGEST[suffix].read_bytes()
    alone = openings(monkeypatch, lambda: to_model(data)) + openings(monkeypatch, lambda: office_format.fonts_in(data))
    assert openings(monkeypatch, lambda: office_format.read(data)) == alone
