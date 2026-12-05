"""A person's private notes as one HTML page (E16.8, D1922): what she takes with her before she leaves a document.

The page opens in any browser and prints: the notes by folder (the Inbox first), each with its text, its picture
shown inside the page, the time it was made and the words it was pinned to. Nothing else of the document is in it,
and it is said in the language of the window that asked.
"""

from __future__ import annotations

import base64
import html
from collections.abc import Iterable

from claudia_core import ImageError, Note, Scrapbook, decode_image

from .i18n import localized, msg

_TYPES = {"png": "image/png", "jpeg": "image/jpeg", "gif": "image/gif", "bmp": "image/bmp", "svg": "image/svg+xml"}
_STYLE = (
    "body{font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;color:#1f1a33}"
    "h2{margin-top:2rem;border-bottom:1px solid #ccc}article{margin:1rem 0;break-inside:avoid}"
    ".text{white-space:pre-wrap}.made,.pins{color:#6e6880;font-size:.9rem}img{max-width:100%}"
)


def notes_filename(doc: str, locale: str) -> str:
    """The name of the file of a person's private notes of ``doc``."""
    return localized(msg("{doc} – my private notes", doc=doc), locale) + ".html"


def notes_page(book: Scrapbook, doc: str, locale: str) -> bytes:
    """The page of these private notes of ``doc``, in the language of ``locale``, as UTF-8."""
    title = localized(msg("{doc} – my private notes", doc=doc), locale)
    parts = [f'<!doctype html><html lang="{html.escape(locale)}"><head><meta charset="utf-8">']
    parts.append(f"<title>{html.escape(title)}</title><style>{_STYLE}</style></head><body>")
    parts.append(f"<h1>{html.escape(title)}</h1>")
    if not book.notes:
        parts.append(f"<p>{html.escape(localized(msg('There are no notes in your scrapbook.'), locale))}</p>")
    for name, notes in _groups(book, locale):
        if notes:
            parts.append(f"<h2>{html.escape(name)}</h2>")
            parts.extend(_note_html(book, note, locale) for note in notes)
    parts.append("</body></html>")
    return "".join(parts).encode("utf-8")


def _groups(book: Scrapbook, locale: str) -> Iterable[tuple[str, tuple[Note, ...]]]:
    yield localized(msg("Inbox"), locale), book.inbox
    for folder in book.folders:
        yield folder.name, book.in_folder(folder.id)


def _note_html(book: Scrapbook, note: Note, locale: str) -> str:
    made = localized(msg("Made {time}", time=note.made.replace("T", " ").removesuffix("Z")[:16] + " UTC"), locale)
    body = [f'<article><p class="made">{html.escape(made)}</p>']
    data = book.image(note)
    if data is not None:
        body.append(_picture(data))
    if note.text:
        body.append(f'<p class="text">{html.escape(note.text)}</p>')
    if note.pins:
        label = html.escape(localized(msg("Pinned to"), locale))
        spots = ", ".join(html.escape(f"“{pin.quote}”" if pin.quote else pin.element) for pin in note.pins)
        body.append(f'<p class="pins">{label}: {spots}</p>')
    body.append("</article>")
    return "".join(body)


def _picture(data: bytes) -> str:
    try:
        kind = _TYPES[decode_image(data).format]
    except (ImageError, KeyError):
        return ""  # a picture of the scrapbook was checked when it came in; one that no longer decodes is left out
    return f'<img alt="" src="data:{kind};base64,{base64.b64encode(data).decode("ascii")}">'
