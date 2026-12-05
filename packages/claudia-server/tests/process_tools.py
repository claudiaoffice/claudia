"""Killing, stopping and finding processes in the tests of document processes, the same on every system (E3.15,
#746, D1925). Windows has no SIGKILL and no SIGSTOP, and no ``/proc``: there a process is ended with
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


def worker_of(document_process: int) -> list[int]:
    """The pids of a document's worker. Where processes are forked it is a grandchild of the document process (its
    child is the forkserver the worker is forked from); where they are spawned (Windows) it is a child."""
    found = children()
    kids = found.get(document_process, [])
    if WINDOWS:
        return kids
    return [grand for child in kids for grand in found.get(child, [])]
