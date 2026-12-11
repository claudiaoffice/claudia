"""The methods of the spreadsheet app (E3.1): ``computes_methods``, assembled from one module per feature (CODE-21).

``core_methods`` and what every app shares (styles, names of things, replay, what-if, the scrapbook, fonts, search and
replace, the language) come first; then computes' own features, each registered on the same table by its module:

* :mod:`.cells` — sheets and cells, the styles of cells, inserting and deleting rows and columns, their sizes, tracing;
* :mod:`.objects` — the objects of a workbook, on a cell of a sheet or on a slide, with their containers and shapes;
* :mod:`.charts` — charts and their definitions;
* :mod:`.names` — named ranges, tables and queries (E6.5);
* :mod:`.pivots` — pivot tables (E6.30);
* :mod:`.randomness` and :mod:`.outcomes` — random numbers and their outcomes (E6.22);
* :mod:`.print_setup` — printing (E6.19);
* :mod:`.functions` — the function catalogue and its help;
* :mod:`.export` — the workbook as an office file;
* :mod:`.search` — search and replace (E6.20).

Every write may carry the ``base`` revision of the client's view, as ``apply`` does. What the methods share about the
workbook of a request is in :mod:`.workbook`.
"""

from __future__ import annotations

from claudia_creates import ShapeLibrary

from ...document_fonts import add_fonts_in_document_methods
from ...printing import add_language_methods
from ...protocol import MethodTable, core_methods
from ...replay import add_replay_methods
from ...scrapbook_methods import add_scrapbook_methods
from ...style_targets import OBJECTS
from ...styles import add_style_methods
from ...thing_names import add_name_methods
from ...what_if import add_what_if_methods
from .cells import CellTargets, add_cell_methods, add_cell_style_methods, add_sheet_methods
from .charts import add_chart_definition_methods, add_chart_methods, add_chart_placing_methods
from .export import add_export_methods
from .functions import add_function_methods
from .names import add_query_methods, add_range_name_methods
from .objects import add_workbook_object_methods, add_workbook_shape_methods
from .outcomes import add_outcome_methods
from .pivots import add_pivot_methods, add_pivot_sql_methods
from .print_setup import add_print_methods
from .randomness import add_random_methods
from .search import add_search_methods
from .workbook import workbook_of

computes_methods = core_methods.extended()
# ``styles``, ``palette``, ``change_style``, ``rename_style``, ``check_css``, ``set_object_style`` and the one style
# API (``apply_style``, ``deviate``) are the same in every app (E1.10, D200); a workbook's targets are its floating
# objects and its cells. A workbook has no rule of its own about who may change them.
add_style_methods(computes_methods, targets=(OBJECTS, CellTargets()))
add_name_methods(computes_methods)
add_replay_methods(computes_methods)
add_what_if_methods(computes_methods)
add_scrapbook_methods(computes_methods)
add_fonts_in_document_methods(computes_methods)
add_search_methods(computes_methods, workbook=workbook_of)
add_language_methods(computes_methods)  # ``language`` and ``set_language``: the layout hyphenates by it (D915)
add_sheet_methods(computes_methods)
add_cell_methods(computes_methods)
add_cell_style_methods(computes_methods)
add_workbook_object_methods(computes_methods)
add_export_methods(computes_methods)
add_random_methods(computes_methods)
add_print_methods(computes_methods)
add_outcome_methods(computes_methods)
add_chart_methods(computes_methods)
add_chart_definition_methods(computes_methods)
add_chart_placing_methods(computes_methods)
add_function_methods(computes_methods)
add_range_name_methods(computes_methods)
add_query_methods(computes_methods)
add_pivot_methods(computes_methods)
add_pivot_sql_methods(computes_methods)
add_workbook_shape_methods(computes_methods, ShapeLibrary.load())


def computes_methods_with(library: ShapeLibrary) -> MethodTable:
    """The method table of workbooks on a server whose shape library is ``library``: the outlines a slide's shapes
    are drawn from."""
    table = computes_methods.extended()
    add_workbook_shape_methods(table, library)
    return table


__all__ = ["computes_methods", "computes_methods_with"]
