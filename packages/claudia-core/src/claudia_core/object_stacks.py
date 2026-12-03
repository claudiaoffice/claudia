"""The object stacks of a document: in which order objects lie over one another (D1740, D1753).

A document has one stack per object layer (a slide, a sheet, the whole of a text) and, later, one per object group. Each
is kept **front first**: the first object lies in front. Nothing else changes a stack; ``ObjectModel`` asks this module.
"""

from __future__ import annotations

__all__ = ["ObjectStacks"]


class ObjectStacks:
    """Every object stack of a document, by key, front first."""

    def __init__(self) -> None:
        self._stacks: dict[str, list[str]] = {}
        self._key_of: dict[str, str] = {}  # object id -> the key of the stack it lies in

    def open(self, key: str) -> None:
        """Make room for a stack (a slide, a sheet, a text appears); an open stack stays as it is."""
        self._stacks.setdefault(key, [])

    def close(self, key: str) -> None:
        """Forget a stack; refused while it still holds objects."""
        if self._stacks.get(key):
            raise ValueError(f"{key!r} still has objects; remove them first")
        self._stacks.pop(key, None)

    def stack_of(self, key: str) -> tuple[str, ...]:
        """The objects of stack ``key``, front first; ``()`` for a stack that is not open."""
        return tuple(self._stacks.get(key, ()))

    def put(self, object_id: str, key: str, at: int = 0) -> None:
        """Put an object into stack ``key`` at place ``at`` (0, the default, is the front)."""
        if object_id in self._key_of:
            raise ValueError(f"{object_id!r} lies in a stack already")
        stack = self._stacks[key]
        if not 0 <= at <= len(stack):
            raise ValueError(f"there is no place {at} among {len(stack)} objects")
        stack.insert(at, object_id)
        self._key_of[object_id] = key

    def take(self, object_id: str) -> tuple[str, int]:
        """Take an object out of its stack; returns the key and the place it had, which ``put`` gives back."""
        key = self._key_of.pop(object_id)
        stack = self._stacks[key]
        place = stack.index(object_id)
        del stack[place]
        return key, place

    def move(self, object_id: str, key: str, at: int) -> tuple[str, int]:
        """Put an object at place ``at`` of stack ``key``, its own or another; returns where it lay before. A place
        that does not exist changes nothing (``ValueError``)."""
        room = len(self._stacks[key]) - (self._key_of[object_id] == key)
        if not 0 <= at <= room:
            raise ValueError(f"there is no place {at} among {room} objects")
        was = self.take(object_id)
        self.put(object_id, key, at)
        return was

    def place_of(self, object_id: str) -> tuple[str, int]:
        """The key of the stack an object lies in and its place there (0 is the front)."""
        key = self._key_of[object_id]
        return key, self._stacks[key].index(object_id)
