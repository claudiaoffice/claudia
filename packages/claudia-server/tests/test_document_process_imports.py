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
    loaded = packages_loaded_by("claudia_server.hub", f"claudia_server.apps.{app}.methods")
    assert sorted(loaded & {*WEB_SERVER, *FILE_FORMATS}) == []


@pytest.mark.parametrize("app", sorted(APPS))
def test_a_document_of_one_app_loads_rendering_and_search_patterns_when_they_are_asked_for(app):
    loaded = packages_loaded_by("claudia_server.hub", f"claudia_server.apps.{app}.methods")
    assert sorted(loaded & set(ON_DEMAND)) == []


def test_the_document_process_itself_loads_neither_the_web_server_nor_the_file_formats_nor_the_renderers():
    """What runs a document process (S3, #707) adds nothing of the main process's to what its app loads."""
    loaded = packages_loaded_by("claudia_server.document_side", "claudia_server.document_plan", "claudia_server.hub")
    assert sorted(loaded & {*WEB_SERVER, *FILE_FORMATS, *ON_DEMAND, *APPS.values()}) == []


def test_the_hub_loads_no_app():
    """Each app is its document process's own choice: the hub alone loads none of them."""
    assert sorted(packages_loaded_by("claudia_server.hub") & set(APPS.values())) == []


def test_the_specs_of_the_apps_load_no_app():
    """The hub asks a document's spec what it needs (heavy formulas, glasses) while a text's process must not load
    computes (#705): a spec names its app's parts without importing them (E11.13)."""
    assert sorted(packages_loaded_by("claudia_server.hub", "claudia_server.apps") & set(APPS.values())) == []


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


def test_a_document_has_a_file_made_without_loading_the_file_formats():
    """An export runs in the document's worker (D1882): the document process only hands it the job and wraps the
    file for the wire, so after its first export it is no larger than before (it grew by 26-33 MB, #747)."""
    code = (
        "import asyncio, json, sys\n"
        "from claudia_office_io import Exported, ExportJob\n"
        "from claudia_server import office_export\n"
        "class Worker:\n"
        "    async def snapshot(self, kind, fn, *args):\n"
        "        sent.append(f'{fn.__module__}.{fn.__qualname__}')\n"
        "        return Exported(b'file', ())\n"
        "sent = []\n"
        "answer = asyncio.run(office_export._made(Worker(), 'docx', ExportJob(state={}), None))\n"
        "print(json.dumps([sorted(sys.modules), sent, answer['content_type']]))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    modules, sent, content_type = json.loads(done.stdout)
    assert sorted({name.partition(".")[0] for name in modules} & set(FILE_FORMATS)) == []
    assert "claudia_server.office_formats" not in modules
    assert sent == ["claudia_server.office_export.export_in_worker"]
    assert content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def test_the_media_type_of_each_format_is_known_without_loading_the_formats():
    from claudia_server.formats import CONTENT_TYPES
    from claudia_server.office_formats import FORMATS

    assert {fmt: office.content_type for fmt, office in FORMATS.items()} == CONTENT_TYPES


def test_what_a_text_s_export_is_asked_for_is_described_without_loading_its_file_formats():
    """The text app's ``export_office`` and ``export_options`` describe the export (``TextOptions``, ``export_info``,
    ``Annotations``) in the document process; the writers of docx and odt load in the worker only (#747: a text's
    document process grew by 17 MB after its first export when they loaded there)."""
    code = (
        "import json, sys\n"
        "from claudia_composes_io import Annotations, TextOptions, export_info\n"
        "print(json.dumps(sorted(sys.modules)))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    modules = json.loads(done.stdout)
    assert sorted({name.partition(".")[0] for name in modules} & (set(FILE_FORMATS) - {"claudia_composes_io"})) == []
    assert [name for name in modules if name.startswith(("claudia_composes_io.docx", "claudia_composes_io.odt"))] == []
