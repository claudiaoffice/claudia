"""Composes, the text app, as the server hosts it (E11.13)."""

from __future__ import annotations

from ..spec import AiRights, AppSpec

#: The methods that change a table. The ai may call them: a table is read by ids, not by counting, so a model can work
#: in it; they are changes, so in *propose* mode it makes none of them (E9.32).
TABLE_METHODS = (
    "add_table",
    "remove_table",
    "set_entries",
    "insert_rows",
    "delete_rows",
    "move_rows",
    "sort_rows",
    "insert_columns",
    "delete_columns",
    "move_columns",
    "set_column",
    "set_table_options",
    "merge_cells",
    "split_cell",
)

SPEC = AppSpec(
    name="composes",
    model="claudia_composes:TextModel",
    methods="claudia_server.apps.composes.methods:composes_methods",
    methods_with="claudia_server.apps.composes.methods:composes_methods_with",
    formats=("docx", "odt"),
    lens="claudia_server.apps.composes.lens:DocumentLens",
    stand_in="claudia_server.apps.composes.standin:TextEngine",
    # D640: as in the other apps, the words and the paragraph styles; ``propose`` for what it can only remark on.
    # D681: a model quotes words instead (``replace_words``, ``propose_words``) and adds paragraphs; ``replace_text``
    # and ``propose`` (offsets) are the stand-in's and never described to a model. E9.32: tables, by the ids of their
    # rows and columns; a change of a box is ``replace_words`` with the box's id. Composes' proposals *are* its
    # propose mode (D262).
    ai=AiRights(
        writes=(
            "propose",
            "replace_text",
            "set_style",
            "propose_words",
            "replace_words",
            "add_paragraphs",
            *TABLE_METHODS,
        ),
        proposes=("propose", "propose_words"),
        not_told=("propose", "replace_text"),
    ),
    wears_glasses=True,
)

__all__ = ["SPEC", "TABLE_METHODS"]
