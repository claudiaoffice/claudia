"""Groups go through the office files as groups (E10.34, D1755): a pptx ``p:grpSp`` and an odp ``draw:g`` are read as
a group with its members, nested as in the file, and written back as one; and an edited import has its groups and the
order of its objects patched onto the original file.

Bound to the office-file scenarios of specs/creates/groups.feature."""

from __future__ import annotations

import re
from io import BytesIO

import pytest
from claudia_creates_io import (
    apply_edits_to_odp,
    apply_edits_to_pptx,
    odp_export_losses,
    odp_import_losses,
    odp_to_slides,
    pptx_export_losses,
    pptx_import_losses,
    pptx_to_slides,
    slides_to_odp,
    slides_to_pptx,
)
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu
from test_odp import TABLE, an_odp, custom, ellipse, page, pages_of, textbox

from claudia_core import GroupAnchor, MoveObject, ObjectBody, VisualObject, paragraph_for
from claudia_creates import SlideAnchor, SlideModel
from claudia_odf_io import NS, problems
from claudia_opc_io import read_parts, write_parts

PNS = "http://schemas.openxmlformats.org/presentationml/2006/main"
ANS = "http://schemas.openxmlformats.org/drawingml/2006/main"
EMU_PER_UNIT = 7620  # a 12 192 000 EMU wide slide shows 1600 units


class Context:
    """Just enough of a document for a command to run on a bare model."""

    def __init__(self, model: SlideModel) -> None:
        self.model = model

    def emit(self, event: object) -> None:
        pass


def a_box(model: SlideModel, name: str, x: int, y: int, w: int, h: int) -> None:
    words = paragraph_for(name.lower(), "body-text", name, "ana")
    body = ObjectBody(name.lower(), "text", w, h, "plain-box", words, name=name)
    model.insert_object(VisualObject(body, SlideAnchor("s1", x, y)))


def run(model: SlideModel, command) -> None:  # noqa: ANN001
    command.apply(Context(model))


def head_body_and_arm() -> SlideModel:
    """ "Head" and "Body" are a group "Group 1", and "Group 1" and "Arm" are a group "Group 2" turned by 20°."""
    model = SlideModel.empty()
    a_box(model, "Head", 500, 200, 200, 100)
    a_box(model, "Body", 450, 320, 300, 250)
    a_box(model, "Arm", 780, 350, 100, 200)
    run(model, model.group_command(["head", "body"], "g1", "Group 1"))
    run(model, model.group_command(["g1", "arm"], "g2", "Group 2"))
    run(model, model.turn_command("g2", 20))
    return model


def tree(model: SlideModel, holder: str = "s1") -> list:
    """What lies on ``holder`` front first, by name, each group as its name and what it holds."""
    return [
        (o.body.name, tree(model, o.id)) if o.body.kind == "group" else o.body.name for o in model.objects_on(holder)
    ]


def places(model: SlideModel) -> dict[str, tuple[int, int, int, int, int]]:
    """Where every object that is not a group lies on the slide, and how it is turned, by name."""
    return {o.body.name: (o.anchor.x, o.anchor.y, o.body.w, o.body.h, o.body.rotation) for o in model.drawn_on("s1")}


def near(found: dict, expected: dict, slack: int = 1) -> bool:
    return found.keys() == expected.keys() and all(
        all(abs(a - b) <= slack for a, b in zip(found[k], expected[k], strict=True)) for k in found
    )


def group_named(model: SlideModel, name: str):  # noqa: ANN201
    return next(o for o in model.objects.values() if o.body.name == name)


# -- pptx: a deck of claudia's own -----------------------------------------------------------------------------------
def test_groups_go_through_pptx_as_groups():
    model = head_body_and_arm()
    back = pptx_to_slides(slides_to_pptx(model))
    assert tree(back) == [("Group 2", ["Arm", ("Group 1", ["Body", "Head"])])]  # front first, as they were put
    assert group_named(back, "Group 2").body.rotation == 20
    assert near(places(back), places(model))


def test_a_pptx_group_is_one_group_shape_holding_its_members():
    slide = _slide_xml(slides_to_pptx(head_body_and_arm()))
    outer = slide.findall(f".//{{{PNS}}}spTree/{{{PNS}}}grpSp")
    assert len(outer) == 1
    inner = outer[0].findall(f"{{{PNS}}}grpSp")
    assert len(inner) == 1 and len(inner[0].findall(f"{{{PNS}}}sp")) == 2
    assert outer[0].find(f"{{{PNS}}}grpSpPr/{{{ANS}}}xfrm").get("rot") == str(20 * 60_000)


# -- pptx: a deck of PowerPoint's -------------------------------------------------------------------------------------
def _deck() -> tuple[Presentation, object]:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12_192_000), Emu(6_858_000)
    return prs, prs.slides.add_slide(prs.slide_layouts[6])


def _saved(prs: Presentation) -> bytes:
    out = BytesIO()
    prs.save(out)
    return out.getvalue()


def _units(*values: int) -> list[int]:
    return [round(v * EMU_PER_UNIT) for v in values]


def powerpoint_group_of_a_circle_and_a_triangle() -> bytes:
    prs, slide = _deck()
    group = slide.shapes.add_group_shape()
    group.name = "Group 3"
    circle = group.shapes.add_shape(MSO_SHAPE.OVAL, *map(Emu, _units(200, 100, 300, 300)))
    circle.name = "Circle"
    triangle = group.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, *map(Emu, _units(600, 200, 200, 200)))
    triangle.name = "Triangle"
    return _saved(prs)


def test_a_group_from_powerpoint_comes_in_as_a_group():
    data = powerpoint_group_of_a_circle_and_a_triangle()
    model = pptx_to_slides(data)
    assert tree(model) == [("Group 3", ["Triangle", "Circle"])]
    assert places(model) == {"Circle": (200, 100, 300, 300, 0), "Triangle": (600, 200, 200, 200, 0)}
    assert [loss.kind for loss in pptx_import_losses(data)] == []


def test_a_group_powerpoint_has_resized_shows_its_members_resized():
    """PowerPoint keeps the members of a resized group as they were and says how its frame maps onto theirs."""
    data = powerpoint_group_of_a_circle_and_a_triangle()
    parts = _parts(data)
    slide = etree.fromstring(parts["ppt/slides/slide1.xml"])
    frame = slide.find(f".//{{{PNS}}}grpSp/{{{PNS}}}grpSpPr/{{{ANS}}}xfrm")
    ext = frame.find(f"{{{ANS}}}ext")
    ext.set("cx", str(int(ext.get("cx")) // 2))
    ext.set("cy", str(int(ext.get("cy")) // 2))
    parts["ppt/slides/slide1.xml"] = etree.tostring(slide, xml_declaration=True, encoding="UTF-8", standalone=True)
    model = pptx_to_slides(_zipped(parts))
    assert places(model) == {"Circle": (200, 100, 150, 150, 0), "Triangle": (400, 150, 100, 100, 0)}


def test_a_group_holding_what_the_model_cannot_show_stays_whole_in_the_file():
    prs, slide = _deck()
    group = slide.shapes.add_group_shape()
    group.shapes.add_shape(MSO_SHAPE.OVAL, *map(Emu, _units(200, 100, 300, 300)))
    chart = CategoryChartData()
    chart.categories = ["a", "b"]
    chart.add_series("s", (1, 2))
    group.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, *map(Emu, _units(600, 100, 400, 300)), chart)
    data = _saved(prs)
    assert tree(pptx_to_slides(data)) == []
    assert [loss.kind for loss in pptx_import_losses(data)] == ["group"]


def test_the_words_of_a_member_come_in():
    model = pptx_to_slides(slides_to_pptx(head_body_and_arm()))
    assert model.objects[group_named(model, "Head").id].body.paragraph.text == "Head"
    member = group_named(model, "Head")
    assert isinstance(member.anchor, GroupAnchor)


# -- pptx: an edited import is patched onto its file -----------------------------------------------------------------
def powerpoint_circle_table_triangle(*, grouped: bool = False) -> bytes:
    """A circle, a table and a triangle in front of one another; with ``grouped`` the circle and the triangle are a
    group (in front of the table)."""
    prs, slide = _deck()
    table = slide.shapes.add_table(2, 2, *map(Emu, _units(900, 500, 400, 200)))
    table.name = "Table"
    group = slide.shapes.add_group_shape() if grouped else None
    if group is not None:
        group.name = "Group 1"
    shapes = group.shapes if group is not None else slide.shapes
    circle = shapes.add_shape(MSO_SHAPE.OVAL, *map(Emu, _units(200, 100, 300, 300)))
    circle.name = "Circle"
    if not grouped:
        slide.shapes._spTree.append(table._element)  # noqa: SLF001 (the table between the two)
    triangle = shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, *map(Emu, _units(600, 200, 200, 200)))
    triangle.name = "Triangle"
    return _saved(prs)


def edited(data: bytes, edit) -> tuple[bytes, SlideModel]:  # noqa: ANN001
    """``data`` with ``edit`` made to its import and patched onto it, and the model the edit made."""
    baseline, current = pptx_to_slides(data), pptx_to_slides(data)
    edit(current)
    return apply_edits_to_pptx(data, baseline, current), current


def by_name(model: SlideModel, name: str) -> str:
    return group_named(model, name).id


def shapes_on(data: bytes) -> list[str]:
    """What the slide's shape tree holds, back to front, by name, a group as its name and what it holds."""

    def named(element: etree._Element) -> object:
        name = element.find(f".//{{{PNS}}}cNvPr").get("name")
        if element.tag == f"{{{PNS}}}grpSp":
            return (name, [named(child) for child in element if child.tag in SHAPES])
        return name

    tree_ = _slide_xml(data).find(f".//{{{PNS}}}spTree")
    return [named(child) for child in tree_ if child.tag in SHAPES]


SHAPES = {f"{{{PNS}}}{tag}" for tag in ("sp", "grpSp", "pic", "graphicFrame", "cxnSp")}


def test_reordering_the_objects_is_patched_onto_the_file():
    """What the model does not show keeps lying in front of the shape it lay in front of."""
    data = powerpoint_circle_table_triangle()
    patched, current = edited(data, lambda m: m.restack_object(by_name(m, "Circle"), 0))
    assert shapes_on(patched) == ["Triangle", "Circle", "Table"]
    assert tree(pptx_to_slides(patched)) == tree(current) == ["Circle", "Triangle"]


def test_grouping_is_patched_onto_the_file():
    data = powerpoint_circle_table_triangle()

    def group(model: SlideModel) -> None:
        run(model, model.group_command([by_name(model, "Circle"), by_name(model, "Triangle")], "g1", "Group 1"))

    patched, current = edited(data, group)
    assert shapes_on(patched) == [("Group 1", ["Circle", "Triangle"]), "Table"]
    back = pptx_to_slides(patched)
    assert tree(back) == [("Group 1", ["Triangle", "Circle"])]
    assert places(back) == places(current)


def test_ungrouping_is_patched_onto_the_file():
    data = powerpoint_circle_table_triangle(grouped=True)
    patched, current = edited(data, lambda m: run(m, m.ungroup_command(by_name(m, "Group 1"))))
    assert shapes_on(patched) == ["Table", "Circle", "Triangle"]
    assert places(pptx_to_slides(patched)) == places(current)


def test_moving_a_group_and_a_member_in_it_is_patched_onto_the_file():
    data = powerpoint_circle_table_triangle(grouped=True)

    def move(model: SlideModel) -> None:
        group = by_name(model, "Group 1")
        run(model, MoveObject(group, SlideAnchor("s1", 300, 250).to_data()))
        run(model, model.member_command(by_name(model, "Triangle"), 500, 0))

    patched, current = edited(data, move)
    back = pptx_to_slides(patched)
    assert places(back) == places(current)
    assert places(current)["Circle"] == (300, 250, 300, 300, 0)
    assert shapes_on(patched) == ["Table", ("Group 1", ["Circle", "Triangle"])]


def test_turning_a_group_is_patched_onto_the_file():
    data = powerpoint_circle_table_triangle(grouped=True)
    patched, current = edited(data, lambda m: run(m, m.turn_command(by_name(m, "Group 1"), 30)))
    back = pptx_to_slides(patched)
    assert group_named(back, "Group 1").body.rotation == 30
    assert near(places(back), places(current))


def test_the_words_of_a_member_changed_are_patched_onto_the_file():
    data = slides_to_pptx(head_body_and_arm())

    def say(model: SlideModel) -> None:
        head = group_named(model, "Head")
        words = paragraph_for(head.id, head.body.paragraph.style, "Hat", "ana")
        model.replace_object(head.with_body(paragraph=words))

    patched, _ = edited(data, say)
    assert pptx_to_slides(patched).objects[by_name(pptx_to_slides(patched), "Head")].body.paragraph.text == "Hat"


# -- odp: a deck of claudia's own -------------------------------------------------------------------------------------
def test_groups_go_through_odp_as_groups_and_a_turned_group_comes_back_upright():
    """An odp group has no turn of its own (``draw:g``): a turned group's members carry it (D1755)."""
    model = head_body_and_arm()
    back = odp_to_slides(slides_to_odp(model))
    assert tree(back) == [("Group 2", ["Arm", ("Group 1", ["Body", "Head"])])]
    assert group_named(back, "Group 2").body.rotation == 0
    assert near(places(back), places(model))


def test_a_turned_group_is_reported_when_written_as_odp():
    model = head_body_and_arm()
    assert ("group-turn", 1) in {(loss.kind, loss.count) for loss in odp_export_losses(model)}
    assert "group-turn" not in {loss.kind for loss in pptx_export_losses(model)}


def test_an_odp_group_is_one_draw_g_holding_its_members():
    page_ = pages_of(slides_to_odp(head_body_and_arm()))[0]
    (outer,) = page_.findall("draw:g", NS)
    assert outer.get(f"{{{NS['draw']}}}name") == "Group 2"
    assert [child.get(f"{{{NS['draw']}}}name") for child in outer] == ["Group 1", "Arm"]
    assert problems(slides_to_odp(head_body_and_arm())) == []


# -- odp: a deck of LibreOffice's ------------------------------------------------------------------------------------
def libreoffice_group(inner: str, name: str = "Group 3") -> str:
    return f'<draw:g draw:name="{name}">{inner}</draw:g>'


CIRCLE = ellipse(x="3.5cm", y="1.75cm", w="5.25cm", h="5.25cm")  # 200, 100, 300, 300 units
TRIANGLE = custom("isosceles-triangle", x="10.5cm", y="3.5cm", w="3.5cm", h="3.5cm")  # 600, 200, 200, 200


def test_a_group_from_libreoffice_comes_in_as_a_group():
    data = an_odp(page(libreoffice_group(CIRCLE + TRIANGLE)))
    model = odp_to_slides(data)
    assert [o.body.kind for o in model.objects_on("s1")] == ["group"]
    (group,) = model.objects_on("s1")
    assert [o.body.shape for o in model.objects_on(group.id)] == ["triangle", "circle"]
    assert {o.body.shape: (o.anchor.x, o.anchor.y, o.body.w, o.body.h) for o in model.drawn_on("s1")} == {
        "circle": (200, 100, 300, 300),
        "triangle": (600, 200, 200, 200),
    }
    assert "group" not in {loss.kind for loss in odp_import_losses(data)}


def test_groups_in_groups_from_libreoffice_come_in_nested():
    data = an_odp(page(libreoffice_group(libreoffice_group(CIRCLE + TRIANGLE, "Inner") + textbox(), "Outer")))
    model = odp_to_slides(data)
    assert tree(model) == [("Outer", ["", ("Inner", ["", ""])])]


def test_an_odp_group_holding_what_the_model_cannot_show_stays_whole_in_the_file():
    data = an_odp(page(libreoffice_group(CIRCLE + custom("star5"))))
    assert odp_to_slides(data).objects == {}
    assert [loss.kind for loss in odp_import_losses(data)] == ["group"]


# -- odp: an edited import is patched onto its file ------------------------------------------------------------------
ODP_SHAPES = {f"{{{NS['draw']}}}{tag}": tag for tag in ("ellipse", "custom-shape", "frame", "g")}


def odp_shapes_on(data: bytes) -> list:
    """What the first page holds, back to front, by tag, a group as ``("g", [...])``."""

    def named(element: etree._Element) -> object:
        tag = ODP_SHAPES[element.tag]
        return (tag, [named(child) for child in element if child.tag in ODP_SHAPES]) if tag == "g" else tag

    return [named(child) for child in pages_of(data)[0] if child.tag in ODP_SHAPES]


def odp_edited(data: bytes, change) -> tuple[bytes, SlideModel]:  # noqa: ANN001
    baseline, current = odp_to_slides(data), odp_to_slides(data)
    change(current)
    return apply_edits_to_odp(data, baseline, current), current


def shape_id(model: SlideModel, shape: str) -> str:
    return next(o.id for o in model.objects.values() if o.body.shape == shape)


SECOND_PAGE = page(textbox(), "page2")


def test_reordering_is_patched_onto_an_odp():
    data = an_odp(page(CIRCLE + TABLE + TRIANGLE) + SECOND_PAGE)
    patched, current = odp_edited(data, lambda m: m.restack_object(shape_id(m, "circle"), 0))
    assert odp_shapes_on(patched) == ["custom-shape", "ellipse", "frame"]  # the table keeps lying over the circle
    back = odp_to_slides(patched)
    assert [o.body.shape for o in back.objects_on("s1")] == ["circle", "triangle"]
    assert problems(patched) == []
    assert _page_bytes(patched, 1) == _page_bytes(data, 1)


def test_grouping_is_patched_onto_an_odp():
    data = an_odp(page(CIRCLE + TABLE + TRIANGLE))

    def group(model: SlideModel) -> None:
        run(model, model.group_command([shape_id(model, "circle"), shape_id(model, "triangle")], "g1", "Group 1"))

    patched, current = odp_edited(data, group)
    assert odp_shapes_on(patched) == [("g", ["ellipse", "custom-shape"]), "frame"]
    back = odp_to_slides(patched)
    assert tree(back) == [("Group 1", ["", ""])]
    assert places(back) == places(current)
    assert problems(patched) == []


def test_ungrouping_is_patched_onto_an_odp():
    data = an_odp(page(TABLE + libreoffice_group(CIRCLE + TRIANGLE)))

    def ungroup(model: SlideModel) -> None:
        (group,) = (o for o in model.objects_on("s1") if o.body.kind == "group")
        run(model, model.ungroup_command(group.id))

    patched, current = odp_edited(data, ungroup)
    assert odp_shapes_on(patched) == ["frame", "ellipse", "custom-shape"]
    assert places(odp_to_slides(patched)) == places(current)


def test_moving_a_group_is_patched_onto_an_odp_as_its_members_moved():
    data = an_odp(page(libreoffice_group(CIRCLE + TRIANGLE)))

    def move_group(model: SlideModel) -> None:
        (group,) = model.objects_on("s1")
        run(model, MoveObject(group.id, SlideAnchor("s1", 300, 250).to_data()))

    patched, current = odp_edited(data, move_group)
    assert near(places(odp_to_slides(patched)), places(current))
    assert odp_shapes_on(patched) == [("g", ["ellipse", "custom-shape"])]


def test_renaming_a_group_is_patched_onto_an_odp():
    data = an_odp(page(libreoffice_group(CIRCLE + TRIANGLE)))

    def rename(model: SlideModel) -> None:
        (group,) = model.objects_on("s1")
        model.set_thing_name(group.id, "Face")

    patched, _ = odp_edited(data, rename)
    assert pages_of(patched)[0].find("draw:g", NS).get(f"{{{NS['draw']}}}name") == "Face"


def _page_bytes(data: bytes, index: int) -> bytes:
    raw = read_parts(data)["content.xml"]
    starts = [m.start() for m in re.finditer(rb"<draw:page[ >]", raw)]
    end = starts[index + 1] if index + 1 < len(starts) else raw.index(b"</office:presentation>")
    return raw[starts[index] : end]


# -- what the model does not show survives an edit written onto the file ----------------------------------------------
def powerpoint_with_a_star_alone_and_in_a_group() -> bytes:
    """A star, a group of a circle and a star, a circle and a triangle, back to front: the stars and their group are
    nothing the model shows."""
    prs, slide = _deck()
    star = slide.shapes.add_shape(MSO_SHAPE.STAR_5_POINT, *map(Emu, _units(50, 50, 150, 150)))
    star.name = "Star"
    group = slide.shapes.add_group_shape()
    group.name = "Starry"
    group.shapes.add_shape(MSO_SHAPE.OVAL, *map(Emu, _units(250, 50, 150, 150)))
    group.shapes.add_shape(MSO_SHAPE.STAR_5_POINT, *map(Emu, _units(450, 50, 150, 150)))
    circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, *map(Emu, _units(200, 400, 300, 300)))
    circle.name = "Circle"
    triangle = slide.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, *map(Emu, _units(600, 400, 200, 200)))
    triangle.name = "Triangle"
    return _saved(prs)


def _pptx_kept(data: bytes) -> dict[str, bytes]:
    """The star and the group of the file as they are written, by name."""
    tree_ = _slide_xml(data).find(f".//{{{PNS}}}spTree")
    return {
        child.find(f".//{{{PNS}}}cNvPr").get("name"): etree.tostring(child)
        for child in tree_
        if child.tag in SHAPES and child.find(f".//{{{PNS}}}cNvPr").get("name") in ("Star", "Starry")
    }


def _move_triangle(model: SlideModel) -> None:
    run(model, MoveObject(by_name(model, "Triangle"), SlideAnchor("s1", 900, 450).to_data()))


def _group_circle_and_triangle(model: SlideModel) -> None:
    run(model, model.group_command([by_name(model, "Circle"), by_name(model, "Triangle")], "g1", "Group 1"))


@pytest.mark.parametrize("edit", [_move_triangle, _group_circle_and_triangle])
def test_a_shape_and_a_group_the_model_does_not_show_survive_an_edit_of_a_pptx(edit):  # noqa: ANN001
    data = powerpoint_with_a_star_alone_and_in_a_group()
    assert tree(pptx_to_slides(data)) == ["Triangle", "Circle"], "the premise: the stars and their group are not read"
    patched, _ = edited(data, edit)
    assert _pptx_kept(patched) == _pptx_kept(data)
    assert [n if isinstance(n, str) else n[0] for n in shapes_on(patched)][:2] == ["Star", "Starry"], "still behind"


ODP_STAR = custom("star5", x="1cm", y="1cm", w="2.625cm", h="2.625cm")
ODP_STARRY = libreoffice_group(
    ellipse(x="4.5cm", y="1cm", w="2.625cm", h="2.625cm") + custom("star5", x="8cm", y="1cm", w="2.625cm", h="2.625cm"),
    "Starry",
)


def _odp_move_triangle(model: SlideModel) -> None:
    run(model, MoveObject(shape_id(model, "triangle"), SlideAnchor("s1", 900, 450).to_data()))


def _odp_group_circle_and_triangle(model: SlideModel) -> None:
    run(model, model.group_command([shape_id(model, "circle"), shape_id(model, "triangle")], "g1", "Group 1"))


@pytest.mark.parametrize("edit", [_odp_move_triangle, _odp_group_circle_and_triangle])
def test_a_shape_and_a_group_the_model_does_not_show_survive_an_edit_of_an_odp(edit):  # noqa: ANN001
    data = an_odp(page(ODP_STAR + ODP_STARRY + CIRCLE + TRIANGLE))
    assert [o.body.shape for o in odp_to_slides(data).objects_on("s1")] == ["triangle", "circle"], "the premise"
    patched, _ = odp_edited(data, edit)
    after = read_parts(patched)["content.xml"].decode()
    assert ODP_STAR in after and ODP_STARRY in after, "both as the file wrote them"
    assert after.index(ODP_STAR) < after.index(ODP_STARRY) < after.index(CIRCLE), "still behind the circle"
    assert problems(patched) == []


# -- helpers ----------------------------------------------------------------------------------------------------------
def _parts(data: bytes) -> dict[str, bytes]:
    return read_parts(data)


def _zipped(parts: dict[str, bytes]) -> bytes:
    return write_parts(parts)


def _slide_xml(data: bytes, number: int = 1) -> etree._Element:
    return etree.fromstring(_parts(data)[f"ppt/slides/slide{number}.xml"])
