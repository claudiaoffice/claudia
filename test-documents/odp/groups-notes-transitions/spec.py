"""A group, a line, speaker notes with words, a slide transition and an animation sit on the slide whose text box
an edit rewrites. The group of two rectangles comes in as a group (D1755); none of the others is in the model (the
import says so), all of them are in the file afterwards: the slide's markup is the original's byte for byte except the
one paragraph that was edited (D412)."""

from __future__ import annotations

from claudia_creates import SlideModel
from claudia_opc_io import read_parts
from claudia_test_documents.case import Case


def import_checks(model: SlideModel) -> None:
    assert [(o.body.kind, words(o), o.body.shape) for o in model.painting_order("s1")] == [
        ("text", "Quarterly plan", None),
        ("group", None, None),
        ("shape", "Goal", "circle"),
    ]
    (group,) = (o for o in model.painting_order("s1") if o.body.kind == "group")
    assert [o.body.shape for o in model.painting_order(group.id)] == ["rectangle", "rectangle"]


def words(obj) -> str | None:  # noqa: ANN001
    return obj.body.paragraph.text if obj.body.paragraph is not None else None


def modify(model: SlideModel) -> SlideModel:
    title = model.get("o1")
    words = title.body.paragraph.with_text("Quarterly plan (draft)", ()).written_by("ana")
    model.replace_object(title.with_body(paragraph=words))
    return model


def after_checks(model: SlideModel) -> None:
    assert [words(o) for o in model.painting_order("s1")] == ["Quarterly plan (draft)", None, "Goal"]


def everything_else_is_untouched(original: bytes, edited: bytes) -> None:
    before = read_parts(original)["content.xml"].decode()
    after = read_parts(edited)["content.xml"].decode()
    assert after == before.replace("Quarterly plan<", "Quarterly plan (draft)<")
    for kept in ("<draw:g>", "<draw:line", "<anim:par", "Mention the budget first.", "presentation:transition-type"):
        assert kept in after


CASE = Case(
    import_checks=import_checks,
    modify=modify,
    after_checks=after_checks,
    preserve_parts=["styles.xml", "META-INF/manifest.xml"],
    preserve_elements=everything_else_is_untouched,
)
