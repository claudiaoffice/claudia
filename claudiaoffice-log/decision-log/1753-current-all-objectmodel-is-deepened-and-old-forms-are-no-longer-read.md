---
id: D1753
title: "ObjectModel is deepened: one module keeps every object stack, the commands and the checks leave objects.py, and old object forms are no longer read"
status: current
applies-to: all
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1753 · ObjectModel is deepened: one module keeps every object stack, the commands and the checks leave objects.py, and old object forms are no longer read

**`claudia_core.ObjectStacks` keeps every object stack of a document, one per object layer and one per group, front first,** behind `stack_of`, `walk`, `place_of`, `outermost`, `depth_of`, `put`, `take`, `move`, `open` and `close`; no other code changes a stack, and composes' direct writes to it go. The object commands move from `objects.py` to `object_commands.py`, and the checks of an object (`check_object` and its parts, with the new checks of a group) become one internal module. The commands are `core.RestackObject`, `core.GroupObjects` and `core.UngroupObject`; `AddObject` and `RemoveObject` carry a group's members as a tree, so a group is one undo, one paste and one import. **The readers of old object bodies and old `AddObject` forms are deleted** (`_LEGACY_SETS`, `_LEGACY_POINTERS`, the older schemas and `legacy_names`): a file or log written before this work is refused cleanly, as coding standards §4 asks for a form a reader does not support. The names of things and the words of an object are left in `ObjectModel` for CODE-137.

**Notes.** The owner, 2026-12-01: "we should re-factor ObjectModel"; "old files do not need to read, we're pre-release; the architecture should be as clean as possible"; delete the legacy readers ("yes"). Design and reasons: `notes/e10-1-architecture.md`, *Deepening ObjectModel*. A breaking change before the first stable release, recorded here and in the changelog when built.
