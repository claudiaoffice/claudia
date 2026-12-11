"""Computes, the workbook app, as the server hosts it (E11.13)."""

from __future__ import annotations

from ..spec import AiRights, AppSpec

SPEC = AppSpec(
    name="computes",
    model="claudia_computes.model:WorkbookModel",
    methods="claudia_server.apps.computes.methods:computes_methods",
    methods_with="claudia_server.apps.computes.methods:computes_methods_with",
    formats=("xlsx", "ods"),
    lens="claudia_server.apps.computes.lens:WorkbookLens",
    stand_in="claudia_server.apps.computes.standin:ScriptedEngine",
    # No way to propose yet (E7.8): for a person who chose *propose* it writes nothing until she switches to *act*.
    ai=AiRights(writes=("set_cells", "add_sheet", "structure", "resize_lines", "search_replace")),
    # Only a workbook has heavy formulas (D37, D1314, D1884); the dispatcher loads claudia_computes.
    heavy_dispatch="claudia_server.heavy_dispatch:HeavyDispatcher",
)

__all__ = ["SPEC"]
