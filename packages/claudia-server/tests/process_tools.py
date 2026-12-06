"""Killing, stopping and finding processes in the tests of document processes, the same on every system (E3.15,
#746, D1965). Windows has no SIGKILL and no SIGSTOP, and no ``/proc``: there a process is ended with
``TerminateProcess`` (what ``os.kill`` does with any signal but the console's), stopped with ``NtSuspendProcess``, and
found through ``Win32_Process``."""

import os
import signal
import subprocess
import sys

WINDOWS = sys.platform == "win32"


#: How the supervisor names the end of a process :func:`kill` ended (``RunningDocument.how``): Windows has no signals,
#: and a process ended with ``TerminateProcess`` has the code it was given.
KILLED = f"exit code {int(signal.SIGTERM)}" if WINDOWS else "signal SIGKILL"


def kill(pid: int) -> None:
    """End ``pid`` at once, as SIGKILL does: nothing of it runs any more."""
    os.kill(pid, signal.SIGTERM if WINDOWS else signal.SIGKILL)


def crash(pid: int) -> None:
    """End ``pid`` as a fault in a C library would: SIGSEGV, or on Windows an end with that code."""
    os.kill(pid, signal.SIGSEGV)


def stop(pid: int) -> None:
    """Stop ``pid`` without ending it: it reads nothing and answers nothing (SIGSTOP, or a suspended process)."""
    if not WINDOWS:
        os.kill(pid, signal.SIGSTOP)
        return
    import ctypes  # noqa: PLC0415 - Windows only

    process = ctypes.windll.kernel32.OpenProcess(0x0800, False, pid)  # PROCESS_SUSPEND_RESUME
    try:
        ctypes.windll.ntdll.NtSuspendProcess(process)
    finally:
        ctypes.windll.kernel32.CloseHandle(process)


def alive(pid: int) -> bool:
    """Whether ``pid`` still runs (on Windows ``os.kill(pid, 0)`` would end it)."""
    if WINDOWS:
        import ctypes  # noqa: PLC0415 - Windows only

        process = ctypes.windll.kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not process:
            return False
        try:
            return ctypes.windll.kernel32.WaitForSingleObject(process, 0) == 0x102  # WAIT_TIMEOUT: still running
        finally:
            ctypes.windll.kernel32.CloseHandle(process)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def children() -> dict[int, list[int]]:
    """Every process's children, by its pid."""
    found: dict[int, list[int]] = {}
    if WINDOWS:
        listed = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                'Get-CimInstance Win32_Process | ForEach-Object { "$($_.ProcessId) $($_.ParentProcessId)" }',
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    else:
        listed = subprocess.run(["ps", "-Ao", "pid=,ppid="], capture_output=True, text=True, check=True).stdout
    for line in listed.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            found.setdefault(int(parts[1]), []).append(int(parts[0]))
    return found


#: Whether document processes, and their workers, are forked from the server's forkserver (D1966).
FORKED = "forkserver" in __import__("multiprocessing").get_all_start_methods()


def worker_of(running) -> list[int]:  # noqa: ANN001 - document_host.RunningDocument
    """The pids of a document's worker. Where processes are forked the main process starts it from the server's
    forkserver and knows it until the document process lets go of it, also once it found it dead (D1966); where they
    are spawned (Windows) it is the document process's child."""
    if FORKED:
        return running.worker_pids()
    return children().get(running.process.pid, [])
