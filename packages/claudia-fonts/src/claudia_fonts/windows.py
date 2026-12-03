"""Fonts that come with Windows or Office: a document may keep them, a server may not take them (D1806, CODE-148).

Microsoft's font FAQ forbids copying the fonts supplied with its products to a server and converting them to other
formats; a document may carry them where their embedding bits allow (D1048). A font is one of them when its family is
one Windows or Office supplies **and** its own notices say Microsoft made it, or one of the foundries that made fonts
for Windows and Office (Monotype, Linotype, Ascender): a free font that only shares the name is not refused. Any of
these makers counts for every listed family, and the list names the families Office installs as well (Garamond,
Rockwell, Century Gothic…), not only those of Windows.

A copy an organisation bought from Monotype with a server licence looks the same and is refused too; an operator puts
such fonts into a ``--fonts`` folder, which is never checked here (D1806's known limit).
"""

from __future__ import annotations

import io

from fontTools.ttLib import TTFont

#: The code :func:`~claudia_fonts.check_files` leaves such a font out with, and the server's reason on the wire.
COMES_WITH_WINDOWS = "comes-with-windows"

#: The families Windows and Office supply, by their legacy and typographic names alike. A family is listed when its
#: name is one of these, or one of these followed by a space and more, so "Segoe UI Semibold" and "Aptos Display" count.
FAMILIES = frozenset(
    name.casefold()
    for name in (
        "Aptos",
        "Arial",
        "Bahnschrift",
        "Bierstadt",
        "Book Antiqua",
        "Bookman Old Style",
        "Calibri",
        "Cambria",
        "Candara",
        "Century Gothic",
        "Comic Sans MS",
        "Consolas",
        "Constantia",
        "Corbel",
        "Courier New",
        "Ebrima",
        "Franklin Gothic",
        "Gabriola",
        "Gadugi",
        "Garamond",
        "Georgia",
        "Gill Sans MT",
        "Grandview",
        "Impact",
        "Ink Free",
        "Javanese Text",
        "Leelawadee UI",
        "Lucida Console",
        "Lucida Sans Unicode",
        "Malgun Gothic",
        "Microsoft",
        "MS Gothic",
        "MS Mincho",
        "MV Boli",
        "Myanmar Text",
        "Nirmala UI",
        "Palatino Linotype",
        "Rockwell",
        "Seaford",
        "Segoe",
        "SimSun",
        "Sitka",
        "Skeena",
        "Sylfaen",
        "Tahoma",
        "Tenorite",
        "Times New Roman",
        "Trebuchet MS",
        "Tw Cen MT",
        "Verdana",
        "Yu Gothic",
        "Yu Mincho",
    )
)
#: The makers named in a font's OS/2 table (``achVendID``) by Microsoft and the foundries that made its fonts.
VENDORS = frozenset({"MS", "MSFT", "TMC", "MONO", "MT", "LINO", "ASC"})
#: The same makers as a font's copyright and trademark notices name them.
MAKERS = ("microsoft", "monotype", "linotype", "ascender")


def windows_family(family: str) -> bool:
    """Whether ``family`` is, by its name, one Windows or Office supplies (no font source has those, D1806); a free font
    may share the name, which :func:`~claudia_fonts.comes_with_windows` tells apart by the file."""
    name = family.casefold()
    return any(name == listed or name.startswith(f"{listed} ") for listed in FAMILIES)


def _made_by_microsoft_or_its_foundries(data: bytes) -> bool:
    font = TTFont(io.BytesIO(data), lazy=True)
    vendor = str(getattr(font.get("OS/2"), "achVendID", "")).strip().upper()
    notices = " ".join(font["name"].getDebugName(i) or "" for i in (0, 7)).casefold() if "name" in font else ""
    return vendor in VENDORS or any(maker in notices for maker in MAKERS)


def comes_with_windows(family: str, data: bytes) -> bool:
    """Whether the font ``data`` of ``family`` is one Windows or Office supplies, which no server may take."""
    return windows_family(family) and _made_by_microsoft_or_its_foundries(data)
