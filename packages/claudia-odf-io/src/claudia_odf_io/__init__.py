"""claudia-odf-io: the OpenDocument layer shared by every app's io package (D401).

names      NS, qname, local_name, encode_style_name/decode_style_name -- how ODF names things
splice     XmlPart -- edit one XML part by splicing bytes, so everything outside the edit stays byte-identical
paragraph  read_text/set_text/insert_elements/hidden_content/frames_of/shapes_of/offset_of -- the text of one
paragraph, changing it in place, putting change marks between its characters, and what it shows that is not its text
pictures   graphic_styles, picture_of, held_frame, name_of, description_of, description_element -- the picture a
draw:frame holds, as the model holds it, and what it says
meta       DocumentInfo, new_meta, stamp_office_meta, update_meta, update_package_meta, user_defined -- title, dates,
people, the user-defined properties
package    new_package, update_manifest, problems -- a package from its parts, its manifest changed, and a check
language   default_style_xml, read_language, patch_language -- the language of a file, in its default style
report     Loss, LossLog, unwritten_changes -- what could not be kept, as a list, and what a writer left out
transform  inches, pixels, transform_of, turned_box, angle_of -- lengths of the format, how a drawing object is turned;
           own_box, turned_in_place, place_on -- where a kept file's drawing is, and turned in place (D1724)
lists      list_style, level_style, read_levels -- the levels of a numbering scheme as list styles say them (E9.22)
boxes      BoxLook, look_of, is_written, held_box, box_element, default_name, graphic_properties -- text boxes, shapes
in a file: their look, and their OpenDocument elements (D465, D1479)
fonts      font_faces, font_of -- the font faces of a file and the font a style's text properties name (E3.13)
"""

from ._version import __version__
from .boxes import (
    OUTLINES,
    BoxLook,
    Styled,
    authored,
    box_element,
    default_name,
    fill_and_line,
    graphic_properties,
    held_box,
    hex_of,
    is_written,
    line_points,
    look_of,
    odf_properties,
    outline_element,
    put_words,
)
from .fonts import font_faces, font_of
from .language import (
    NO_LANGUAGE,
    default_style_xml,
    language_from_parts,
    parts_of_language,
    patch_language,
    read_language,
)
from .lists import (
    LEVEL_BULLET,
    LEVEL_NUMBER,
    OUTLINE_LEVEL,
    level_style,
    list_style,
    read_levels,
)
from .meta import (
    GENERATOR,
    DocumentInfo,
    new_meta,
    odf_date,
    read_info,
    stamp_office_meta,
    update_meta,
    update_package_meta,
    user_defined,
)
from .names import NS, decode_style_name, encode_style_name, local_name, qname
from .package import MIME, VERSION, new_package, problems, read_manifest, update_manifest
from .paragraph import (
    detach,
    frames_of,
    hidden_content,
    insert_elements,
    offset_of,
    read_text,
    set_text,
    shapes_of,
    xml_safe,
)
from .pictures import description_element, description_of, graphic_styles, held_frame, name_of, picture_of
from .report import NOT_WRITTEN, Loss, LossLog, unwritten_changes
from .splice import OdfError, Span, XmlPart
from .transform import (
    CM_PER_INCH,
    CM_PER_PIXEL,
    OwnBox,
    Placing,
    angle_of,
    inches,
    own_box,
    pixels,
    place_on,
    transform_of,
    turned_box,
    turned_in_place,
)

__all__ = [
    "OUTLINES",
    "fill_and_line",
    "hex_of",
    "outline_element",
    "put_words",
    "CM_PER_INCH",
    "CM_PER_PIXEL",
    "BoxLook",
    "Styled",
    "authored",
    "box_element",
    "default_name",
    "graphic_properties",
    "held_box",
    "is_written",
    "look_of",
    "odf_properties",
    "line_points",
    "LEVEL_BULLET",
    "LEVEL_NUMBER",
    "OUTLINE_LEVEL",
    "level_style",
    "list_style",
    "read_levels",
    "GENERATOR",
    "MIME",
    "NOT_WRITTEN",
    "NO_LANGUAGE",
    "NS",
    "VERSION",
    "DocumentInfo",
    "Loss",
    "LossLog",
    "OdfError",
    "Span",
    "XmlPart",
    "__version__",
    "angle_of",
    "decode_style_name",
    "default_style_xml",
    "description_element",
    "detach",
    "font_faces",
    "font_of",
    "description_of",
    "encode_style_name",
    "frames_of",
    "shapes_of",
    "hidden_content",
    "graphic_styles",
    "held_frame",
    "inches",
    "insert_elements",
    "language_from_parts",
    "local_name",
    "new_meta",
    "name_of",
    "new_package",
    "offset_of",
    "odf_date",
    "parts_of_language",
    "picture_of",
    "pixels",
    "patch_language",
    "problems",
    "qname",
    "read_info",
    "stamp_office_meta",
    "read_language",
    "read_manifest",
    "read_text",
    "set_text",
    "update_manifest",
    "update_meta",
    "unwritten_changes",
    "update_package_meta",
    "user_defined",
    "transform_of",
    "turned_in_place",
    "own_box",
    "place_on",
    "OwnBox",
    "Placing",
    "turned_box",
    "xml_safe",
]
