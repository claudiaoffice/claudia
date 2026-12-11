"""The start of ``claudia-server.exe``: ``python -m claudia_server`` for a program that has no ``python`` (D740).

The server runs its slow work in a pool of processes (``claudia_server.workers``). On Windows a pool starts its workers
by running this very program again with ``--multiprocessing-fork`` and a few more words; ``freeze_support`` is what
answers those words and sends such a process to its work instead of starting a second server.

The same program is the AI server when its first argument is ``--ai-server`` (D1970): the main process starts it so,
as it starts ``python -m claudia_ai.server`` where there is a ``python``.
"""

import multiprocessing
import sys

if __name__ == "__main__":
    multiprocessing.freeze_support()
    if sys.argv[1:2] == ["--ai-server"]:  # claudia_server.ai_server_runner.AI_SERVER_FLAG
        from claudia_ai.server import main as ai_server

        sys.exit(ai_server(sys.argv[2:]))
    from claudia_server.cli import main

    sys.exit(main())
