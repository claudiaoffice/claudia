"""The scrapbook methods (E16.8, D2122): a person reads and changes her own scrapbook, kept in her private notes.

Every method works with the key the asking window holds (``Context.private``) and nobody else's; its answer goes to
that window alone, and nothing is broadcast or written to the history. The file work runs off the event loop (a late
answer, D1823). A change answers the whole scrapbook as it now is, without the image bytes, which ``scrapbook_image``
gives one at a time.
"""

from __future__ import annotations

import asyncio
import base64
import secrets
from collections.abc import Callable

from claudia_core import N_, Note, Pin, Scrapbook, ScrapbookRefusal
from claudia_core.clock import utc_now
from claudia_document_file.slots import PrivateNotesKey

from .i18n import msg
from .images import image_bytes
from .private_notes import PrivateNotesStore
from .protocol import Context, Effect, Later, MethodTable, RequestError
from .scrapbook_page import notes_filename, notes_page

Change = Callable[[Scrapbook], Scrapbook]


def scrapbook_view(book: Scrapbook) -> dict:
    """The scrapbook as a window shows it: its notes and folders, an image by its id only."""
    return {"notes": [_note_view(note) for note in book.notes], "folders": [vars(folder) for folder in book.folders]}


def _note_view(note: Note) -> dict:
    return {
        "id": note.id,
        "kind": note.kind,
        "text": note.text,
        "made": note.made,
        "image": note.image,
        "folder": note.folder,
        "pins": [{"element": pin.element, "quote": pin.quote} for pin in note.pins],
        "shared": note.shared,
    }


def _new_id() -> str:
    return secrets.token_hex(8)


def _own(ctx: Context) -> tuple[PrivateNotesStore, PrivateNotesKey]:
    """The store and the asker's key, or the refusal that says why there is no scrapbook for her here."""
    if not isinstance(ctx.directory, PrivateNotesStore):
        raise RequestError("unavailable", msg("this server keeps no scrapbooks"))
    if ctx.account.is_ai or not ctx.account.can_write:
        raise RequestError("forbidden", msg("only owners and editors have a scrapbook"))
    if ctx.private is None:
        raise RequestError("forbidden", msg("log in again to open your scrapbook"))
    return ctx.directory, ctx.private


def _read(ctx: Context) -> Later:
    store, key = _own(ctx)
    return Later(asyncio.to_thread(lambda: scrapbook_view(store.scrapbook(ctx.doc_id, key))))


def _changed(ctx: Context, change: Change) -> Later:
    store, key = _own(ctx)
    return Later(asyncio.to_thread(lambda: scrapbook_view(store.change_scrapbook(ctx.doc_id, key, change))))


def _image(ctx: Context, image_id: str) -> Later:
    store, key = _own(ctx)

    def work() -> dict:
        data = store.scrapbook(ctx.doc_id, key).images.get(image_id)
        if data is None:
            raise ScrapbookRefusal(N_("this picture is not in the scrapbook any more"))
        return {"data": base64.b64encode(data).decode("ascii")}

    return Later(asyncio.to_thread(work))


def add_scrapbook_methods(table: MethodTable) -> None:
    """Register the scrapbook methods on ``table``, and the ``image`` parameter kind they take."""
    table.kind("image")(image_bytes)
    _add_reading(table)
    _add_note_changes(table)
    _add_folder_changes(table)
    _add_pin_changes(table)


def _add_reading(table: MethodTable) -> None:
    @table.method("scrapbook", late=True, effect=Effect.READ)
    def scrapbook(ctx: Context) -> Later:
        """Your scrapbook: `{notes: [{id, kind, text, made, image, folder, pins: [{element, quote}], shared}], folders:
        [{id, name}]}`. A note in no folder (`folder` null) is in the Inbox; `image` is the id of its picture, for
        `scrapbook_image`; `shared` is when you last shared a copy of it, or null. Only owners and editors have one
        (`forbidden` for a viewer)."""
        return _read(ctx)

    @table.method("scrapbook_image", "image:str", late=True, effect=Effect.READ)
    def scrapbook_image(ctx: Context, *, image: str) -> Later:
        """The picture of one of your notes, by its id: `{data}`, base64."""
        return _image(ctx, image)

    @table.method("scrapbook_export", late=True, effect=Effect.READ)
    def scrapbook_export(ctx: Context) -> Later:
        """Your private notes as one HTML page to keep (D2123): `{filename, content_type, data}`, `data` base64. It is
        not an export of the document, and it is not recorded (D1271): the record would tell the others that you have
        notes."""
        return _export(ctx)


def _export(ctx: Context) -> Later:
    store, key = _own(ctx)

    def work() -> dict:
        page = notes_page(store.scrapbook(ctx.doc_id, key), ctx.doc_id, ctx.locale)
        filename = notes_filename(ctx.doc_id, ctx.locale)
        return {"filename": filename, "content_type": "text/html", "data": base64.b64encode(page).decode("ascii")}

    return Later(asyncio.to_thread(work))


def _add_note_changes(table: MethodTable) -> None:
    @table.method("scrapbook_jot", "text:str", late=True, effect=Effect.PRIVATE)
    def scrapbook_jot(ctx: Context, *, text: str) -> Later:
        """Put a new text note into your Inbox; answers your scrapbook."""
        note_id, made = _new_id(), utc_now()
        return _changed(ctx, lambda book: book.jot(note_id, text, made=made))

    @table.method("scrapbook_add_image", 'image:image text:str=""', late=True, effect=Effect.PRIVATE)
    def scrapbook_add_image(ctx: Context, *, image: bytes, text: str) -> Later:
        """Put a new note with a picture (base64 of the file) and an optional text into your Inbox; answers your
        scrapbook."""
        note_id, made = _new_id(), utc_now()
        return _changed(ctx, lambda book: book.add_image(note_id, image, made=made, text=text))

    @table.method("scrapbook_edit", "note:str text:str", late=True, effect=Effect.PRIVATE)
    def scrapbook_edit(ctx: Context, *, note: str, text: str) -> Later:
        """Give one of your notes a new text; answers your scrapbook."""
        return _changed(ctx, lambda book: book.edit(note, text))

    @table.method("scrapbook_remove", "note:str", late=True, effect=Effect.PRIVATE)
    def scrapbook_remove(ctx: Context, *, note: str) -> Later:
        """Remove one of your notes; answers your scrapbook."""
        return _changed(ctx, lambda book: book.remove(note))

    @table.method("scrapbook_mark_shared", "note:str", late=True, effect=Effect.PRIVATE)
    def scrapbook_mark_shared(ctx: Context, *, note: str) -> Later:
        """Mark one of your notes as shared now, after your window put a copy of it into the document's text as an
        ordinary edit (D1113, D2124). Only you see the mark; the copy carries nothing that points back to the note.
        Answers your scrapbook."""
        at = utc_now()
        return _changed(ctx, lambda book: book.mark_shared(note, at=at))


def _add_folder_changes(table: MethodTable) -> None:
    @table.method("scrapbook_make_folder", "name:str", late=True, effect=Effect.PRIVATE)
    def scrapbook_make_folder(ctx: Context, *, name: str) -> Later:
        """Make a new folder of your own; answers your scrapbook."""
        folder_id = _new_id()
        return _changed(ctx, lambda book: book.make_folder(folder_id, name))

    @table.method("scrapbook_rename_folder", "folder:str name:str", late=True, effect=Effect.PRIVATE)
    def scrapbook_rename_folder(ctx: Context, *, folder: str, name: str) -> Later:
        """Give one of your folders a new name; answers your scrapbook."""
        return _changed(ctx, lambda book: book.rename_folder(folder, name))

    @table.method("scrapbook_remove_folder", "folder:str", late=True, effect=Effect.PRIVATE)
    def scrapbook_remove_folder(ctx: Context, *, folder: str) -> Later:
        """Remove one of your folders; its notes go back into the Inbox. Answers your scrapbook."""
        return _changed(ctx, lambda book: book.remove_folder(folder))

    @table.method("scrapbook_file", "note:str folder:str?", late=True, effect=Effect.READ)
    def scrapbook_file(ctx: Context, *, note: str, folder: str | None) -> Later:
        """File one of your notes into one of your folders, or back into the Inbox (`folder` null); answers your
        scrapbook."""
        return _changed(ctx, lambda book: book.file(note, folder))


def _add_pin_changes(table: MethodTable) -> None:
    @table.method("scrapbook_pin", "note:str element:str quote:str?", late=True, effect=Effect.PRIVATE)
    def scrapbook_pin(ctx: Context, *, note: str, element: str, quote: str | None) -> Later:
        """Pin one of your notes to a spot in the document: an element id and, if you like, the words it is pinned to;
        answers your scrapbook."""
        pin = Pin(element, quote)
        return _changed(ctx, lambda book: book.pin(note, pin))

    @table.method("scrapbook_unpin", "note:str element:str quote:str?", late=True, effect=Effect.PRIVATE)
    def scrapbook_unpin(ctx: Context, *, note: str, element: str, quote: str | None) -> Later:
        """Take one pin off one of your notes; answers your scrapbook."""
        pin = Pin(element, quote)
        return _changed(ctx, lambda book: book.unpin(note, pin))
