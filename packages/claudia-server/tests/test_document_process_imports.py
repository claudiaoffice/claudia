"""What a document process has to import (E3.15 S1, #705, D1880): the hub and its own app's methods, without the web
server, the readers and writers of office files, or the other apps.

Where processes are spawned (Windows: there is no forkserver) every document process and every job helper imports
all of it again for itself; measured on Linux, round 1 of this diet takes a spawned process from 1.5 s and 92 MB to
0.7-1.0 s and 64-69 MB. The web server belongs to the main process, and the file formats to an import or an export,
which run in the document's helper (D1882). ``claudia_office_io`` may load: it is the interface an export is
described in (``ExportJob``), not a reader or writer.

Each case imports in a fresh interpreter: this one has long since loaded everything.
"""

import importlib
import json
import subprocess
import sys

import pytest

import claudia_server

WEB_SERVER = ("fastapi", "starlette", "uvicorn")
FILE_FORMATS = (
    "openpyxl",
    "pptx",
    "docx",
    "claudia_odf_io",
    "claudia_composes_io",
    "claudia_computes_io",
    "claudia_creates_io",
)
#: Round 2 (#705, owner's yes of 2026-12-04): what a document needs only when it is asked for: making a picture of a
#: container (with the renderers' font tools), and the pattern engine of a search (the search methods themselves are
#: registered with the app's table, so ``claudia_search`` loads). The fonts stay: a document attaches them on opening
#: and its first styled edit looks them up (D1043).
ON_DEMAND = ("claudia_render", "regex")
APPS = {"composes": "claudia_composes", "computes": "claudia_computes", "creates": "claudia_creates"}


def packages_loaded_by(*modules: str) -> set[str]:
    """The top-level packages a fresh interpreter has loaded once it has imported ``modules``."""
    code = (
        "import importlib, json, sys\n"
        f"for name in {list(modules)!r}: importlib.import_module(name)\n"
        "print(json.dumps(sorted(sys.modules)))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    return {name.partition(".")[0] for name in json.loads(done.stdout)}


@pytest.mark.parametrize("app", sorted(APPS))
def test_a_document_of_one_app_loads_neither_the_web_server_nor_the_file_formats(app):
    loaded = packages_loaded_by("claudia_server.hub", f"claudia_server.{app}")
    assert sorted(loaded & {*WEB_SERVER, *FILE_FORMATS}) == []


@pytest.mark.parametrize("app", sorted(APPS))
def test_a_document_of_one_app_loads_rendering_and_search_patterns_when_they_are_asked_for(app):
    loaded = packages_loaded_by("claudia_server.hub", f"claudia_server.{app}")
    assert sorted(loaded & set(ON_DEMAND)) == []


def test_the_document_process_itself_loads_neither_the_web_server_nor_the_file_formats_nor_the_renderers():
    """What runs a document process (S3, #707) adds nothing of the main process's to what its app loads."""
    loaded = packages_loaded_by("claudia_server.document_side", "claudia_server.document_plan", "claudia_server.hub")
    assert sorted(loaded & {*WEB_SERVER, *FILE_FORMATS, *ON_DEMAND, *APPS.values()}) == []


def test_the_hub_loads_no_app():
    """Each app is its document process's own choice: the hub alone loads none of them."""
    assert sorted(packages_loaded_by("claudia_server.hub") & set(APPS.values())) == []


def test_every_name_the_package_offers_is_the_one_its_module_holds():
    """The package loads its names when they are first used (``__getattr__``), so a name in ``__all__`` that the
    table of where they live forgot would only fail at the first use."""
    for name in claudia_server.__all__:
        if name == "__version__":
            continue
        module = importlib.import_module(f"claudia_server.{claudia_server._WHERE[name]}")
        assert getattr(claudia_server, name) is getattr(module, name), name


def test_the_main_server_loads_no_file_formats_before_a_file_is_read():
    """They are most of what starting a server costs (0.9 of 1.6 s, 2026-12-04): a desktop window waits for it."""
    assert sorted(packages_loaded_by("claudia_server.cli") & set(FILE_FORMATS)) == []


def test_the_app_of_each_format_is_known_without_loading_the_formats():
    from claudia_server.formats import FORMAT_APPS
    from claudia_server.office_formats import FORMATS

    assert {fmt: office.app for fmt, office in FORMATS.items()} == FORMAT_APPS
