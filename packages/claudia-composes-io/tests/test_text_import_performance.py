"""Performance guards for importing a text (PERF-21, PERF-23): reading a docx or an odt grows with its length, no
faster.

Scaling tests, not stopwatches (see ``claudia-core/tests/test_performance.py``): the work of reading a file is counted
(``work_of``) and compared with the work of reading one half as long, or one without unused styles.
"""

from io import BytesIO

import docx
from claudia_composes_io import DOCX, ODT, docx_to_text, text_to_odt
from claudia_composes_io._annotations import name_paragraphs
from docx.enum.style import WD_STYLE_TYPE

from claudia_composes import Paragraph, TextModel
from claudia_core.testing import work_of

SMALL, LARGE = 300, 600


def docx_of(paragraphs: int, *, unused_styles: int = 0) -> bytes:
    """A Word file of short paragraphs with Word's own default style, and ``unused_styles`` styles nobody uses."""
    document = docx.Document()
    for n in range(unused_styles):
        document.styles.add_style(f"Unused {n}", WD_STYLE_TYPE.PARAGRAPH)
    for n in range(paragraphs):
        document.add_paragraph(f"Short paragraph number {n}.")
    out = BytesIO()
    document.save(out)
    return out.getvalue()


def odt_of(paragraphs: int) -> bytes:
    return text_to_odt(docx_to_text(docx_of(paragraphs)))


def test_reading_a_docx_twice_as_long_is_at_most_about_twice_the_work():
    small, large = docx_of(SMALL), docx_of(LARGE)
    assert work_of(lambda: DOCX.read(large)) < work_of(lambda: DOCX.read(small)) * 2.3


def test_reading_an_odt_twice_as_long_is_at_most_about_twice_the_work():
    small, large = odt_of(SMALL), odt_of(LARGE)
    assert work_of(lambda: ODT.read(large)) < work_of(lambda: ODT.read(small)) * 2.3


def test_styles_nobody_uses_hardly_add_to_reading_a_docx():
    """Each paragraph's style is looked up once per style, not once per paragraph among all the file's styles."""
    plain, styled = docx_of(LARGE), docx_of(LARGE, unused_styles=100)
    assert work_of(lambda: DOCX.read(styled)) < work_of(lambda: DOCX.read(plain)) * 1.3


def _bookmarked(paragraphs: int) -> tuple[TextModel, dict[str, list[str]]]:
    """A text of ``paragraphs`` paragraphs, each inside a bookmark that names it."""
    model = TextModel([Paragraph(f"p{n}", "body", f"Paragraph {n}") for n in range(paragraphs)])
    return model, {f"p{n}": [f"Item_{n}"] for n in range(paragraphs)}


def test_naming_twice_as_many_bookmarked_paragraphs_is_at_most_about_twice_the_work():
    """PERF-23: each name is looked up among the names taken so far, not among a set made anew for every name."""
    small, large = _bookmarked(SMALL), _bookmarked(LARGE)
    assert (
        work_of(lambda: name_paragraphs(*large, spaces=False))
        < work_of(lambda: name_paragraphs(*small, spaces=False)) * 2.3
    )
