"""Performance guards for lists (E9.21): derived numbering must cost nothing while people type.

Scaling tests, not stopwatches (see ``claudia-core/tests/test_performance.py``): the same operation on a document
of a given size with and without list items, or on a small and a large one; the work is counted (PERF-14).
"""

from claudia_composes import InsertText, TextModel
from claudia_composes.model import Paragraph
from claudia_core import Document, ListBook, ListDef, ListItem, MemoryStore, SetListItem
from claudia_core.testing import work_of

SMALL, LARGE = 2_000, 20_000


def text_with(count: int, *, items: bool) -> Document:
    item = ListItem("l1") if items else None
    paragraphs = [Paragraph(f"b{n}", "body", "x", (), item) for n in range(1, count + 1)]
    return Document(TextModel(paragraphs, lists=ListBook([ListDef("l1", "numbers")])), store=MemoryStore())


def test_typing_costs_the_same_in_a_text_full_of_list_items_as_in_one_without():
    plain, listed = text_with(LARGE, items=False), text_with(LARGE, items=True)
    last = f"b{LARGE}"

    def typing(doc):
        return lambda: [doc.execute(InsertText(last, 0, "a"), author="ann") for _ in range(20)]

    assert work_of(typing(listed)) < work_of(typing(plain)) * 2.0


def test_numbering_a_paragraph_grows_at_most_with_the_size_of_the_text():
    """Setting an item may renumber everything behind it, so it is linear in the text by design (named in the
    docs); it must not be worse than that."""

    def cost(paragraphs: int) -> int:
        doc = text_with(paragraphs, items=True)
        return work_of(lambda: [doc.execute(SetListItem("b1", ListItem("l1", n % 2)), author="ann") for n in range(5)])

    assert cost(LARGE) < cost(SMALL) * 10 * 2.5


def test_finding_a_paragraph_by_id_does_not_read_the_whole_text():
    """PERF-21: an import names every paragraph, and each naming looked its paragraph up by reading them all."""
    small, large = TextModel(paragraphs_of(SMALL)), TextModel(paragraphs_of(LARGE))
    last_small, last_large = f"b{SMALL}", f"b{LARGE}"
    small.paragraph(last_small)  # (the places are known after the first look)
    large.paragraph(last_large)

    assert work_of(lambda: large.paragraph(last_large)) <= work_of(lambda: small.paragraph(last_small))


def test_a_paragraph_put_into_the_list_in_place_is_found_and_the_one_it_replaced_is_not():
    """The paragraphs are a list anyone may change; the places kept for finding them must never go stale."""
    model = TextModel(paragraphs_of(3))
    model.paragraph("b2")
    model.paragraphs[1] = Paragraph("b9", "body", "new")
    model.paragraphs.insert(0, Paragraph("b8", "body", "first"))

    assert model.paragraph("b9").text == "new"
    assert model.index_of("b3") == 3
    assert not model.has_thing("b2")


def paragraphs_of(count: int) -> list[Paragraph]:
    return [Paragraph(f"b{n}", "body", "x") for n in range(1, count + 1)]


def test_of_two_paragraphs_with_one_id_the_first_is_found_however_often_it_is_looked_up():
    """A damaged file can give two paragraphs one id; finding one must not depend on what was looked up before."""
    model = TextModel(
        [Paragraph("b1", "body", "first"), Paragraph("b2", "body", "x"), Paragraph("b1", "body", "again")]
    )
    model.paragraphs.insert(0, Paragraph("b0", "body", "new"))  # (the places kept are out of date)

    assert [model.paragraph("b1").text, model.paragraph("b2").text, model.paragraph("b1").text] == [
        "first",
        "x",
        "first",
    ]
