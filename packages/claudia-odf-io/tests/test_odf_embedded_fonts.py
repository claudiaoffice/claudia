"""The font files an OpenDocument package carries (E3.13 slice j): parts a font face refers to with
``svg:font-face-uri``, listed in the manifest, the way LibreOffice embeds fonts; read, and written back. Packages are
built here; the font bytes are opaque to this layer."""

import pytest

import claudia_odf_io.fonts as fonts_module
from claudia_odf_io import NS, new_package, odf_fonts, problems, with_odf_fonts
from claudia_opc_io import EmbeddedFont, read_parts, write_parts

DECLS = " ".join(f'xmlns:{p}="{u}"' for p, u in NS.items() if p != "xml")
LOEXT = 'xmlns:loext="urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0"'
REGULAR, BOLD = b"\x00\x01\x00\x00 regular font " * 4, b"\x00\x01\x00\x00 bold font " * 4
CONTENT = f'<office:document-content {DECLS} office:version="1.3"><office:body><office:text/></office:body>'


def uri(path: str, extra: str = "") -> str:
    return f'<svg:font-face-uri xlink:href="{path}" xlink:type="simple" {extra}/>'


def face(family: str, *uris: str, extra: str = "") -> str:
    return (
        f'<style:font-face style:name="{family}" svg:font-family="\'{family}\'" {extra}>'
        f"<svg:font-face-src>{''.join(uris)}</svg:font-face-src></style:font-face>"
    )


def package(styles_faces: str = "", content_faces: str = "", fonts: dict | None = None, decls: bool = True) -> bytes:
    declarations = f"<office:font-face-decls>{styles_faces}</office:font-face-decls>" if decls else ""
    styles = f'<office:document-styles {DECLS} {LOEXT} office:version="1.3">{declarations}<office:styles/>'
    content = CONTENT.replace(
        "<office:body>", f"<office:font-face-decls>{content_faces}</office:font-face-decls><office:body>"
    )
    listed = {name: (data, "application/x-font-ttf") for name, data in (fonts or {}).items()}
    return new_package(
        "text",
        f"{content}</office:document-content>".encode(),
        f"{styles}</office:document-styles>".encode(),
        extra=listed,
    )


def test_the_fonts_a_package_carries_are_read_with_the_weight_and_slant_it_says():
    data = package(
        face("Source Serif 4", uri("Fonts/Serif-R.ttf"), uri("./Fonts/Serif-B.ttf", 'loext:font-weight="bold"')),
        face("Inter", uri("Fonts/Inter-I.ttf"), extra='svg:font-weight="300" svg:font-style="italic"'),
        {"Fonts/Serif-R.ttf": REGULAR, "Fonts/Serif-B.ttf": BOLD, "Fonts/Inter-I.ttf": REGULAR},
    )
    assert odf_fonts(data) == (
        EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR),
        EmbeddedFont("Source Serif 4", "Bold", 700, False, BOLD),
        EmbeddedFont("Inter", "Italic", 300, True, REGULAR),
    )


def test_a_part_named_in_both_xml_parts_is_read_once_and_one_the_manifest_does_not_list_not_at_all():
    parts = read_parts(
        package(
            face("Serif", uri("Fonts/Serif.ttf")),
            face("Serif", uri("Fonts/Serif.ttf")) + face("Hidden", uri("Fonts/Hidden.ttf")),
            {"Fonts/Serif.ttf": REGULAR},
        )
    )
    parts["Fonts/Hidden.ttf"] = BOLD  # in the zip, not in the manifest
    assert [f.family for f in odf_fonts(write_parts(parts))] == ["Serif"]


def test_references_that_lead_nowhere_are_left_out():
    data = package(face("Web", uri("https://example.org/font.ttf")) + face("Gone", uri("Fonts/Gone.ttf")))
    assert odf_fonts(data) == ()
    parts = read_parts(data)
    del parts["META-INF/manifest.xml"]
    assert odf_fonts(write_parts(parts)) == ()


def test_a_file_from_anybody_cannot_make_the_reader_hold_more_than_its_limit(monkeypatch):
    monkeypatch.setattr(fonts_module, "MAX_EMBEDDED_FONTS", 1)
    data = package(
        face("A", uri("Fonts/A.ttf"), uri("Fonts/B.ttf")), fonts={"Fonts/A.ttf": REGULAR, "Fonts/B.ttf": BOLD}
    )
    assert len(odf_fonts(data)) == 1


@pytest.mark.parametrize("decls", [True, False])
def test_written_fonts_read_back_and_make_a_sound_package(decls):
    fonts = [
        EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR),
        EmbeddedFont("Source Serif 4", "Bold", 700, False, BOLD),
    ]
    written = with_odf_fonts(package(decls=decls), fonts)
    assert [(f.family, f.data) for f in odf_fonts(written)] == [(f.family, f.data) for f in fonts]
    assert problems(written) == []
    assert with_odf_fonts(package(decls=decls), fonts) == written, "the same fonts, the same bytes"


def test_an_opentype_font_with_postscript_outlines_is_written_as_one():
    written = with_odf_fonts(package(), [EmbeddedFont("Cff", "Regular", 400, False, b"OTTO cff font " * 4)])
    assert any(name.endswith(".otf") for name in read_parts(written))
    assert b'svg:string="opentype"' in read_parts(written)["styles.xml"]


def test_a_new_face_does_not_take_the_name_of_one_the_file_has():
    data = package(face("Serif", uri("https://example.org/serif.ttf")))
    written = with_odf_fonts(data, [EmbeddedFont("Serif", "Regular", 400, False, REGULAR)])
    assert b'style:name="Serif 2"' in read_parts(written)["styles.xml"]
    assert [f.family for f in odf_fonts(written)] == ["Serif"]


def test_a_family_the_file_carries_already_is_left_as_it_is():
    data = package(face("Serif", uri("Fonts/Serif.ttf")), fonts={"Fonts/Serif.ttf": REGULAR})
    assert with_odf_fonts(data, [EmbeddedFont("serif", "Bold", 700, False, BOLD)]) == data
    assert with_odf_fonts(data, []) == data


def test_a_package_with_its_styles_alone_is_read_too():
    parts = read_parts(package(face("Serif", uri("Fonts/Serif.ttf")), fonts={"Fonts/Serif.ttf": REGULAR}))
    del parts["content.xml"]
    assert [f.family for f in odf_fonts(write_parts(parts))] == ["Serif"]


def test_a_package_without_styles_is_given_no_fonts():
    parts = read_parts(package())
    del parts["styles.xml"]
    data = write_parts(parts)
    assert with_odf_fonts(data, [EmbeddedFont("Serif", "Regular", 400, False, REGULAR)]) == data
