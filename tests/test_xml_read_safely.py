"""Every reader of a file's XML parses it without expanding entities (SEC-15, `claudia_opc_io.xml`).

The importers and exporters of the `*-io` packages read parts that whoever made the file wrote. `parse_xml` (or a parser
with ``resolve_entities=False``) is the one way to read them; ``etree.fromstring`` with lxml's default parser expands
internal entities. This test reads the source: a call with no parser passes only when its argument is XML our own code
writes (a literal, an f-string, or a name listed in ``BUILT_HERE`` with where it comes from).
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IO_SOURCES = sorted(ROOT.glob("packages/*-io/src/**/*.py"))

#: A call to ``etree.fromstring`` and its first argument, up to the end of the line.
CALL = re.compile(r"etree\.fromstring\(\s*(?P<argument>.*)$")

#: Arguments that are XML our own code makes, not a part of a file somebody gave us.
BUILT_HERE = (
    "new)",  # _odt_styles: a style this exporter writes
    "etree.tostring(",  # a copy of an element already parsed safely
    "tostring(",  # the same
    "style)",  # odt/odp: automatic styles the writer made
    "xml)",  # the anchors and drawings the xlsx writers make
    "transition_xml)",  # pptx: a transition this exporter writes
    "docx_wrap_element(",  # _wrap: a wrap element this exporter writes
    "_TRIANGLE_GEOMETRY.format(",  # odf boxes: a constant of this module
)


def _unsafe_calls() -> list[str]:
    found = []
    for path in IO_SOURCES:
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            match = CALL.search(line)
            if match is None:
                continue
            call = match.group("argument") + " ".join(lines[number : number + 2])
            if "XMLParser(" in call or "_SAFE" in call:
                continue
            argument = match.group("argument") or (lines[number].strip() if number < len(lines) else "")
            if argument.startswith(("f'", 'f"', "'", '"')) or argument.startswith(BUILT_HERE):
                continue
            found.append(f"{path.relative_to(ROOT)}:{number}: {line.strip()}")
    return found


def test_no_part_of_a_file_is_parsed_with_lxmls_default_parser():
    unsafe = _unsafe_calls()
    assert not unsafe, "use claudia_opc_io.parse_xml for a part of a file:\n" + "\n".join(unsafe)


def test_the_check_finds_a_default_parse():
    """The pattern catches the shape it is for, so an empty result above means something."""
    assert CALL.search("    root = etree.fromstring(props.blob)").group("argument") == "props.blob)"
