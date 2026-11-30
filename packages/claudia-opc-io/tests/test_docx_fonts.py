"""The font files a Word file carries (E3.13 slice j): read from word/fonts/*.odttf, de-obfuscated with the w:fontKey
of the font table (ECMA-376 Part 1, 17.8.1), and written back in the same way. Packages are built here by hand; the
font bytes are opaque to this layer."""

import pytest

import claudia_opc_io.fonts as fonts_module
from claudia_opc_io import EmbeddedFont, docx_fonts, read_parts, with_docx_fonts, write_parts

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
FONT = f"{R}/font"
GUID = "{6C9A3F1E-2B4D-4E8A-9F70-1D2C3B4A5968}"
REGULAR, BOLD = b"regular font file " * 4, b"bold font file " * 4


def obfuscated(data: bytes, guid: str) -> bytes:
    """ECMA-376 Part 1, 17.8.1: the first 32 bytes XORed with the GUID's bytes, read from its last hex digits."""
    digits = guid.strip("{}").replace("-", "")
    key = [int(digits[i : i + 2], 16) for i in range(30, -1, -2)]
    return bytes(b ^ key[i % 16] for i, b in enumerate(data[:32])) + data[32:]


def rels(*relationships: tuple[str, str, str], external: bool = False) -> bytes:
    mode = ' TargetMode="External"' if external else ""
    items = "".join(f'<Relationship Id="{i}" Type="{t}" Target="{target}"{mode}/>' for i, t, target in relationships)
    return f'<Relationships xmlns="{RELS}">{items}</Relationships>'.encode()


def package(fonts_xml: str = "", font_rels: bytes | None = None, extra: dict | None = None, table: bool = True):
    parts = {
        "[Content_Types].xml": b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        b'<Default Extension="xml" ContentType="application/xml"/></Types>',
        "_rels/.rels": rels(("rId1", f"{R}/officeDocument", "word/document.xml")),
        "word/document.xml": f'<w:document xmlns:w="{W}"/>'.encode(),
    }
    if table:
        parts["word/_rels/document.xml.rels"] = rels(("rId1", f"{R}/fontTable", "fontTable.xml"))
        parts["word/fontTable.xml"] = f'<w:fonts xmlns:w="{W}" xmlns:r="{R}">{fonts_xml}</w:fonts>'.encode()
    if font_rels is not None:
        parts["word/_rels/fontTable.xml.rels"] = font_rels
    return write_parts(parts | (extra or {}))


def word_file_carrying_serif() -> bytes:
    """Source Serif 4 in Regular and Bold, as Word writes them."""
    return package(
        f'<w:font w:name="Source Serif 4"><w:embedRegular r:id="rId1" w:fontKey="{GUID}"/>'
        f'<w:embedBold r:id="rId2" w:fontKey="{GUID}"/></w:font>',
        rels(("rId1", FONT, "fonts/font1.odttf"), ("rId2", FONT, "/word/fonts/font2.odttf")),
        {"word/fonts/font1.odttf": obfuscated(REGULAR, GUID), "word/fonts/font2.odttf": obfuscated(BOLD, GUID)},
    )


def test_a_font_word_embedded_only_the_used_letters_of_says_so():
    data = package(
        f'<w:font w:name="Source Serif 4"><w:embedRegular r:id="rId1" w:fontKey="{GUID}" w:subsetted="1"/></w:font>',
        rels(("rId1", FONT, "fonts/font1.odttf")),
        {"word/fonts/font1.odttf": obfuscated(REGULAR, GUID)},
    )
    assert docx_fonts(data) == (EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR, subsetted=True),)


def test_the_fonts_a_word_file_carries_are_read_and_de_obfuscated():
    assert docx_fonts(word_file_carrying_serif()) == (
        EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR),
        EmbeddedFont("Source Serif 4", "Bold", 700, False, BOLD),
    )


def test_a_part_without_a_usable_key_is_given_as_it_is_stored():
    data = package(
        '<w:font w:name="Odd"><w:embedItalic r:id="rId1" w:fontKey="not a guid"/></w:font>',
        rels(("rId1", FONT, "fonts/font1.odttf")),
        {"word/fonts/font1.odttf": REGULAR},
    )
    assert docx_fonts(data) == (EmbeddedFont("Odd", "Italic", 400, True, REGULAR),)


def test_references_that_lead_nowhere_are_left_out():
    data = package(
        '<w:font><w:embedRegular r:id="rId1"/></w:font>'  # no name
        '<w:font w:name="Gone"><w:embedRegular r:id="rId9"/></w:font>'  # no such relationship
        '<w:font w:name="Elsewhere"><w:embedRegular r:id="rId2"/></w:font>',  # external
        rels(("rId1", FONT, "fonts/font1.odttf")),
        {"word/fonts/font1.odttf": REGULAR},
    )
    assert docx_fonts(data) == ()
    outside = package(
        '<w:font w:name="Elsewhere"><w:embedRegular r:id="rId1"/></w:font>',
        rels(("rId1", FONT, "http://example.org/font.odttf"), external=True),
    )
    assert docx_fonts(outside) == ()


def test_a_word_file_without_a_font_table_carries_none_and_is_given_none():
    data = package(table=False)
    assert docx_fonts(data) == ()
    assert with_docx_fonts(data, [EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR)]) == data


def test_a_file_from_anybody_cannot_make_the_reader_hold_more_than_its_limit(monkeypatch):
    monkeypatch.setattr(fonts_module, "MAX_EMBEDDED_FONTS", 1)
    assert len(docx_fonts(word_file_carrying_serif())) == 1


def test_written_fonts_read_back_as_they_were_given():
    fonts = [
        EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR),
        EmbeddedFont("Source Serif 4", "Bold Italic", 700, True, BOLD),
    ]
    written = with_docx_fonts(package('<w:font w:name="Arial"/>'), fonts)
    assert docx_fonts(written) == tuple(fonts)
    parts = read_parts(written)
    assert parts["word/fonts/font1.odttf"] != REGULAR, "stored obfuscated"
    assert parts["[Content_Types].xml"].count(b'Extension="odttf"') == 1
    assert with_docx_fonts(package('<w:font w:name="Arial"/>'), fonts) == written, "the same fonts, the same bytes"


def test_each_of_words_four_places_takes_the_nearest_file_of_its_side_and_an_unfit_place_stays_empty():
    light = EmbeddedFont("House", "Light", 300, False, b"light " * 10)
    black = EmbeddedFont("House", "Black", 900, False, b"black " * 10)
    semi = EmbeddedFont("House", "SemiBold", 600, False, b"semi " * 10)
    carried = docx_fonts(with_docx_fonts(package(), [light, black, semi]))
    assert [(f.style, f.data) for f in carried] == [("Regular", light.data), ("Bold", semi.data)]


def test_a_family_the_file_carries_already_is_left_as_it_is():
    data = word_file_carrying_serif()
    assert with_docx_fonts(data, [EmbeddedFont("source serif 4", "Regular", 400, False, b"other " * 10)]) == data
    assert with_docx_fonts(data, []) == data


def test_fonts_join_a_font_table_that_has_relationships_already():
    data = package(font_rels=rels(("rIdFont1", f"{R}/image", "media/a.png")))
    written = with_docx_fonts(data, [EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR)])
    assert docx_fonts(written) == (EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR),)
    assert b"rIdFont2" in read_parts(written)["word/_rels/fontTable.xml.rels"]


@pytest.mark.parametrize("family", ["Source Serif 4", "Ünïcode Sans"])
def test_the_family_keeps_the_name_it_is_given(family):
    written = with_docx_fonts(package(), [EmbeddedFont(family, "Regular", 400, False, REGULAR)])
    assert docx_fonts(written)[0].family == family


def test_a_second_family_joins_the_first_under_the_font_table_entry_the_file_has_for_it():
    data = package('<w:font w:name="Source Serif 4"><w:charset w:val="00"/></w:font>')
    once = with_docx_fonts(data, [EmbeddedFont("Inter", "Regular", 400, False, BOLD)])
    twice = with_docx_fonts(once, [EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR)])
    assert [f.family for f in docx_fonts(twice)] == ["Source Serif 4", "Inter"]
    parts = read_parts(twice)
    assert parts["word/fontTable.xml"].count(b'w:name="Source Serif 4"') == 1
    assert parts["[Content_Types].xml"].count(b'Extension="odttf"') == 1


def test_a_font_table_the_package_names_but_does_not_have_is_none():
    data = package(table=False, extra={"word/_rels/document.xml.rels": rels(("rId1", f"{R}/fontTable", "gone.xml"))})
    assert docx_fonts(data) == ()


def test_a_reference_to_a_part_the_file_does_not_have_gives_way_to_the_font():
    data = package('<w:font w:name="Source Serif 4"><w:embedRegular r:id="rId9" w:fontKey="{GUID}"/></w:font>')
    written = with_docx_fonts(data, [EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR)])
    assert docx_fonts(written) == (EmbeddedFont("Source Serif 4", "Regular", 400, False, REGULAR),)
    assert read_parts(written)["word/fontTable.xml"].count(b"embedRegular") == 1
