"""A file opened in LibreOffice and saved again, for the tests that ask a real office program what it makes of ours
(E10.32): the one way the tests run ``soffice``.

A test that needs it is skipped, saying why, where LibreOffice is not installed; CI's ``odf`` job and a developer's
machine have it. Each run has a profile of its own in the folder it is given, so that runs side by side, or beside a
LibreOffice somebody has open, do not wait for each other.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

#: How long one conversion may take: the first run of a fresh profile is the slow one.
TIMEOUT_SECONDS = 180


def round_trip(data: bytes, name: str, to: str, folder: Path) -> bytes:
    """``data``, a file called ``name`` (its suffix says what it is: ``chart.xlsx``), opened in headless LibreOffice and
    saved as ``to`` (``"odt"``, ``"pdf"``, ``"csv"``, or with a filter: ``"xlsx:Calc MS Excel 2007 XML"``); the bytes
    LibreOffice wrote. ``folder`` holds the run (made when missing). Skips the calling test where there is no
    ``soffice``; raises :class:`subprocess.CalledProcessError` when it fails and :class:`RuntimeError` when it ends
    without writing the file."""
    soffice = shutil.which("soffice")
    if soffice is None:
        import pytest  # (only the tests call this: a runtime of the library does not need pytest)

        pytest.skip("LibreOffice (soffice) is not installed")
    given, written = folder / "in", folder / "out"
    given.mkdir(parents=True, exist_ok=True)
    (given / name).write_bytes(data)
    subprocess.run(
        [
            soffice,
            "--headless",
            f"-env:UserInstallation={(folder / 'profile').resolve().as_uri()}",
            "--convert-to",
            to,
            "--outdir",
            str(written),
            str(given / name),
        ],
        check=True,
        capture_output=True,
        timeout=TIMEOUT_SECONDS,
    )
    result = written / f"{Path(name).stem}.{to.split(':')[0]}"
    if not result.exists():
        raise RuntimeError(f"LibreOffice ended without writing {result.name}")
    return result.read_bytes()
