"""What the forkserver of document processes loads (E3.15, D1880); what a process then costs is guarded in
``test_document_process_performance.py``."""

import multiprocessing

import pytest

from claudia_server.document_process import FREEZE, SERVER_MODULES, document_processes, preload_for
from claudia_server.suite import APP_MODELS


def test_the_freeze_comes_after_everything_it_is_to_freeze():
    """``gc.freeze`` only spares what was loaded before it: a module loaded after it would be collected, and copied,
    in every document process."""
    assert preload_for(APP_MODELS.values())[-1] == FREEZE


def test_the_server_and_each_apps_model_are_loaded_once():
    preload = preload_for(["claudia_composes:TextModel", "claudia_composes:TextModel", "claudia_creates:SlideModel"])
    assert preload == [*SERVER_MODULES, "claudia_composes", "claudia_creates", FREEZE]


@pytest.mark.skipif("forkserver" not in multiprocessing.get_all_start_methods(), reason="Windows has no forkserver")
def test_the_context_forks_from_a_forkserver_that_loads_the_apps(monkeypatch):
    """Recorded, not set: the preload is global to the process, and other tests start pools from the forkserver."""
    asked = []
    forkserver = type(multiprocessing.get_context("forkserver"))
    monkeypatch.setattr(forkserver, "set_forkserver_preload", lambda _self, modules: asked.append(modules))
    context = document_processes(APP_MODELS.values())
    assert context.get_start_method() == "forkserver"
    assert asked == [preload_for(APP_MODELS.values())]
