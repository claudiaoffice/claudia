"""Creates' answer while its server has no language model (E7.9, D265)."""

from __future__ import annotations

from ...ai import AiTurn, Say, Task

NO_MODEL = (
    "There is no language model on this server, so I cannot work on slides yet. Whoever runs the server can give me "
    "one: start it with --ai-model-dir MODEL_DIR (./start.sh creates --ai), or choose a model on the AI page of the "
    "server settings."
)


class NoModelEngine:
    """There is no scripted stand-in for slides (D265), but ``@ai`` must say why nothing happens instead of failing
    with "ai is not here"."""

    def plan(self, task: Task) -> list[AiTurn]:
        """The one answer, whatever was asked."""
        return [Say(NO_MODEL)]


__all__ = ["NO_MODEL", "NoModelEngine"]
