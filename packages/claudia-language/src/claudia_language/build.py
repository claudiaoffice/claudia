"""Building the language packages from their pinned sources (E17.9, D1846, D1852).

``python -m claudia_language build OUT`` fetches every source ``languages.lock.json`` names (https only, each checked
by its SHA-256, kept in ``OUT/.sources`` for the next build), and writes ``OUT/de`` and ``OUT/en``: the Hunspell
dictionaries taken out of their archives unchanged, Claudia's additions, forbidden words and word lists from
``data/<tag>/``, the word frequencies of wordfreq on the Zipf scale, and a notice for every source. ``--sources DIR``
reads and keeps the sources in another folder; ``--offline`` fetches nothing, so the sources must be there already.

A language whose sources cannot be fetched, or are not the pinned bytes, is not built, and its earlier package is
left as it was; the other languages are built, and the command fails naming what was wrong. A package is written to
a folder beside its place, read back with :func:`read_package` and only then moved into place, so a package the
server could not read is never written.

The archives are read in memory and only the members the lock names are taken out, so no name inside an archive
decides where anything is written.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import shutil
import sys
import tarfile
import tempfile
import zipfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

import msgpack
import wn
from wn import _db as wn_db  # its pool of open connections: the one way to close the build's own database

from claudia_file_writer import FetchError, PinnedFile, fetch_pinned, write_atomically
from claudia_file_writer import download as https_download

from . import _licences, _openthesaurus
from ._hunspell import _word, dictionary_words
from ._letters import LETTERS_FILE, count_letters, write_letters
from ._plain import _entries
from .package import PACKAGE_FORMAT, PackageError, read_package

__all__ = ["LOCK_FORMAT", "BuildError", "Lock", "Source", "build", "main", "read_lock"]

LOCK_FORMAT = 1
#: The largest source a fetch accepts (the largest pinned one is under 4 MB).
MAX_SOURCE_BYTES = 64 * 1024 * 1024
#: The notice of Claudia's own data in every package (``data/<tag>/`` next to this module).
CLAUDIA_NOTICE = {
    "source": "Claudia",
    "url": "https://github.com/claudiaoffice/claudia",
    "licence": "GPL-3.0-or-later",
    "commercial_use": True,
    "text": "Additions to the dictionaries, forbidden words and word lists written for Claudia.",
}


class BuildError(Exception):
    """A package could not be built; the message says which source or file and why."""


@dataclass(frozen=True)
class Source:
    """One file of the lock, and how to read it."""

    id: str
    #: its name in the folder of sources
    name: str
    url: str
    #: the file with its SHA-256; ``None`` for a source pinned when it is built (D1853): fetched afresh by every
    #: build that may go online, its SHA-256 written into the package instead
    file: PinnedFile | None
    #: ``deb``, ``zip`` or ``None`` (the file itself)
    archive: str | None
    #: what Help ▸ About says of it: source, home, licence, commercial_use, and where its notice text is
    credit: Mapping | None
    #: the largest file a source pinned when it is built may be
    max_size: int = MAX_SOURCE_BYTES


@dataclass(frozen=True)
class Lock:
    """The sources and what each package is built from."""

    sources: dict[str, Source]
    packages: dict[str, Mapping]

    def sources_of(self, tag: str) -> list[Source]:
        """Every source the package ``tag`` reads, its notices' sources included, in the lock's order."""
        ids = set(_named(self.packages[tag]))
        for source_id in list(ids):
            credit = self.sources[source_id].credit or {}
            if "from" in credit:
                ids.add(credit["from"])
        return [source for source in self.sources.values() if source.id in ids]


def _named(spec: Mapping) -> list[str]:
    """The sources a package's parts are made of."""
    thesaurus = [spec["thesaurus"]["source"]] if "thesaurus" in spec else []
    return [d["source"] for d in spec["dictionaries"].values()] + [spec["frequencies"], *thesaurus]


def _source(entry: Mapping) -> Source:
    source_id, archive = str(entry["id"]), entry.get("archive")
    if archive not in (None, "deb", "zip"):
        raise ValueError(f"lock: {source_id} is a {archive!r} archive, which the build cannot read")
    if entry.get("pin") != "at-build":
        file = PinnedFile.from_lock(entry)
        return Source(source_id, file.name, file.url, file, archive, entry.get("credit"))
    probe = PinnedFile.from_lock({**entry, "sha256": "0" * 64, "size": 0})  # checks the name and https
    return Source(source_id, probe.name, probe.url, None, archive, entry.get("credit"), int(entry["max_size"]))


def read_lock(text: str | None = None) -> Lock:
    """The lock (by default the packaged ``languages.lock.json``); ``ValueError`` if it is malformed."""
    if text is None:
        text = resources.files("claudia_language").joinpath("languages.lock.json").read_text(encoding="utf-8")
    data = json.loads(text)
    if data.get("format") != LOCK_FORMAT:
        raise ValueError(f"lock format {data.get('format')!r} is not known (this version reads {LOCK_FORMAT})")
    sources = {source.id: source for source in map(_source, data["sources"])}
    packages = {str(tag): spec for tag, spec in data["packages"].items()}
    for tag, spec in packages.items():
        for source_id in _named(spec):
            if source_id in sources and not sources[source_id].credit:
                raise ValueError(f"lock: package {tag} reads {source_id!r}, which has no credit for its notice")
            if source_id not in sources:
                raise ValueError(f"lock: package {tag} reads {source_id!r}, which is not a source")
    return Lock(sources, packages)


# ---------------------------------------------------------------------------------------------------- archives
def _deb_data(deb: bytes) -> tarfile.TarFile:
    """The ``data.tar.*`` of a Debian package (an ``ar`` archive), opened in memory."""
    if not deb.startswith(b"!<arch>\n"):
        raise BuildError("not a Debian package")
    at = 8
    while at + 60 <= len(deb):
        name = deb[at : at + 16].decode("ascii").strip().rstrip("/")
        size = int(deb[at + 48 : at + 58].decode("ascii").strip())
        body = deb[at + 60 : at + 60 + size]
        if name.startswith("data.tar"):
            return tarfile.open(fileobj=io.BytesIO(body), mode="r:*")
        at += 60 + size + (size % 2)
    raise BuildError("the Debian package has no data.tar")


def _member(source: Source, data: bytes, name: str) -> bytes:
    """The member ``name`` of the source's archive (or the file itself when it is no archive)."""
    try:
        if source.archive == "deb":
            with _deb_data(data) as tar:
                extracted = tar.extractfile(name)
                if extracted is None:
                    raise BuildError(f"{source.name}: {name} is not a file")
                return extracted.read()
        if source.archive == "zip":
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                return archive.read(name)
    except (KeyError, tarfile.TarError, zipfile.BadZipFile) as error:
        raise BuildError(f"{source.name}: {name} could not be taken out ({error})") from None
    return data


def _section(markdown: str, heading: str) -> str:
    """The text of a Markdown file from ``heading`` to the next heading of the same level."""
    lines = markdown.splitlines()
    level = heading.split(" ", 1)[0] + " "
    try:
        start = lines.index(heading)
    except ValueError:
        raise BuildError(f"no section {heading!r}") from None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith(level)), len(lines))
    return "\n".join(lines[start:end]).strip() + "\n"


# ---------------------------------------------------------------------------------------------------- building
def _zipf_lines(packed: bytes) -> list[str]:
    """wordfreq's ``*.msgpack.gz`` as ``word<TAB>zipf`` lines: a header, then one list of words per centibel step
    below a frequency of 1 (bucket ``i`` holds the words of Zipf ``9 - i/100``)."""
    data = msgpack.unpackb(gzip.decompress(packed), raw=False)
    if not data or not isinstance(data[0], dict) or data[0].get("format") != "cB":
        raise BuildError("the word frequencies are not wordfreq's cB format")
    return [f"{word}\t{9 - index / 100:.2f}" for index, bucket in enumerate(data[1:]) for word in bucket]


def _notice(source: Source, blobs: Mapping[str, bytes]) -> dict:
    credit = source.credit or {}
    if "member" in credit:
        text = _member(source, blobs[source.id], credit["member"]).decode("utf-8", errors="replace")
    elif "from" in credit:
        text = _section(blobs[credit["from"]].decode("utf-8"), credit["section"])
    else:
        text = str(credit.get("text", ""))
    return {
        "source": credit["source"],
        "url": credit["home"],
        "licence": credit["licence"],
        "commercial_use": bool(credit["commercial_use"]),
        "text": text,
        "file": source.url,
        "sha256": hashlib.sha256(blobs[source.id]).hexdigest(),
        "pinned": "when built" if source.file is None else "in the lock",
    }


_GENERATED = re.compile(r"^# Automatically generated (\d{4}-\d{2}-\d{2})", re.MULTILINE)


def _close_wn_databases(folder: Path) -> None:
    """Close the connections ``wn`` keeps open (its ``_db.pool``) to databases in ``folder``."""
    for path in [path for path in wn_db.pool if Path(path).is_relative_to(folder)]:
        wn_db.pool.pop(path).close()


def _wn_loads(xml: bytes) -> None:
    """:class:`BuildError` unless the ``wn`` package loads ``xml`` as a WordNet (E17.9's check of a conversion).
    Loaded into a database in a folder of its own, removed afterwards; ``wn``'s own folder is left as it was. ``wn``
    keeps its connection to that database open, and Windows removes no file that is open, so it is closed first."""
    with tempfile.TemporaryDirectory() as scratch:
        before = wn.config.data_directory
        wn.config.data_directory = Path(scratch) / "wn"
        try:
            (Path(scratch) / "thesaurus.xml").write_bytes(xml)
            wn.add(Path(scratch) / "thesaurus.xml", progress_handler=None)
        except (wn.Error, AssertionError, KeyError, ValueError) as error:
            why = error or type(error).__name__
            raise BuildError(f"the converted thesaurus does not load as WordNet: {why}") from None
        finally:
            wn.config.data_directory = before
            _close_wn_databases(Path(scratch))


def _thesaurus(spec: Mapping, lock: Lock, blobs: Mapping[str, bytes]) -> bytes:
    """The package's thesaurus as gzipped WN-LMF: converted and checked with ``wn``, or as published."""
    source = lock.sources[spec["source"]]
    raw = _member(source, blobs[source.id], spec["member"]) if "member" in spec else blobs[source.id]
    if spec.get("convert") == "openthesaurus":
        text = raw.decode("utf-8")
        _openthesaurus.check(text, int(spec.get("min_groups", _openthesaurus.MIN_GROUPS)))
        generated = _GENERATED.search(text)
        xml = _openthesaurus.to_wn_lmf(text, version=generated.group(1) if generated else "unknown")
        _wn_loads(xml)
        return gzip.compress(xml, mtime=0)
    if raw[:2] == b"\x1f\x8b":  # published gzipped, as Open English WordNet is
        return raw
    return gzip.compress(raw, mtime=0)


def _write_package(tag: str, lock: Lock, blobs: Mapping[str, bytes], folder: Path, data: Traversable) -> None:
    spec = lock.packages[tag]
    for source in lock.sources_of(tag):
        why = _licences.refusal(source.credit) if source.credit else None
        if why:
            raise BuildError(f"not shipped: {why}")
    words = folder / "dictionary"
    (folder / "notices").mkdir(parents=True)
    words.mkdir()
    (folder / "lists").mkdir()
    for variant, part in spec["dictionaries"].items():
        source = lock.sources[part["source"]]
        (words / f"{variant}.aff").write_bytes(_member(source, blobs[source.id], part["aff"]))
        (words / f"{variant}.dic").write_bytes(_member(source, blobs[source.id], part["dic"]))
    for name in ("additions.dic", "forbidden.txt"):
        if data.joinpath(name).is_file():
            (words / name).write_text(data.joinpath(name).read_text(encoding="utf-8"), encoding="utf-8")
    stems = [w for variant in spec["dictionaries"] for w in dictionary_words(words / variant)]
    additions = words / "additions.dic"
    added = [_word(line) for line in _entries(additions)] if additions.is_file() else []
    write_letters(folder / LETTERS_FILE, count_letters(dict.fromkeys([*stems, *added])), least=2)
    if data.joinpath("lists").is_dir():
        for entry in data.joinpath("lists").iterdir():
            if entry.name.endswith(".txt"):
                (folder / "lists" / entry.name).write_text(entry.read_text(encoding="utf-8"), encoding="utf-8")
    if "thesaurus" in spec:
        (folder / "thesaurus.xml.gz").write_bytes(_thesaurus(spec["thesaurus"], lock, blobs))
    lines = _zipf_lines(blobs[spec["frequencies"]])
    (folder / "frequencies.tsv").write_text("# word<TAB>zipf, from wordfreq\n" + "\n".join(lines) + "\n", "utf-8")
    notices = {notice["source"]: notice for notice in (_notice(s, blobs) for s in lock.sources_of(tag) if s.credit)}
    notices["Claudia"] = dict(CLAUDIA_NOTICE)
    for name, notice in notices.items():
        slug = "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")
        (folder / "notices" / f"{slug}.json").write_text(json.dumps(notice, indent=1, ensure_ascii=False), "utf-8")
    meta = {
        "format": PACKAGE_FORMAT,
        "tag": tag,
        "name": spec["name"],
        "version": spec["version"],
        "dictionaries": list(spec["dictionaries"]),
        "hyphenation": spec["hyphenation"],
        "scripts": spec.get("scripts", ["Latn"]),
        "sources": {s.id: hashlib.sha256(blobs[s.id]).hexdigest() for s in lock.sources_of(tag)},
    }
    (folder / "package.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


def _fetch(
    needed: list[Source],
    cache: Path,
    fetch: Callable[[str], bytes],
    *,
    refresh: bool,
    report: Callable[[str], None],
    label: str,
) -> dict[str, bytes]:
    """The bytes of every source in ``needed``: the pinned ones checked against the lock, those pinned when built
    fetched afresh when ``refresh`` (else the copy in ``cache``, if there is one) and kept in ``cache``."""
    pinned = [s for s in needed if s.file is not None]
    paths = fetch_pinned([s.file for s in pinned if s.file], cache, download=fetch, report=report, label=label)
    blobs = {s.id: path.read_bytes() for s, path in zip(pinned, paths, strict=True)}
    for source in (s for s in needed if s.file is None):
        path = cache / source.name
        if refresh or not path.is_file():
            report(f"fetching {label}: {source.name} (pinned when built)")
            try:
                data = fetch(source.url)
            except OSError as error:
                raise FetchError(f"{source.url}: {error}") from error
            if len(data) > source.max_size:
                raise FetchError(f"{source.name} is larger than {source.max_size} bytes")
            write_atomically(path, data, mode=0o644)
        blobs[source.id] = path.read_bytes()
    return blobs


def build(
    out: str | Path,
    *,
    lock: Lock | None = None,
    sources: str | Path | None = None,
    download: Callable[[str], bytes] | None = None,
    report: Callable[[str], None] = lambda _line: None,
    data: str | Path | None = None,
    refresh: bool = True,
) -> tuple[list[str], dict[str, str]]:
    """Build every package of ``lock`` (default: the packaged lock) into ``out``. The tags built, and what could not
    be built with the reason. ``download`` gives the bytes of a URL (default: an HTTPS request); ``sources`` is
    where the fetched files are kept (default ``out/.sources``); ``data`` holds Claudia's own data, one folder per
    language (default: the packaged ``data/``). ``refresh`` fetches the sources pinned when built afresh (D1853);
    without it, the copy kept in ``sources`` is used."""
    lock = lock or read_lock()
    root = Path(out)
    cache = Path(sources) if sources is not None else root / ".sources"
    fetch = download or (lambda url: https_download(url, max_bytes=MAX_SOURCE_BYTES))
    built: list[str] = []
    failed: dict[str, str] = {}
    for tag in lock.packages:
        partial = root / ".partial" / tag
        try:
            cache.mkdir(parents=True, exist_ok=True)
            blobs = _fetch(lock.sources_of(tag), cache, fetch, refresh=refresh, report=report, label=tag)
            shutil.rmtree(partial, ignore_errors=True)
            own = Path(data) / tag if data is not None else resources.files("claudia_language").joinpath("data", tag)
            _write_package(tag, lock, blobs, partial, own)
            read_package(partial)
        except (FetchError, BuildError, PackageError, OSError, ValueError) as error:
            shutil.rmtree(partial, ignore_errors=True)
            failed[tag] = str(error)
            continue
        final = root / tag
        shutil.rmtree(final, ignore_errors=True)
        partial.rename(final)
        report(f"built {tag} in {final}")
        built.append(tag)
    shutil.rmtree(root / ".partial", ignore_errors=True)
    return built, failed


def main(
    argv: list[str] | None = None, *, download: Callable[[str], bytes] | None = None, lock: Lock | None = None
) -> int:
    """``python -m claudia_language build OUT [--sources DIR] [--offline]``; the exit status. ``download`` and
    ``lock`` as for :func:`build`."""
    parser = argparse.ArgumentParser(prog="python -m claudia_language", description="Claudia's language packages.")
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build", help="build the German and English packages from their pinned sources")
    make.add_argument("folder", help="where the packages go; give it to the server with --languages")
    make.add_argument("--sources", metavar="DIR", help="where the fetched sources are kept (default FOLDER/.sources)")
    make.add_argument(
        "--offline",
        action="store_true",
        help="fetch nothing: every source must be there already, OpenThesaurus' as fetched last time",
    )
    args = parser.parse_args(argv)

    def refuse(url: str) -> bytes:
        raise FetchError(f"{url}: not there, and --offline fetches nothing")

    built, failed = build(
        args.folder,
        lock=lock,
        sources=args.sources,
        download=refuse if args.offline else download,
        refresh=not args.offline,
        report=lambda line: print(line, flush=True),
    )
    for tag, why in failed.items():
        print(f"error: {tag} not built: {why}", file=sys.stderr)
    print(f"{len(built)} language packages in {args.folder}: {', '.join(built) or 'none'}")
    return 1 if failed else 0
