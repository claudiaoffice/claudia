"""What the Documents page of the server settings shows (E3.15 S8, #711; mock e3-15-s8-documents-1-page): what the
server keeps, and what runs now.

*Kept* counts each app's documents with their size on disk and when the last one changed, names the largest, and
says how much of the disk is free. *In use* lists the process of each open document: the people in it, whether it
runs, waits for somebody coming in or is idle, the memory it holds and how often it died in the last five minutes; and
the documents the supervisor holds closed (D1886, D1896). A server whose documents run in its own process has no
processes to list, and says so.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .process_memory import resident_bytes

if TYPE_CHECKING:
    from .document_host import DocumentProcesses, RunningDocument
    from .suite import Suite

#: How many of the largest documents the page names.
LARGEST = 3


def kept(suite: Suite) -> dict:
    """What the server keeps: ``{documents, max_documents, bytes, apps, largest, disk}``."""
    apps, everything = [], []
    disk = None
    for module in suite:
        listing = module.hub.listing()
        sizes = module.hub.sizes()
        apps.append(
            {
                "app": module.app,
                "documents": len(listing),
                "bytes": sum(sizes.get(entry["id"], 0) for entry in listing),
                "modified": max((entry["modified"] for entry in listing), default=None),
            }
        )
        everything += [{"app": module.app, "id": entry["id"], "bytes": sizes.get(entry["id"], 0)} for entry in listing]
        disk = disk or module.hub.disk()
    largest = sorted((e for e in everything if e["bytes"]), key=lambda e: (-e["bytes"], e["app"], e["id"]))[:LARGEST]
    return {
        "documents": len(everything),
        "max_documents": suite.max_documents,
        "bytes": sum(entry["bytes"] for entry in apps),
        "apps": apps,
        "largest": largest,
        "disk": None if disk is None else {"free": disk[0], "total": disk[1]},
    }


def in_use(suite: Suite) -> dict:
    """What runs now: ``{separate, documents, held, memory, most_open}``; ``separate`` says whether documents run in
    processes of their own."""
    processes: DocumentProcesses | None = getattr(suite.first, "processes", None)
    supervisor = suite.supervisor
    held = [] if supervisor is None else supervisor.held()
    found = {
        "separate": processes is not None,
        "documents": [],
        "held": [{"app": h.app, "id": h.doc_id, "since": h.since, "last_end": h.last_end} for h in held],
        "memory": None,
        "most_open": suite.most_open_documents,
    }
    if processes is None:
        return found
    rows = [_row(processes, running) for running in processes.all()]
    found["documents"] = sorted(rows, key=lambda row: (row["app"], row["id"]))
    found["memory"] = None if resident_bytes([]) is None else sum(row["memory"] or 0 for row in rows)
    return found


def _row(processes: DocumentProcesses, running: RunningDocument) -> dict:
    if running.sessions:
        state = "running"
    elif running.entering:
        state = "starting"
    else:
        state = "idle"
    return {
        "app": running.app,
        "id": running.doc_id,
        "people": len(running.people),
        "state": state,
        "idle_seconds": round(processes.clock() - running.last_used) if state == "idle" else None,
        "memory": resident_bytes(pid for pid in (running.process.pid, *running.worker_pids()) if pid is not None),
        "deaths": processes.supervisor.deaths(running.app, running.doc_id),
    }
