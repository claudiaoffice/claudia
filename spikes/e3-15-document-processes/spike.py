"""Spike E3.15 S1 (#705): what one document process costs on this computer, started by spawn or by a forkserver.

Throwaway. Run from the repository's root (see README.md next to this file):

    uv run --with psutil python spikes/e3-15-document-processes/spike.py

It measures, for each app and each way of starting a process this system offers, how long a new document process
takes until its document is open, and how much memory it holds of its own (USS: what ending it gives back) after a
full garbage collection. Then it starts a burst of document processes at once, to see that all of them come up.
It prints a table and writes the numbers to results/<system>-<machine>-<date>.json.

Only the standard library is imported at the top: under spawn every child imports this file again, and whatever it
imported would be counted as the child's own.
"""

import asyncio
import gc
import json
import multiprocessing as mp
import os
import platform
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPEATS = 5
BURST = 20
READY_TIMEOUT_S = 120
APPS = ("composes", "computes", "creates")


# -- the document process ---------------------------------------------------------------------------------------------
def host_one_document(app, ready, stop):
    """Open a new document of ``app`` in a hub of its own, collect, say so on ``ready``, wait for ``stop``."""
    asyncio.run(_host(app, ready, stop))


async def _host(app, ready, stop):
    import importlib

    from claudia_server.apps import methods_for
    from claudia_server.hub import Hub, MemoryProvider
    from claudia_server.suite import APP_MODELS

    module, _, name = APP_MODELS[app].partition(":")
    model = getattr(importlib.import_module(module), name)
    hub = Hub(MemoryProvider(model), methods=methods_for(model))
    await hub.open("measured", create=True)
    gc.collect()
    ready.send(True)
    await asyncio.to_thread(stop.recv)
    await hub.stop()


# -- one configuration, in a process of its own (the forkserver's preload is global to a process) ------------------
def _context(method, freeze):
    context = mp.get_context(method)
    if method == "forkserver":
        from claudia_server.document_process import FREEZE, preload_for
        from claudia_server.suite import APP_MODELS

        preload = preload_for(APP_MODELS.values())
        context.set_forkserver_preload(preload if freeze else [m for m in preload if m != FREEZE])
    return context


def _start(context, app):
    ready_in, ready_out = context.Pipe(duplex=False)
    stop_in, stop_out = context.Pipe(duplex=False)
    process = context.Process(target=host_one_document, args=(app, ready_out, stop_in))
    started = time.perf_counter()
    process.start()
    return process, ready_in, stop_out, started


def _wait(process, ready_in):
    if not ready_in.poll(READY_TIMEOUT_S):
        raise RuntimeError(f"no answer within {READY_TIMEOUT_S} s (exit code {process.exitcode})")
    ready_in.recv()


def _own_memory_mb(pid):
    """The memory only ``pid`` holds: USS where psutil may read it; on macOS, where that needs root even for a child
    of one's own, the physical footprint (what Activity Monitor shows as Memory), which counts no shared page either."""
    import psutil

    try:
        return psutil.Process(pid).memory_full_info().uss / 2**20
    except psutil.AccessDenied:
        if sys.platform != "darwin":
            raise
        return _footprint_mb(pid)


def _footprint_mb(pid):
    """macOS: ``proc_pid_rusage`` (``RUSAGE_INFO_V2``), allowed for one's own processes without root.

    The struct begins with a 16-byte uuid, then 64-bit counters: user and system time, two wakeup counts, page-ins,
    wired size, resident size, physical footprint, and more. The resident size is checked against psutil's, so that a
    wrong reading of the struct shows instead of passing for a number."""
    import ctypes
    import ctypes.util

    import psutil

    libproc = ctypes.CDLL(ctypes.util.find_library("proc") or "/usr/lib/libproc.dylib", use_errno=True)
    counters = (ctypes.c_uint64 * 64)()  # larger than the struct, whatever its version adds at the end
    if libproc.proc_pid_rusage(pid, 2, ctypes.byref(counters)) != 0:
        raise OSError(ctypes.get_errno(), f"proc_pid_rusage({pid}) failed")
    resident, footprint = counters[2 + 6], counters[2 + 7]
    psutil_resident = psutil.Process(pid).memory_info().rss
    if not 0.8 < resident / psutil_resident < 1.25:
        raise RuntimeError(f"proc_pid_rusage read wrongly: resident {resident} against psutil's {psutil_resident}")
    return footprint / 2**20


def _stop(process, stop_out):
    stop_out.send(True)
    process.join(30)
    if process.is_alive():
        process.kill()


def measure_one(method, freeze, app):
    """Open ``REPEATS`` document processes of ``app`` one after the other; the first start is reported apart."""
    context = _context(method, freeze)
    runs = []
    for i in range(REPEATS + 1):
        process, ready_in, stop_out, started = _start(context, app)
        try:
            _wait(process, ready_in)
            took = (time.perf_counter() - started) * 1000
            runs.append({"open_ms": took, "own_mb": _own_memory_mb(process.pid), "first": i == 0})
        finally:
            _stop(process, stop_out)
    return runs


def measure_burst(method, freeze, count):
    """Start ``count`` composes document processes at once; how long until all are open, and their memory together."""
    context = _context(method, freeze)
    process, ready_in, stop_out, _ = _start(context, "composes")  # start the forkserver first, as a server would
    _wait(process, ready_in)
    _stop(process, stop_out)
    started = time.perf_counter()
    children = [_start(context, "composes") for _ in range(count)]
    failed = 0
    for process, ready_in, _, _ in children:
        try:
            _wait(process, ready_in)
        except RuntimeError:
            failed += 1
    took = (time.perf_counter() - started) * 1000
    own = sum(_own_memory_mb(p.pid) for p, *_ in children if p.is_alive())
    for process, _, stop_out, _ in children:
        if process.is_alive():
            _stop(process, stop_out)
    return {"count": count, "failed": failed, "all_open_ms": took, "own_mb_together": own}


# -- the driver -------------------------------------------------------------------------------------------------------
def configurations():
    methods = mp.get_all_start_methods()
    found = [("spawn", False)]
    if "forkserver" in methods:
        found += [("forkserver", False), ("forkserver", True)]
    return found


def _run_child(*words):
    done = subprocess.run(
        [sys.executable, __file__, *words], capture_output=True, text=True, cwd=Path.cwd(), timeout=1800, check=False
    )
    if done.returncode != 0:
        return {"error": done.stderr.strip().splitlines()[-1:] or [f"exit code {done.returncode}"]}
    return json.loads(done.stdout.strip().splitlines()[-1])


def _system():
    import psutil

    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "cpus": psutil.cpu_count(),
        "memory_gb": round(psutil.virtual_memory().total / 2**30, 1),
        "start_methods": mp.get_all_start_methods(),
        "default_start_method": mp.get_start_method(),
        "own_memory": "physical footprint" if sys.platform == "darwin" else "USS",
    }


def _row(label, runs):
    later = [r for r in runs if not r["first"]]
    first = next(r for r in runs if r["first"])
    opens = [r["open_ms"] for r in later]
    owns = [r["own_mb"] for r in later]
    return (
        f"| {label} | {first['open_ms']:.0f} | {min(opens):.0f}-{max(opens):.0f}"
        f" (median {statistics.median(opens):.0f}) | {min(owns):.1f}-{max(owns):.1f} |"
    )


def drive():
    results = {"system": _system(), "when": datetime.now(UTC).isoformat(timespec="seconds"), "runs": {}}
    run_label = os.environ.get("SPIKE_LABEL", "")
    print(f"# Document processes on {results['system']['platform']} ({results['system']['machine']}) {run_label}\n")
    print("| Started by, app | First start (ms) | Later starts (ms) | Own memory (MB) |\n|---|---|---|---|")
    for method, freeze in configurations():
        for app in APPS:
            label = f"{method}{' + gc.freeze' if freeze else ''}, {app}"
            runs = _run_child("one", method, str(int(freeze)), app)
            results["runs"][label] = runs
            print(f"| {label} | error: {runs['error']} | | |" if "error" in runs else _row(label, runs), flush=True)
    best = configurations()[-1]
    burst = _run_child("burst", best[0], str(int(best[1])), str(BURST))
    results["burst"] = {"method": best[0], "freeze": best[1], **burst}
    print(f"\nBurst of {BURST} composes processes ({best[0]}{' + gc.freeze' if best[1] else ''}): {burst}")
    results["label"] = run_label  # tells two runs on one machine apart, such as with and without Defender
    name = "-".join(filter(None, [platform.system().lower(), platform.machine(), run_label, results["when"][:10]]))
    out = HERE / "results" / f"{name}.json"
    out.write_text(json.dumps(results, indent=2) + "\n")
    print(f"\nWritten: {out.relative_to(Path.cwd()) if out.is_relative_to(Path.cwd()) else out}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "one":
        print(json.dumps(measure_one(sys.argv[2], sys.argv[3] == "1", sys.argv[4])))
    elif len(sys.argv) > 1 and sys.argv[1] == "burst":
        print(json.dumps(measure_burst(sys.argv[2], sys.argv[3] == "1", int(sys.argv[4]))))
    else:
        drive()
