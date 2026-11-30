"""Every public name and every network method of an app is documented (E11.5).

The Sphinx build fails on a broken reference, but not on a name nobody wrote a line about: a page that lists its names
one by one (``docs/api/claudia_creates.rst``) can leave one out and stay green. Found 2026-11-30: ``SetSlideNotes``,
``SetSlideTime``, their two events and ``builtin_styles`` were in ``claudia_creates.__all__`` and on no page, and the
prose list of presentation methods in ``docs/server.md`` named 13 of the 21 that only presentations (or presentations
and one other app) answer.
"""

import importlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
API_PAGES = sorted((ROOT / "docs" / "api").glob("*.rst"))
SERVER_PAGE = ROOT / "docs" / "server.md"
PROTOCOL = ROOT / "web" / "tests" / "support" / "protocol"


def load_api_surface():
    """The script that lists the packages whose API is a promise (as ``test_public_api`` loads it)."""
    spec = importlib.util.spec_from_file_location("api_surface", ROOT / "scripts" / "api_surface.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


api_surface = load_api_surface()


def page_text(package: str) -> str:
    """The page of a package, or all pages when the package is documented on a shared one."""
    own = ROOT / "docs" / "api" / f"{package}.rst"
    return (
        own.read_text(encoding="utf-8") if own.exists() else "\n".join(p.read_text(encoding="utf-8") for p in API_PAGES)
    )


def written_by_sphinx(package: str) -> bool:
    """``automodule:: package`` with ``:members:`` documents the package's ``__all__`` by itself."""
    pages = "\n".join(p.read_text(encoding="utf-8") for p in API_PAGES)
    directive = re.search(rf"^\.\. automodule:: {package}\n((?:[ \t]+:.*\n)*)", pages, re.MULTILINE)
    options = directive.group(1) if directive else ""
    return ":members:" in options and ":no-members:" not in options


def undocumented(package: str) -> list[str]:
    """The names in ``package.__all__`` that its page does not mention and Sphinx does not write by itself."""
    if written_by_sphinx(package):
        return []
    text = page_text(package)
    names = importlib.import_module(package).__all__
    return [n for n in names if n != "__version__" and not re.search(rf"\b{re.escape(n)}\b", text)]


# Debt found 2026-11-30: these packages' pages leave names out. Each goes when its page is complete (a package that
# is complete but still listed fails the second test, so the list only shrinks).
KNOWN_GAPS = frozenset(
    {
        "claudia_core",
        "claudia_server",
        "claudia_document_file",
        "claudia_fonts",
        "claudia_typeset",
        "claudia_computes",
        "claudia_ai",
        "claudia_search",
    }
)


@pytest.mark.parametrize("package", [p for p in api_surface.PACKAGES if p not in KNOWN_GAPS])
def test_every_public_name_is_on_an_api_page(package):
    assert undocumented(package) == [], f"add them to docs/api/{package}.rst, or to the page its automodule is on"


@pytest.mark.parametrize("package", sorted(KNOWN_GAPS))
def test_a_package_with_a_known_gap_still_has_one(package):
    assert undocumented(package), f"{package} is complete: take it out of KNOWN_GAPS"


# What a reader of the section on presentations looks for there: the methods only presentations answer, and the two
# that presentations answer with one other app.
OWN_SECTION = frozenset(
    {
        "slides",
        "slide",
        "add_slide",
        "insert_agenda",
        "set_snap",
        "set_slide_notes",
        "set_slide_time",
        "print_setup",
        "set_print_setup",
    }
)


def presentation_methods() -> dict[str, set[str]]:
    """The generated protocol file of each app: its methods by name."""
    return {
        app: set(json.loads((PROTOCOL / f"{app}.json").read_text(encoding="utf-8"))["methods"])
        for app in ("computes", "composes", "creates")
    }


def test_the_presentations_section_names_the_methods_that_are_theirs():
    page = SERVER_PAGE.read_text(encoding="utf-8")
    start = page.index("## Presentations (creates)")
    end = page.find("\n## ", start + 1)
    section = page[start : end if end != -1 else len(page)]
    assert sorted(m for m in OWN_SECTION if f"`{m}`" not in section) == []
    methods = presentation_methods()
    assert methods["creates"] >= OWN_SECTION, "a method in OWN_SECTION that presentations no longer answer"


def test_no_method_of_presentations_that_not_every_app_answers_is_left_out_of_the_server_page():
    """The page says "see /api/protocol for every parameter", not "see it for what exists"."""
    methods = presentation_methods()
    page = SERVER_PAGE.read_text(encoding="utf-8")
    left_out = sorted(
        m for m in methods["creates"] - (methods["computes"] & methods["composes"]) if f"`{m}`" not in page
    )
    assert left_out == []
