"""The installers' check of a running server (``packaging/smoke_server.py``, D742) speaks the server's protocol version.

It runs with no project (``uv run --no-project``), so it cannot import the server and names the version itself. A server
refuses a hello whose version it does not speak (D2163), so a stale number fails every installer test for a reason
that has nothing to do with the installer; this test fails first, here.
"""

import ast
from pathlib import Path

from claudia_server.protocol import PROTOCOL_VERSION

SMOKE = Path(__file__).resolve().parent.parent / "packaging" / "smoke_server.py"


def test_the_smoke_check_speaks_the_servers_protocol_version():
    module = ast.parse(SMOKE.read_text(encoding="utf-8"))
    named = {
        target.id: node.value
        for node in module.body
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    assert ast.literal_eval(named["PROTOCOL"]) == PROTOCOL_VERSION
