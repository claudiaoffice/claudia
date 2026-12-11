"""Creates, the presentation app, as the server hosts it (E11.13)."""

from __future__ import annotations

from ..spec import AiRights, AppSpec

SPEC = AppSpec(
    name="creates",
    model="claudia_creates:SlideModel",
    methods="claudia_server.apps.creates.methods:creates_methods",
    methods_with="claudia_server.apps.creates.methods:creates_methods_with",
    formats=("pptx", "odp"),
    lens="claudia_server.apps.creates.lens:SlideLens",
    stand_in="claudia_server.apps.creates.standin:NoModelEngine",
    # D265: slides and the objects that need no binary data, their words and their words' style; D342: the speaker
    # notes. Not images, export, snapping or rotation to begin with, and not the planned times (people plan). No way
    # to propose yet (E7.8).
    ai=AiRights(
        writes=(
            "add_slide",
            "set_slide_notes",
            "add_object",
            "set_text",
            "set_paragraph_style",
            "move_object",
            "resize_object",
            "remove_object",
        ),
    ),
    shape_folders=True,
)

__all__ = ["SPEC"]
