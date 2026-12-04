---
id: D168
title: "The label shown for a server (TopBar indicator, Open dialog sidebar, admin shell) is derived from its first administrator's name, reported by…"
status: current
applies-to: all
date: 2026-11-07
round: "Server settings, frontend half (thirtieth round)"
supersedes: []
superseded-by: []
---

# D168 · The label shown for a server (TopBar indicator, Open dialog sidebar, admin shell) is derived from its first administrator's name, reported by…

**The label shown for a server (TopBar indicator, Open dialog sidebar, admin shell) is derived from its first administrator's name, reported by `/api/admin/status`; a person may override it with a rename that lives only in that browser's bookmark and is never sent to the server.** Chosen with the owner via `AskUserQuestion` over a server-supplied display name field (would need new backend state) or the bare host/port (less legible with several servers bookmarked).

**Notes.** `friendlyLabel()` falls back to the bare host whenever no bookmark and no administrator name exist yet (a brand-new, unconfigured server). The rename is deliberately client-side-only: two people bookmarking the same server may see different labels, which is accepted as the cost of needing no new backend concept.

**2026-11-30:** a server now has a name of its own as well, which an administrator gives it (D1060), for the lines a
document's history writes ("Segoe UI was added to Studio server", else "this server"). The label the pages show is
still made as decided here; a label is never written into a document.

**2026-12-01 (owner):** the label the pages show prefers the server's own name (D1060) once an administrator gave it
one; without one it is made as above. A person's own rename still wins over both, as decided here: the order is the
person's label, the server's name, "<first administrator>'s server", then the host (`defaultLabel` in
`web/app/lib/server-bookmarks.ts`; `/api/admin/status` says `name`, public like `administrator`). An un-renamed
bookmark takes the name on the next visit to the Open dialog or the settings pages, and at once in Server settings
when an administrator names the server there. The desktop shells' own entries keep D1623's words ("Private on this
computer", and "Shared on this computer" for the computer's shared service unless a person renamed it).
