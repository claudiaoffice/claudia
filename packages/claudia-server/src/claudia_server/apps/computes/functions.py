"""The function catalogue and the help on one function, in the language of the request."""

from __future__ import annotations

from functools import lru_cache

from claudia_computes import (
    FunctionHelp,
    function_catalog,
    get_function,
    search_functions,
)
from claudia_computes.names import PURPOSES, key_of  # noqa: F401

from ...i18n import msg, translate
from ...protocol import Effect, MethodTable, RequestError


@lru_cache(maxsize=8)
def _catalog_in(locale: str) -> list[FunctionHelp]:
    """The function catalog with its words in the language of ``locale`` (English where there is no translation);
    built once per language, since it is the same for every document and every window."""
    return [entry.translated(lambda text: translate(text, locale)) for entry in function_catalog()]


def _function_summary(entry) -> dict:
    return {"name": entry.name, "signature": entry.signature, "tooltip": entry.tooltip}


def add_function_methods(table: MethodTable) -> None:
    """Register the methods of ``functions`` and ``function_help`` on computes' method table."""

    @table.method("functions", 'query:str=""', effect=Effect.READ)
    def _functions(ctx, *, query):
        """Every cell function whose name or description mentions `query` (case-insensitive), closest name match
        first; every function, alphabetically, if `query` is blank (E13.5/E13.6: the searchable function list). Each
        result is `{name, signature, tooltip}`; fetch the full help text with `function_help`. The descriptions are in
        the language of the connection where they have been translated (E13.8), English where not."""
        return [_function_summary(entry) for entry in search_functions(query, _catalog_in(ctx.locale))]

    @table.method("function_help", "name:str", effect=Effect.READ)
    def _function_help(ctx, *, name):
        """One function's full help text, by the name a `functions` result gave (while typing, the formula bar asks
        for this itself: E13.5's "in context" is the signature and a short example shown as you type). In the language
        of the connection where it has been translated, English where not."""
        entry = get_function(name, _catalog_in(ctx.locale))
        if entry is None:
            raise RequestError("command_error", msg("no function named {name!r}", name=name))
        return {"name": entry.name, "signature": entry.signature, "tooltip": entry.tooltip, "help": entry.help}
