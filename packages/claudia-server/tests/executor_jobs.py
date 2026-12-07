"""Jobs for the tests of the ``DocumentExecutor`` (E3.15 S5, #709): plain functions in a module of their own, so that a
worker process finds them by name."""

import os
import time
from pathlib import Path


def add(a: int, b: int) -> int:
    return a + b


def pid() -> int:
    return os.getpid()


def wait_for(path: str, seconds: float = 20.0) -> str:
    """Return once ``path`` exists (a test lets the job finish by making it), or after ``seconds``."""
    deadline = time.monotonic() + seconds
    while not Path(path).exists() and time.monotonic() < deadline:
        time.sleep(0.01)  # a job that runs as long as a test wants: the pace of a poll, not a wait for a result
    return "done"


def crash() -> None:
    os._exit(9)
