"""The parts of a docx that python-docx has opened, by their names in the zip, for the readers of
``claudia_opc_io`` that take a package's parts: the fonts a file carries are read from the package the model was read
from, without unpacking the file again (PERF-24)."""

from __future__ import annotations

import posixpath
from collections.abc import Iterator, Mapping
from functools import cached_property
from typing import Any

_ROOT_RELS = "_rels/.rels"


class PackageParts(Mapping[str, bytes]):
    """The parts of python-docx's ``package`` by their names in the zip, with a ``…/_rels/<name>.rels`` part for each
    part that has relationships. A part's bytes are made only when it is looked up."""

    def __init__(self, package: Any) -> None:  # noqa: ANN401 - python-docx's OpcPackage
        self._package = package

    @cached_property
    def _parts(self) -> dict[str, Any]:
        return {str(part.partname).lstrip("/"): part for part in self._package.iter_parts()}

    def _rels_of(self, name: str) -> Any:  # noqa: ANN401 - python-docx's Relationships
        if name == _ROOT_RELS:
            return self._package.rels
        folder, file = posixpath.split(name)
        if posixpath.basename(folder) != "_rels" or not file.endswith(".rels"):
            return None
        part = self._parts.get(posixpath.join(posixpath.dirname(folder), file.removesuffix(".rels")))
        return part.rels if part is not None and part.rels else None

    def __getitem__(self, name: str) -> bytes:
        rels = self._rels_of(name)
        if rels is not None:
            return rels.xml
        if name not in self._parts:
            raise KeyError(name)
        return self._parts[name].blob

    def __iter__(self) -> Iterator[str]:
        yield _ROOT_RELS
        for name, part in self._parts.items():
            yield name
            if part.rels:
                folder, file = posixpath.split(name)
                yield posixpath.join(folder, "_rels", f"{file}.rels")

    def __len__(self) -> int:
        return sum(1 for _ in self)
