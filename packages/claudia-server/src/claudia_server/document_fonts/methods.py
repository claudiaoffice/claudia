"""The methods a window calls about its document's fonts: the Fonts… dialog's list and its steps, Add font… and Add to
server…, and the files the windows draw with (D1045, D1051–D1058)."""

from __future__ import annotations

import base64
import re
from typing import Any

from claudia_core import (
    MAX_KEPT_FONT_BYTES,
    MAX_KEPT_FONTS_BYTES,
    Command,
    KeepServerFonts,
    StyleBook,
    plan_replace_font,
)
from claudia_fonts import AddRefused

from ..font_getting import MAX_FAMILIES, FontGetter
from ..i18n import message_of, msg
from ..imported import import_of
from ..protocol import Context, Effect, Later, Limits, MethodTable, RequestError
from . import getting
from .adding import any_file_from_windows
from .fonts import DocumentFonts
from .here import file_view
from .rows import with_came_with, with_sources

_HASH = re.compile(r"[0-9a-f]{64}")
#: What a document may keep, as ``fonts_in_document`` tells the windows (they say it in words, D1048).
_LIMITS = {"font": MAX_KEPT_FONT_BYTES, "document": MAX_KEPT_FONTS_BYTES}


def _font_bytes(value: Any, limits: Limits) -> bytes:
    """base64 text of a font file"""
    # ``limits`` is unused: MethodTable.kind calls every parameter kind with them; a font's size is the check's to judge
    if not isinstance(value, str):
        raise ValueError("must be base64 text")
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, TypeError):
        raise ValueError("must be valid base64 text") from None


def add_fonts_in_document_methods(table: MethodTable) -> None:
    """Add the methods of a document's fonts to an app's method table: the Fonts… dialog's list and its steps, Add
    font… and Add to server…, and the files the windows draw with."""
    table.kind("font")(_font_bytes)
    _add_get_fonts(table)

    @table.method("fonts_in_document", effect=Effect.READ)
    def fonts_in_document(ctx: Context) -> dict:
        """Every font the document's styles ask for and what it is shown with here: `{checked, fonts, keep_server}`,
        `fonts` a list of `{family, status, written_with, here, stand_in, shown_with, screen_only, problem, used_by,
        on_server, stays_on_server, came_with}`. `status` is `as-written` (the files it was written with are here),
        `kept` (the document holds them itself), `other-version` (the family is here, other files), `stand-in` (not
        here, `stand_in` has its widths) or `missing` (`stand_in` is then the font of the style's list it is drawn in,
        whose widths differ, or `null`). `written_with`, `here` and `shown_with` (the files the windows draw the family
        with: its own, or its stand-in's) list files as `{sha256, style, weight, italic}`; `screen_only` says that those
        are all CFF files (`.otf`), which print cannot lay out yet (print uses a stand-in). `problem` says why the
        document does not keep the font its imported file carried, or the server's file it was asked to keep:
        `unreadable`, `forbids-embedding`, `preview-and-print` (its maker allows only showing and printing), `subsetted`
        (the file carried only the letters it used), `too-large` (over 8 MB) or `document-full` (over 24 MB in all);
        `null` otherwise. `used_by` lists every style that resolves to the family, hidden ones too, as `{style, name,
        sets, based_on}`: `sets` when the style names the font itself, else `based_on` names the style it inherits from.
        `on_server` is true when this server has the family; `stays_on_server` is true for a font of a *This server*
        collection, which the document never keeps. `server_problem` is `comes-with-windows` when the files the
        document keeps of the family may not go to the server (Windows or Office supplies them, D1806), `null`
        otherwise. `came_with` names the file the document was imported from for a kept
        font that file carried, `null` otherwise. `keep_server` is `{on, cost, kept}`: whether the document also keeps
        the fonts this server has, how many bytes turning it on would add, and how many bytes it keeps of the fonts its
        styles ask for. `imported_from` names the file the document was imported from (`null` for one that was not).
        `limits` is `{font, document}`: the most bytes a document keeps of one font file, and of all together. `checked`
        is false for a server that cannot say what it has (nothing is listed then). A read for anybody, a viewer too; it
        changes nothing."""
        return _listing(ctx)

    @table.method("replace_font", "family:str by:str base:revision?", write=True, effect=Effect.COMMAND)
    def replace_font(ctx: Context, family: str, by: str, base) -> dict:
        """Replace… (D1052): every style that sets `family` asks for `by` instead; styles based on them follow. Only the
        first family of a style's list changes. One step, undone as one, whose history line counts the styles
        ("Segoe UI replaced by Inter in 1 style"); `by` may be a font that is not here. `command_error` when no style
        sets `family`, or `by` is no font name."""
        return _apply(ctx, plan_replace_font(_book(ctx), family, by), base)

    @table.method("use_this_version", "family:str base:revision?", write=True, effect=Effect.COMMAND)
    def use_this_version(ctx: Context, family: str, base) -> dict:
        """Use this version (D1054): pin a family shown in another version to the files here, as a step of its own.
        `command_error` for a family that is not shown in another version."""
        return _apply(ctx, _fonts(ctx).use_this_version(ctx.document.model, family), base)

    @table.method("keep_server_fonts", "on:bool base:revision?", write=True, effect=Effect.COMMAND)
    def keep_server_fonts(ctx: Context, on: bool, base) -> dict:
        """Also keep the fonts this server has (D1053), on or off: a step in the history, so it says who. Turning it on
        keeps the server's files of the fonts shown as written in the document (never those of a *This server*
        collection) and pins them kept, and keeps those of every font a later step first asks for; turning it off keeps
        nothing new. Nothing happens when it is already so."""
        if ctx.document.model.font_pins.keep_server == on:
            revision = ctx.document.revision
            return {"revision": None if revision is None else revision.to_data()}
        step = _fonts(ctx).keep_server_on_step(ctx.document.model) if on else KeepServerFonts(False)
        return _apply(ctx, step, base)

    @table.method("check_font_file", "family:str name:str data:font", write=True, effect=Effect.READ)
    def check_font_file(ctx: Context, family: str, name: str, data: bytes) -> dict:
        """Add font…, first step (D1056): what the font file `data` (base64, as its own `name` calls it) is, and whether
        the document may keep it for `family`. Returns `{sha256, name, size, family, style, weight, italic, outlines,
        axes, problem, server_problem, may_go_to}`: `axes` its variation axes (`{tag, min, default, max}`, none for a
        static font), `problem` `null` or why not: `other-family` (a font of another family, `family` says which),
        `unreadable`, `forbids-embedding`, `preview-and-print`, `too-large` (over 8 MB) or `document-full` (the
        document would keep more than 24 MB; it may still go to the server); `server_problem` `comes-with-windows` for a
        font Windows or Office supplies, which the document may keep and the server may not take (D1806), else `null`;
        `may_go_to` lists where it may go: `document` (`add_font`), `server` (`add_font_to_server`), both or none.
        Changes nothing; a file of the family is held a while for `add_font` or `add_font_to_server`, by its `sha256`.
        Editors and owners."""
        return _fonts(ctx).check(family, name, data)

    @table.method("add_font", "family:str files:list base:revision?", write=True, effect=Effect.COMMAND)
    def add_font(ctx: Context, family: str, files: list, base) -> dict:
        """Add font… ▸ Only to this document (D1056): keep the files `check_font_file` checked (`files`, their
        `sha256`) in the document and pin `family` to them, as a step of its own ("Segoe UI: kept in this document").
        Only for a family that is missing or shown in a stand-in; nothing is kept unless every file may be
        (`command_error` otherwise, and for a file that is no longer held)."""
        return _apply(ctx, _fonts(ctx).keep_step(ctx.document.model, family, files), base)

    @table.method(
        "add_font_to_server",
        "family:str admin:str licence:str files:list? base:revision?",
        write=True,
        effect=Effect.COMMAND,
    )
    def add_font_to_server(ctx: Context, family: str, admin: str, licence: str, files: list | None, base) -> dict:
        """Add font… ▸ Add to <server>, and Add to server… on a kept font (D1057, D1058). `admin` is the token of an
        administrator's sign-in to this server's settings (D153): without a valid one the answer is `unauthorized` and
        nothing changes, whoever asks (a name in a document is never an administrator, D151). The files
        `check_font_file` checked (`files`), or with no `files` the files the document keeps of `family`, go to the
        server as a collection for its own people only (*This server*) with `licence` in words, and the document pins
        `family` to the server's files, not kept, in a step whose history line names the person and the server by its
        own name ("Segoe UI was added to Studio server"), or "this server" while it has none (D1060). The server's side
        is not undone with the step. `command_error` for a family Add font… is not for, a font that is not kept, or
        fonts the server cannot take."""
        adder = ctx.server_fonts()
        if adder is None:
            raise RequestError("command_error", msg("this server takes no fonts from a document"))
        signed_in = adder.administrator(admin)
        if signed_in is None:
            raise RequestError("unauthorized", msg("sign in as an administrator first"))
        fonts = _fonts(ctx)
        model = ctx.document.model
        going = fonts.kept_to_server(model, family) if files is None else fonts.checked_to_server(model, family, files)
        if any_file_from_windows(going):
            raise RequestError(
                "command_error",
                msg(
                    "{family} comes with Windows or Office; its licence lets it travel inside a document, "
                    "not onto a server.",
                    family=going.family,
                ),
            )
        try:
            adder.add(going.files, family=going.family, licence=licence, admin=signed_in)
        except AddRefused as exc:
            raise RequestError("command_error", message_of(exc)) from exc
        return _apply(ctx, fonts.on_server_step(going, adder.name()), base)

    @table.method("font_file", "sha256:str", effect=Effect.READ)
    def font_file(ctx: Context, sha256: str) -> dict:
        """A font file the document's windows draw with (D1045): one the document pins, or one a family it asks for is
        shown with here (`shown_with` of `fonts_in_document`), from the fonts it keeps or from the server's. Returns
        `{sha256, family, style, weight, italic, axes, outlines, data}`, `data` the file as base64, `axes` its variation
        axes (`{tag, min, default, max}`), `outlines` `truetype` or `cff`. A file of a *This server* collection comes
        too: the windows draw with it, and print and PDF carry the letters they use of it, as of every font on screen
        (D1059). `not_found` for any other hash. A read for anybody, a viewer too; it changes nothing."""
        fonts = ctx.document_fonts()
        found = None
        if fonts is not None and _HASH.fullmatch(sha256):
            found = fonts.font_file(ctx.document.model, sha256)
        if found is None:
            raise RequestError("not_found", msg("this document has no such font file"))
        return {
            **file_view(found.font),
            "family": found.font.family,
            "axes": [axis.to_data() for axis in found.font.axes],
            "outlines": found.font.outlines,
            "data": base64.b64encode(found.data).decode("ascii"),
        }


def _none(_anything: object) -> None:
    return None


def _listing(ctx: Context) -> dict:
    """The answer of ``fonts_in_document``."""
    fonts = ctx.document_fonts()
    getter = ctx.font_getter()
    on = getter is not None and getter.on
    offered = {"on": on, "limit": getter.limit if getter is not None else 0, "at_once": MAX_FAMILIES}
    if fonts is None or not fonts.checked:
        return {
            "checked": False,
            "fonts": [],
            "keep_server": {"on": False, "cost": 0, "kept": 0},
            "imported_from": None,
            "limits": _LIMITS,
            "getting": offered,
        }
    model = ctx.document.model
    imported = import_of(ctx.document.log, ctx.document.branch)
    rows = with_came_with(fonts.rows(model), imported)
    return {
        "checked": True,
        "fonts": with_sources(rows, getter.find if getter is not None else _none, FontGetter.fits),
        "keep_server": fonts.keep_server(model),
        "imported_from": None if imported is None else imported.name,
        "limits": _LIMITS,
        "getting": offered,
    }


def _add_get_fonts(table: MethodTable) -> None:
    """Get and Get all in Fonts… (D1800, D1802)."""

    @table.method("get_fonts", "families:list base:revision?", write=True, late=True, effect=Effect.COMMAND)
    def get_fonts(ctx: Context, families: list, base) -> Later:
        """Get and Get all in Fonts… (D1800, D1802): get each of `families` (the names the rows of `fonts_in_document`
        give, at most 20) from the font source that has it onto this server, and pin it in the document. Answers late
        (D1823), when every family is got or has failed: `{revision, got: [family...], failed: [{family, code}]}`, one
        step for everything got, whose history line names the person, the fonts, their sources and the server ("got
        Lato from Google Fonts for Studio server"); `code` is `unreachable`, `not-expected`, `too-large` or
        `space-full`, and a family that failed changed nothing. Meanwhile every window of the document is sent
        `fonts_getting` `{family, source, state, done, total, code?}`: `state` `getting` (its download, `done` of
        `total` bytes), `waiting` (another document's Get of the family runs), `done` or `failed` (with `code`).
        Editors and owners; never the ai. `command_error` for a family no style asks for, one the document pins, one
        no font source has, more than 20, and while the server gets no fonts (switched off, or no folder to add
        to)."""
        if ctx.account.is_ai:
            raise RequestError("forbidden", msg("the ai does not get fonts; a person gets them in Fonts…"))
        getter = ctx.font_getter()
        if getter is None or not getter.on:
            raise RequestError("command_error", msg("this server does not get fonts from font sources"))
        if not families:
            raise RequestError("command_error", msg("choose a font to get"))
        if len(families) > MAX_FAMILIES:
            raise RequestError("command_error", msg("at most {n} fonts can be got at once", n=MAX_FAMILIES))
        fonts = _fonts(ctx)
        wanted = {}  # by the family as the styles name it: "lato" and "Lato" are one
        for name in families:
            asked = fonts.to_get(ctx.document.model, str(name))
            found = getter.find(asked)
            if found is None:
                raise RequestError("command_error", msg("no font source has “{family}”", family=asked))
            if not getter.fits(found):
                raise RequestError(
                    "command_error", msg("“{family}” is too large to get from a font source", family=asked)
                )
            wanted[asked] = found
        adder = ctx.server_fonts()
        server = adder.name() if adder is not None else "this server"
        return Later(getting.get_fonts(ctx, fonts, getter, list(wanted.items()), server, base))


def _fonts(ctx: Context) -> DocumentFonts:
    fonts = ctx.document_fonts()
    if fonts is None or not fonts.checked:
        raise RequestError("command_error", msg("this server cannot say which fonts it has"))
    return fonts


def _book(ctx: Context) -> StyleBook:
    book = getattr(ctx.document.model, "styles", None)
    if not isinstance(book, StyleBook):
        raise RequestError("bad_request", msg("this document has no styles"))
    return book


def _apply(ctx: Context, command: Command, base) -> dict:
    applied = ctx.document.execute(command, author=ctx.user, base=base)
    return {"revision": applied.revision.to_data()}
