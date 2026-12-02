---
id: D1701
title: "The layout library reads an object as the server sends it: `ref`, by kind"
status: current
applies-to: all
date: 2026-11-30
round: "Rotation drawn and printed alike (E10.31; UX-51, CODE-115 to CODE-118; branch `rotation-drawn`); agreed with the owner on 2026-11-30"
supersedes: []
superseded-by: []
---

# D1701 · The layout library reads an object as the server sends it: `ref`, by kind

**The layout library takes an object in the wire form (`ref`, D177) and finds what it draws by the object's kind,
in one place (`drawnOf` in `layout/src/apps/objects.ts`): a shape's outline, an image's picture, a container's last
drawing (each document now carries its `containers`), a chart's picture (the one the client made of it, named
`chart:<definition>` among the images).** The four hand-made translations of `ref` into `shape` and `image` in the
web's print code are gone, so no app can forget one again (CODE-115, CODE-117).

**Composes prints from the session**, as creates does: the objects, pictures, outlines and containers the window
holds. Only the tables, with their totals, are still fetched when the preview opens (`printExtras`). A failed fetch
of the objects can no longer turn into "nothing to print" without a word (the `.catch(() => [])` that hid CODE-115).

**The preview is not laid out again when only an object changes** (owner, 2026-11-30: the preview is frozen on
purpose, what others change after it opened is not shown); it takes the objects as they are whenever it lays out.

**Notes.** Owner's answer to question 1 of the architecture note (2026-11-30). Rejected: one web function used by the
four callers, which would have left the layout's `shape` and `image` fields out of step with the wire.
