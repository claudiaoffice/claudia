"""What document processes cost on this computer (E3.15, D1880, #747): a server as the desktop apps start it, one
document of each app opened in turn, every process of the server with its memory, and each document's first and
second heavy job (``export_office``, which runs in the document's worker).

    uv run python scripts/measure_document_processes.py [--keep]

It starts ``python -m claudia_server`` with a folder of its own under a temporary directory, so document processes run
(forked from a forkserver on Linux and macOS, spawned with one started ahead on Windows), and prints what it measured.
Nothing is checked: the numbers are for the implementation note (``e3-15-crash-isolation.md``), not a gate.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from websockets.sync.client import connect

from claudia_server.protocol import PROTOCOL_VERSION

PASSWORD = "Measure-Passw0rd-1"  # nothing secret: a throw-away server in a temporary folder
FORMATS = {"composes": "docx", "computes": "xlsx", "creates": "pptx"}
WINDOWS = sys.platform == "win32"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def wait_for(base: str, server: subprocess.Popen, seconds: float = 120) -> float:
    """How long the server took to answer ``/api/health``."""
    start = time.perf_counter()
    while time.perf_counter() - start < seconds:
        if server.poll() is not None:
            raise RuntimeError(f"the server ended with exit code {server.returncode}")
        try:
            with urllib.request.urlopen(f"{base}/api/health", timeout=2):
                return time.perf_counter() - start
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"the server did not answer within {seconds:g} s")


def call(ws, number: int, method: str, **params) -> dict:
    ws.send(json.dumps({"id": number, "method": method, "params": params}))
    while True:
        frame = json.loads(ws.recv(timeout=300))
        if frame.get("id") == number:
            if not frame.get("ok"):
                raise RuntimeError(f"{method} failed: {frame.get('error')}")
            return frame.get("result")


def processes() -> dict[int, tuple[int, float]]:
    """Every process of this computer: its parent and the memory only it holds, in MB (Linux: its private pages;
    Windows: its private bytes; elsewhere: its resident set)."""
    found: dict[int, tuple[int, float]] = {}
    if WINDOWS:
        script = (
            "Get-CimInstance Win32_Process | ForEach-Object "
            '{ "$($_.ProcessId) $($_.ParentProcessId) $($_.PrivatePageCount)" }'
        )
        listed = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, check=True
        )
        for line in listed.stdout.splitlines():
            parts = line.split()
            if len(parts) == 3 and all(part.isdigit() for part in parts):
                found[int(parts[0])] = (int(parts[1]), int(parts[2]) / 2**20)
        return found
    listed = subprocess.run(["ps", "-Ao", "pid=,ppid=,rss="], capture_output=True, text=True, check=True)
    for line in listed.stdout.splitlines():
        pid, ppid, rss = (int(part) for part in line.split())
        found[pid] = (ppid, _private_mb(pid) if sys.platform == "linux" else rss / 1024)
    return found


def _private_mb(pid: int) -> float:
    fields: dict[str, int] = {}
    try:
        with open(f"/proc/{pid}/smaps_rollup") as rollup:
            for line in rollup:
                name, _, rest = line.partition(":")
                value = rest.split()
                if value and value[0].isdigit():
                    fields[name] = int(value[0])
    except OSError:
        return 0.0
    return (fields.get("Private_Clean", 0) + fields.get("Private_Dirty", 0)) / 1024


def tree(root: int) -> list[tuple[int, int, float]]:
    """``root`` and every process under it, as ``(pid, depth, memory)``."""
    table = processes()
    children: dict[int, list[int]] = {}
    for pid, (ppid, _) in table.items():
        children.setdefault(ppid, []).append(pid)
    found, stack = [], [(root, 0)]
    while stack:
        pid, depth = stack.pop()
        found.append((pid, depth, table.get(pid, (0, 0.0))[1]))
        stack.extend((child, depth + 1) for child in sorted(children.get(pid, []), reverse=True))
    return found


def show_tree(title: str, root: int) -> None:
    rows = tree(root)
    print(f"\n{title}: {len(rows)} processes, {sum(memory for _, _, memory in rows):.0f} MB of their own together")
    for pid, depth, memory in rows:
        print(f"  {'  ' * depth}{pid}: {memory:.1f} MB")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", action="store_true", help="keep the temporary folder")
    args = parser.parse_args(argv)
    folder = Path(tempfile.mkdtemp(prefix="claudia-measure-"))
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    command = [sys.executable, "-m", "claudia_server", "--host", "127.0.0.1", "--port", str(port), "--no-tls"]
    command += ["--dir", str(folder / "documents"), "--state-dir", str(folder / "state")]
    log = (folder / "server.log").open("w")
    server = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
    print(f"{sys.platform}, Python {sys.version.split()[0]}, {os.cpu_count()} CPUs")
    windows = contextlib.ExitStack()
    try:
        print(f"server answers after {wait_for(base, server):.2f} s")
        show_tree("idle server", server.pid)
        opened = {}
        for app in FORMATS:
            ws = windows.enter_context(connect(base.replace("http", "ws", 1) + f"/api/{app}/docs/measure/ws"))
            start = time.perf_counter()
            call(ws, 1, "hello", user="ann", password=PASSWORD, create=True, protocol=PROTOCOL_VERSION)
            opened[app] = (ws, time.perf_counter() - start)
            print(f"{app}: made and opened in {opened[app][1]:.2f} s (hashing its password included)")
        show_tree("three documents open", server.pid)
        for app, fmt in FORMATS.items():
            ws = opened[app][0]
            times = []
            for number in (2, 3):
                start = time.perf_counter()
                call(ws, number, "export_office", format=fmt)
                times.append(time.perf_counter() - start)
            print(f"{app}: first {fmt} export {times[0]:.2f} s (its worker starts), second {times[1]:.2f} s")
        show_tree("three documents open, each after two exports", server.pid)
    finally:
        windows.close()
        server.terminate()
        try:
            server.wait(timeout=30)
        except subprocess.TimeoutExpired:
            server.kill()
        log.close()
        print("\nthe server's report:")
        print("\n".join(line for line in (folder / "server.log").read_text().splitlines() if "process" in line))
        if not args.keep:
            import shutil  # noqa: PLC0415

            shutil.rmtree(folder, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
