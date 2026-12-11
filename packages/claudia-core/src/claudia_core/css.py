"""The CSS a style may hold: a short, versioned allow-list of properties and value types (E1.10, D73, D75).

Styles are CSS in all three apps, in the file as well as on screen. A style is also something a stranger's document
brings along, so nothing in it may reach outside the page: no ``url()``, no ``@import``, no ``@font-face``, no
``var()`` or ``calc()``, no ``!important``, no scripts. Everything that is not on the list is refused with a sentence
that names the property, and the list is widened on purpose, one property at a time, as the apps need them.

``validate_css`` checks a dictionary, ``parse_css`` reads the text of a style (what the style menu shows in its CSS
view) and says what is wrong with every line, and ``format_css`` writes the text back in one fixed order.

Colour roles
------------
Since ``CSS_VERSION`` 2 a colour may be a *role* of the document's palette instead of a literal: ``@accent``, or
``@accent/55`` for the same role at 55% opacity. A role says what the colour *means*, so changing the palette's
``accent`` recolours everything that meant it (:mod:`claudia_core.palette`).

A role is only accepted where a colour is: ``color``, ``background-color``, ``fill``, ``stroke`` and the colour of a
``border-*`` shorthand. That is not a separate rule — the ``@`` character is simply refused by every other value
check, so widening the one colour check was enough.

``resolve_css`` turns the roles of a style into literal colours, and it is what the apps send to a client: the CSS
that reaches a browser is always literal, which is why the ban on ``var()`` and ``calc()`` can stay exactly as it is.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .facets import FACET_PROPERTIES
from .stand_ins import GENERIC_ALIASES

#: Bumped whenever the list or the meaning of a value changes; an old document is upcast, never broken (E1.3).
#: 2: a colour may be a role of the palette (``@accent``, ``@accent/55``).
#: 3: ``vertical-align`` and ``white-space``, for the box of a cell (E6.13, D307).
#: 4: ``hyphens`` (``none``, ``manual``, ``auto``), whether the words of a paragraph may be hyphenated (D912).
#: 5: ``font-variant-caps`` (small capitals) and ``font-variant-position`` (raised and lowered letters, at the font's
#: own sizes), and ``font-style: opposite``, the slant opposite to the paragraph's, which only a word style may ask for
#: and which is made ``italic`` or ``normal`` before any CSS reaches a browser (E9.35, D2241).
CSS_VERSION = 5

_MAX_LENGTH = 1000.0
_MAX_FAMILIES = 20
_MAX_TEXT = 4000

_NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)"
_LENGTH = re.compile(rf"({_NUMBER})(px|pt|em|rem|%)?")
_PLAIN_NUMBER = re.compile(_NUMBER)
_HEX = re.compile(r"#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})")
_COLOR_FUNCTION = re.compile(
    rf"(?:rgb|rgba|hsl|hsla)\(\s*{_NUMBER}(?:deg|%)?(?:\s*[,\s]\s*{_NUMBER}%?){{2}}(?:\s*[,/]\s*{_NUMBER}%?)?\s*\)"
)
_FAMILY_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_ -]*")
_QUOTED_NAME = re.compile(r"""(?:'[^'\\;{}()<>@\n]+'|"[^"\\;{}()<>@\n]+")""")

#: A colour role: ``@accent``, or ``@accent/55`` for that role at 55% opacity. The id rule is the one
#: :mod:`claudia_core.palette` uses, so a token that parses here can name a real role.
_ROLE = re.compile(r"@([a-z0-9][a-z0-9-]{0,39})(?:/([1-9][0-9]?|100))?")

#: The 148 colour names of CSS Color 4 and the colour each stands for, which is what a background named so shows.
COLOR_NAMES: dict[str, str] = {
    "aliceblue": "#F0F8FF",
    "antiquewhite": "#FAEBD7",
    "aqua": "#00FFFF",
    "aquamarine": "#7FFFD4",
    "azure": "#F0FFFF",
    "beige": "#F5F5DC",
    "bisque": "#FFE4C4",
    "black": "#000000",
    "blanchedalmond": "#FFEBCD",
    "blue": "#0000FF",
    "blueviolet": "#8A2BE2",
    "brown": "#A52A2A",
    "burlywood": "#DEB887",
    "cadetblue": "#5F9EA0",
    "chartreuse": "#7FFF00",
    "chocolate": "#D2691E",
    "coral": "#FF7F50",
    "cornflowerblue": "#6495ED",
    "cornsilk": "#FFF8DC",
    "crimson": "#DC143C",
    "cyan": "#00FFFF",
    "darkblue": "#00008B",
    "darkcyan": "#008B8B",
    "darkgoldenrod": "#B8860B",
    "darkgray": "#A9A9A9",
    "darkgreen": "#006400",
    "darkgrey": "#A9A9A9",
    "darkkhaki": "#BDB76B",
    "darkmagenta": "#8B008B",
    "darkolivegreen": "#556B2F",
    "darkorange": "#FF8C00",
    "darkorchid": "#9932CC",
    "darkred": "#8B0000",
    "darksalmon": "#E9967A",
    "darkseagreen": "#8FBC8F",
    "darkslateblue": "#483D8B",
    "darkslategray": "#2F4F4F",
    "darkslategrey": "#2F4F4F",
    "darkturquoise": "#00CED1",
    "darkviolet": "#9400D3",
    "deeppink": "#FF1493",
    "deepskyblue": "#00BFFF",
    "dimgray": "#696969",
    "dimgrey": "#696969",
    "dodgerblue": "#1E90FF",
    "firebrick": "#B22222",
    "floralwhite": "#FFFAF0",
    "forestgreen": "#228B22",
    "fuchsia": "#FF00FF",
    "gainsboro": "#DCDCDC",
    "ghostwhite": "#F8F8FF",
    "gold": "#FFD700",
    "goldenrod": "#DAA520",
    "gray": "#808080",
    "green": "#008000",
    "greenyellow": "#ADFF2F",
    "grey": "#808080",
    "honeydew": "#F0FFF0",
    "hotpink": "#FF69B4",
    "indianred": "#CD5C5C",
    "indigo": "#4B0082",
    "ivory": "#FFFFF0",
    "khaki": "#F0E68C",
    "lavender": "#E6E6FA",
    "lavenderblush": "#FFF0F5",
    "lawngreen": "#7CFC00",
    "lemonchiffon": "#FFFACD",
    "lightblue": "#ADD8E6",
    "lightcoral": "#F08080",
    "lightcyan": "#E0FFFF",
    "lightgoldenrodyellow": "#FAFAD2",
    "lightgray": "#D3D3D3",
    "lightgreen": "#90EE90",
    "lightgrey": "#D3D3D3",
    "lightpink": "#FFB6C1",
    "lightsalmon": "#FFA07A",
    "lightseagreen": "#20B2AA",
    "lightskyblue": "#87CEFA",
    "lightslategray": "#778899",
    "lightslategrey": "#778899",
    "lightsteelblue": "#B0C4DE",
    "lightyellow": "#FFFFE0",
    "lime": "#00FF00",
    "limegreen": "#32CD32",
    "linen": "#FAF0E6",
    "magenta": "#FF00FF",
    "maroon": "#800000",
    "mediumaquamarine": "#66CDAA",
    "mediumblue": "#0000CD",
    "mediumorchid": "#BA55D3",
    "mediumpurple": "#9370DB",
    "mediumseagreen": "#3CB371",
    "mediumslateblue": "#7B68EE",
    "mediumspringgreen": "#00FA9A",
    "mediumturquoise": "#48D1CC",
    "mediumvioletred": "#C71585",
    "midnightblue": "#191970",
    "mintcream": "#F5FFFA",
    "mistyrose": "#FFE4E1",
    "moccasin": "#FFE4B5",
    "navajowhite": "#FFDEAD",
    "navy": "#000080",
    "oldlace": "#FDF5E6",
    "olive": "#808000",
    "olivedrab": "#6B8E23",
    "orange": "#FFA500",
    "orangered": "#FF4500",
    "orchid": "#DA70D6",
    "palegoldenrod": "#EEE8AA",
    "palegreen": "#98FB98",
    "paleturquoise": "#AFEEEE",
    "palevioletred": "#DB7093",
    "papayawhip": "#FFEFD5",
    "peachpuff": "#FFDAB9",
    "peru": "#CD853F",
    "pink": "#FFC0CB",
    "plum": "#DDA0DD",
    "powderblue": "#B0E0E6",
    "purple": "#800080",
    "rebeccapurple": "#663399",
    "red": "#FF0000",
    "rosybrown": "#BC8F8F",
    "royalblue": "#4169E1",
    "saddlebrown": "#8B4513",
    "salmon": "#FA8072",
    "sandybrown": "#F4A460",
    "seagreen": "#2E8B57",
    "seashell": "#FFF5EE",
    "sienna": "#A0522D",
    "silver": "#C0C0C0",
    "skyblue": "#87CEEB",
    "slateblue": "#6A5ACD",
    "slategray": "#708090",
    "slategrey": "#708090",
    "snow": "#FFFAFA",
    "springgreen": "#00FF7F",
    "steelblue": "#4682B4",
    "tan": "#D2B48C",
    "teal": "#008080",
    "thistle": "#D8BFD8",
    "tomato": "#FF6347",
    "turquoise": "#40E0D0",
    "violet": "#EE82EE",
    "wheat": "#F5DEB3",
    "white": "#FFFFFF",
    "whitesmoke": "#F5F5F5",
    "yellow": "#FFFF00",
    "yellowgreen": "#9ACD32",
}  # fmt: skip
# The names, plus the two special values that are safe.
_COLOR_NAMES = frozenset((*COLOR_NAMES, "transparent", "currentcolor"))
_GENERIC_FAMILIES = frozenset(GENERIC_ALIASES)  # every CSS name for a generic family (stand_ins, E3.13)
_DECORATIONS = frozenset({"underline", "line-through", "overline"})


@dataclass(frozen=True)
class CssProblem:
    """One thing wrong with a piece of CSS: where (``line`` of a text, if there was one), which property, and what."""

    line: int | None
    property: str | None
    message: str

    def to_data(self) -> dict:
        """The plain-data form of the problem, as sent to clients."""
        return {"line": self.line, "property": self.property, "message": self.message}


class CssError(ValueError):
    """CSS that a style may not hold. ``problems`` lists everything that is wrong, each naming its property."""

    def __init__(self, problems: list[CssProblem]):
        super().__init__("; ".join(p.message for p in problems))
        self.problems = problems


class _Refused(Exception):
    """A value is not acceptable; the message says why (the property is added by the caller)."""


# --------------------------------------------------------------------------- value checks
def _color(value: str) -> str:
    if _ROLE.fullmatch(value):
        return value.lower()
    if _HEX.fullmatch(value) or _COLOR_FUNCTION.fullmatch(value):
        return value
    if value.lower() in _COLOR_NAMES:
        return value.lower()
    raise _Refused("is not a colour (use a palette role like @accent, or #rrggbb, rgb(), hsl() or a colour name)")


def _length(value: str, *, lowest: float = 0.0, highest: float = _MAX_LENGTH, positive: bool = False) -> str:
    match = _LENGTH.fullmatch(value)
    if not match:
        raise _Refused("is not a length (like 12pt, 14px, 1.2em or 110%)")
    number = float(match.group(1))
    if match.group(2) is None and number != 0:
        raise _Refused("needs a unit (pt, px, em, rem or %)")
    if number < lowest or number > highest or (positive and number <= 0):
        low = "more than 0" if positive else f"{lowest:g}"
        raise _Refused(f"must be between {low} and {highest:g}")
    return value


def _size(value: str) -> str:
    return _length(value, positive=True)


def _spacing(value: str) -> str:
    return "normal" if value.lower() == "normal" else _length(value, lowest=-100, highest=100)


def _margin(value: str) -> str:
    return _length(value, lowest=-_MAX_LENGTH)


def _line_height(value: str) -> str:
    if value.lower() == "normal":
        return "normal"
    if _PLAIN_NUMBER.fullmatch(value):
        if not 0.5 <= float(value) <= 5:
            raise _Refused("must be between 0.5 and 5 when it has no unit")
        return value
    return _length(value, positive=True)


def _keywords(*allowed: str) -> Callable[[str], str]:
    def check(value: str) -> str:
        if value.lower() not in allowed:
            raise _Refused(f"must be one of {', '.join(allowed)}")
        return value.lower()

    return check


def _weight(value: str) -> str:
    low = value.lower()
    if low in {"normal", "bold", "bolder", "lighter"} or (
        low.isdigit() and low in {str(n) for n in range(100, 1000, 100)}
    ):
        return low
    raise _Refused("must be normal, bold, or 100 to 900 in steps of 100")


def _decoration(value: str) -> str:
    words = value.lower().split()
    if words == ["none"]:
        return "none"
    if not words or len(set(words)) != len(words) or not set(words) <= _DECORATIONS:
        raise _Refused("must be none, or some of underline, line-through, overline")
    return " ".join(words)


def _padding(value: str) -> str:
    return _length(value)


_BORDER = re.compile(rf"({_NUMBER}(?:px|pt|em|rem)?)\s+(solid|dashed|dotted|double)\s+(.+)", re.IGNORECASE)


def _border(value: str) -> str:
    """``none``, or ``<width> <style> <colour>`` like ``3px solid #D6477A``."""
    if value.lower() == "none":
        return "none"
    match = _BORDER.fullmatch(value)
    if not match:
        raise _Refused("must be none, or width, line and colour like 3px solid #D6477A")
    width = _length(match.group(1).lower(), highest=50)
    return f"{width} {match.group(2).lower()} {_color(match.group(3).strip())}"


def _paint(value: str) -> str:
    return "none" if value.lower() == "none" else _color(value)


def _stroke_width(value: str) -> str:
    return _length(value, highest=100)


def _family(value: str) -> str:
    parts = _split_families(value)
    if not parts or len(parts) > _MAX_FAMILIES:
        raise _Refused(f"needs one to {_MAX_FAMILIES} font names, separated by commas")
    for part in parts:
        low = part.lower()
        if not (_QUOTED_NAME.fullmatch(part) or _FAMILY_NAME.fullmatch(part) or low in _GENERIC_FAMILIES):
            raise _Refused(f"has a font name that is not allowed: {part[:30]!r} (names only, no urls or symbols)")
    return ", ".join(parts)


def _split_families(value: str) -> list[str]:
    """Split at commas outside quotes; an unclosed quote leaves a piece that no name rule accepts."""
    parts, current, quote = [], [], ""
    for char in value:
        if quote:
            current.append(char)
            if char == quote:
                quote = ""
        elif char in "'\"":
            quote = char
            current.append(char)
        elif char == ",":
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    parts.append("".join(current).strip())
    return [p for p in parts if p] if all(parts) else [""]


#: Property -> the check that accepts a value and returns it in its clean form. The order of the entries is the
#: order in which ``format_css`` writes a style. *Which* properties exist is the facets' business
#: (:mod:`claudia_core.facets`, D303): every property here belongs to exactly one facet and every facet property has
#: a check here, which is checked below when the module loads, so the two lists cannot drift apart.
_CHECKS: dict[str, Callable[[str], str]] = {
    "font-family": _family,
    "font-size": _size,
    "font-weight": _weight,
    "font-style": _keywords("normal", "italic", "oblique", "opposite"),
    "text-decoration": _decoration,
    "color": _color,
    "background-color": _color,
    "text-align": _keywords("left", "right", "center", "justify", "start", "end"),
    "line-height": _line_height,
    "letter-spacing": _spacing,
    "word-spacing": _spacing,
    "font-variant-caps": _keywords("normal", "small-caps"),
    "font-variant-position": _keywords("normal", "super", "sub"),
    "hyphens": _keywords("none", "manual", "auto"),
    "margin-top": _margin,
    "margin-right": _margin,
    "margin-bottom": _margin,
    "margin-left": _margin,
    "padding-top": _padding,
    "padding-right": _padding,
    "padding-bottom": _padding,
    "padding-left": _padding,
    "border-top": _border,
    "border-right": _border,
    "border-bottom": _border,
    "border-left": _border,
    "vertical-align": _keywords("top", "middle", "bottom"),
    "white-space": _keywords("normal", "nowrap", "pre-wrap"),
    "fill": _paint,
    "stroke": _paint,
    "stroke-width": _stroke_width,
}

if set(_CHECKS) != FACET_PROPERTIES:  # pragma: no cover - a mistake in this file or in facets.py
    raise RuntimeError(f"the value checks and the facets disagree: {sorted(set(_CHECKS) ^ FACET_PROPERTIES)}")

#: What a property is when nothing sets it, for the properties where that is the same in every app (D226). Deleting
#: a style *holds the look* of what was based on it by writing a value where a new parent would otherwise change the
#: look; for a property the old look never set, that value is the one here. Left out on purpose are the properties
#: whose "nothing" differs by app: the font, its size and colour are what an app's body style says, ``text-align``
#: is by content in a cell (D318), ``hyphens`` and ``vertical-align`` are the app's, and a shape's paint
#: (``fill``, ``stroke``, ``stroke-width``) is the outline style's. A look that would need one of those cannot be
#: held, and the deletion says which property is the reason.
INITIAL_CSS: Mapping[str, str] = MappingProxyType(
    {
        "font-weight": "normal",
        "font-style": "normal",
        "text-decoration": "none",
        "letter-spacing": "normal",
        "word-spacing": "normal",
        "font-variant-caps": "normal",
        "font-variant-position": "normal",
        "line-height": "normal",
        "margin-top": "0",
        "margin-right": "0",
        "margin-bottom": "0",
        "margin-left": "0",
        "background-color": "transparent",
        "padding-top": "0",
        "padding-right": "0",
        "padding-bottom": "0",
        "padding-left": "0",
        "border-top": "none",
        "border-right": "none",
        "border-bottom": "none",
        "border-left": "none",
        "white-space": "normal",
    }
)

#: The CSS properties a style may set (``CSS_VERSION``): those of the four facets.
ALLOWED_CSS = FACET_PROPERTIES
_ORDER = {name: place for place, name in enumerate(_CHECKS)}


# --------------------------------------------------------------------------- dictionaries
def _check_one(prop: str, value: object) -> str:
    check = _CHECKS.get(prop)
    if check is None:
        raise _Refused(f"“{prop}” is not a property a style can set")
    if not isinstance(value, str):
        raise _Refused("needs a text value")
    text = " ".join(value.split())
    if not text or len(text) > 200:
        raise _Refused("needs a value of up to 200 characters")
    # ``@`` is not in this list since CSS_VERSION 2: a colour role needs it, and every value check other than
    # ``_color`` refuses it anyway (a font name may not hold one, nor may a length or a keyword), so a role can
    # only ever land where a colour belongs. Everything else here would let a style reach outside its own page.
    if any(mark in text for mark in (";", "{", "}", "<", ">", "\\", "!", "/*", "*/")):
        raise _Refused("has a character that is not allowed in a value")
    if re.search(r"url\s*\(|var\s*\(|calc\s*\(|expression\s*\(|image\s*\(|attr\s*\(|env\s*\(", text, re.IGNORECASE):
        raise _Refused("may not use url(), var(), calc() or other functions")
    return check(text)


def validate_css(css: Mapping[str, object]) -> dict[str, str]:
    """The same declarations in their clean form (keywords lower-cased, spaces collapsed); ``CssError`` lists every
    property that is not allowed or has a value that is not."""
    clean: dict[str, str] = {}
    problems: list[CssProblem] = []
    for prop, value in css.items():
        try:
            clean[prop] = _check_one(prop, value)
        except _Refused as why:
            text = str(why)
            message = text if text.startswith("“") else f"“{prop}” {text}"
            problems.append(CssProblem(None, prop, message))
    if problems:
        raise CssError(problems)
    return clean


# --------------------------------------------------------------------------- text
def _declarations(text: str) -> list[tuple[int, str]]:
    """The pieces of ``text`` between semicolons outside quotes, each with the line its first character is on."""
    pieces: list[tuple[int, str]] = []
    current: list[str] = []
    quote, line, start = "", 1, 0
    for char in text:
        if quote:
            current.append(char)
            quote = "" if char == quote else quote
        elif char == ";":
            pieces.append((start, "".join(current)))
            current, start = [], 0
        else:
            if char in "'\"":
                quote = char
            if not start and not char.isspace():
                start = line
            current.append(char)
        if char == "\n":
            line += 1
    pieces.append((start, "".join(current)))
    return [(number, piece.strip()) for number, piece in pieces if piece.strip()]


def parse_css(text: str) -> tuple[dict[str, str], list[CssProblem]]:
    """Read the text of a style. Returns what is valid and a problem for each line that is not: the dictionary can be
    used when there are no problems, and the problems say which line and which property to fix."""
    if len(text) > _MAX_TEXT:
        return {}, [CssProblem(None, None, f"A style can have at most {_MAX_TEXT} characters of CSS")]
    if "/*" in text or "*/" in text:
        return {}, [CssProblem(None, None, "Comments are not kept in a style, please remove them")]
    css: dict[str, str] = {}
    problems: list[CssProblem] = []
    for line, piece in _declarations(text):
        name, colon, value = piece.partition(":")
        prop = name.strip().lower()
        if not colon or not prop or not value.strip():
            problems.append(CssProblem(line, None, f"Line {line}: write it as “property: value”"))
            continue
        if prop in css:
            problems.append(CssProblem(line, prop, f"Line {line}: “{prop}” is set twice"))
            continue
        try:
            css[prop] = _check_one(prop, value)
        except _Refused as why:
            text_ = str(why)
            message = text_ if text_.startswith("“") else f"“{prop}” {text_}"
            problems.append(CssProblem(line, prop, f"Line {line}: {message}"))
    return css, problems


def format_css(css: Mapping[str, str]) -> str:
    """The text of a style: one ``property: value;`` per line, always in the same order."""
    ordered = sorted(css.items(), key=lambda item: (_ORDER.get(item[0], len(_ORDER)), item[0]))
    return "\n".join(f"{name}: {value};" for name, value in ordered)


# --------------------------------------------------------------------------- colour roles
def rgb_of(colour: str) -> tuple[int, int, int]:
    """The red, green and blue of ``#rgb`` or ``#rrggbb`` (any alpha is ignored); ``ValueError`` for anything else.

    Only hexadecimal, because this is what the palette's own colours are kept in: a role is one definite colour, so
    that opacity and contrast can both be worked out from it exactly.
    """
    text = colour.strip().lstrip("#")
    if len(text) == 4:  # #rgba: the alpha is not part of the colour itself
        text = text[:3]
    elif len(text) == 8:  # #rrggbbaa, likewise
        text = text[:6]
    if len(text) == 3:
        text = "".join(char * 2 for char in text)
    if len(text) != 6 or not all(char in "0123456789abcdefABCDEF" for char in text):
        raise ValueError(f"{colour!r} is not a hexadecimal colour")
    return int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16)


_FUNCTION_PARTS = re.compile(rf"({_NUMBER})(deg|%)?")


def colour_and_alpha(value: str) -> tuple[str, float] | None:
    """A literal colour that a style may hold (:func:`check_css`), as ``#RRGGBB`` and its alpha from 0 to 1: a
    hexadecimal colour, ``rgb()``/``rgba()`` in any of their spellings (commas or spaces, numbers or percentages, an
    alpha after a comma or a slash), ``hsl()``/``hsla()``, or one of the 148 names. ``transparent`` is no colour at
    all; ``None`` too for a palette role, ``currentcolor`` and anything that is not a colour, which name something
    else (a role, the colour of the words)."""
    text = value.strip().lower()
    if text == "transparent":
        return None
    if text in COLOR_NAMES:
        return COLOR_NAMES[text], 1.0
    if _HEX.fullmatch(text):
        digits = text[1:]
        if len(digits) in (3, 4):
            digits = "".join(digit * 2 for digit in digits)
        alpha = int(digits[6:], 16) / 255 if len(digits) == 8 else 1.0
        return "#" + digits[:6].upper(), alpha
    if not _COLOR_FUNCTION.fullmatch(text):
        return None
    parts = [(float(number), unit) for number, unit in _FUNCTION_PARTS.findall(text[text.index("(") :])]
    alpha = 1.0
    if len(parts) == 4:
        number, unit = parts.pop()
        alpha = number / 100 if unit == "%" else number
    if text.startswith("hsl"):
        (hue, _), (saturation, _), (lightness, _) = parts
        channels = [channel * 255 for channel in _hsl(hue, _share(saturation), _share(lightness))]
    else:
        channels = [number * 255 / 100 if unit == "%" else number for number, unit in parts]
    return "#" + "".join(f"{min(max(round(channel), 0), 255):02X}" for channel in channels), min(max(alpha, 0.0), 1.0)


def _hsl(hue: float, saturation: float, lightness: float) -> tuple[float, float, float]:
    """Red, green and blue from 0 to 1 of a hue in degrees and a saturation and lightness from 0 to 1 (CSS Color 4)."""
    reach = saturation * min(lightness, 1 - lightness)

    def channel(start: int) -> float:
        place = (start + hue / 30) % 12
        return lightness - reach * max(-1.0, min(place - 3, 9 - place, 1.0))

    return channel(0), channel(8), channel(4)


def _share(percent: float) -> float:
    return min(max(percent / 100, 0.0), 1.0)


def roles_used(css: Mapping[str, str]) -> set[str]:
    """The ids of the palette roles this CSS names, in any of its values."""
    return {match.group(1) for value in css.values() for match in _ROLE.finditer(value)}


def resolve_css(css: Mapping[str, str], colours: Mapping[str, str]) -> dict[str, str]:
    """The same CSS with every ``@role`` replaced by the literal colour ``colours`` gives for it.

    A declaration whose role is not in ``colours`` is **left out** rather than passed on: a property that points at a
    role the document no longer has simply does not apply, so the parent style's value shows through and nothing that
    a browser cannot read ever reaches it. Values without a role are returned untouched.
    """
    resolved: dict[str, str] = {}
    for prop, value in css.items():
        text = _resolve_value(value, colours)
        if text is not None:
            resolved[prop] = text
    return resolved


def _resolve_value(value: str, colours: Mapping[str, str]) -> str | None:
    """``value`` with its roles replaced, or ``None`` if it names a role that ``colours`` does not have."""
    missing = False

    def one(match: re.Match[str]) -> str:
        nonlocal missing
        colour = colours.get(match.group(1))
        if colour is None:
            missing = True
            return ""
        return colour if match.group(2) is None else _with_opacity(colour, int(match.group(2)))

    text = _ROLE.sub(one, value)
    return None if missing else text


def _with_opacity(colour: str, percent: int) -> str:
    """``colour`` at ``percent`` opacity, as ``rgba(...)`` — what ``@accent/55`` means."""
    red, green, blue = rgb_of(colour)
    return f"rgba({red}, {green}, {blue}, {percent / 100:g})"
