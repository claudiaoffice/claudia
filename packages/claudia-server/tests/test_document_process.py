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


#: A program that starts a document process and ends without ending it: what a server does that stops without its
#: lifespan (a test client used without ``with``, #746). It prints the process's pid.
_FORGETFUL = """
import multiprocessing
from claudia_server.document_process import start
process, link = start(multiprocessing.get_context("spawn"), (), "claudia-forgotten")
print(process.pid, flush=True)
"""


def test_a_server_that_ends_without_ending_its_document_processes_still_ends_and_takes_them_with_it():
    """``multiprocessing`` waits at exit for every process it started, and a document process waits for its link to
    close: the two would wait for each other for ever (#746). Spawned, as on Windows."""
    import subprocess  # noqa: PLC0415
    import sys  # noqa: PLC0415

    from process_tools import alive, kill  # noqa: PLC0415

    program = subprocess.Popen([sys.executable, "-c", _FORGETFUL], stdout=subprocess.PIPE, text=True)
    pid = int(program.stdout.readline())  # type: ignore[union-attr]
    try:
        program.wait(timeout=60)
    except subprocess.TimeoutExpired:
        program.kill()
        kill(pid)
        raise
    finally:
        program.stdout.close()  # type: ignore[union-attr]
    assert program.returncode == 0
    assert not alive(pid)
