---
id: D1060
title: "A server has a name of its own, given by an administrator; a history line names the server by it, or says \"this server\""
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1060 · A server has a name of its own, given by an administrator; a history line names the server by it, or says "this server"

**Settled by the owner on 2026-11-30 (review of E3.13 slice k).** A history line that names the server ("Segoe UI was
added to Studio server", D1057) names it by **the server's own name**, which an administrator gives it in Server
settings ▸ Access & documents (`ServerSettings.name`, `PUT /api/admin/settings/name`: one line of at most 80
characters; a blank name takes it away). While the server has none, the line says **"this server"**. It is never a name
made from an account: the page's label of a server nobody named is "<first administrator>'s server" (D168), and
putting that into a document's history would put an account's name into the document (D151 keeps accounts and
documents apart). The server writes the line from its own settings; `add_font_to_server` takes no name from the page.

**The ask.** While the server has no name, every page of Server settings shows a notice above its content: "This server
has no name yet. A document's history calls it “this server” until an administrator names it.", with **Name this
server…**, which opens Access & documents, where the name field is (`AdminShell.vue`, `lib/server-name.ts`). It goes
once the server is named.

**Changes D1057** in one point: its history line named the server "as the page names it"; it now uses the server's own
name. **D168 stands** for what the pages show (the TopBar indicator, the Open dialog's sidebar, the settings' own
sidebar, "Add to <server>" in Add font…): those are labels in one browser, never written into a document.

**Notes.** History lines are English, like every other step's summary, so a German administrator's server is "this
server" in them too; the settings pages say so in German. D168 had chosen against a name the server keeps (it needed
new state on the server); the history needs one that is the server's, not a browser's.

**2026-12-01 (owner):** the pages' label of a server (the TopBar indicator, the Open dialog's sidebar, the settings'
sidebar, and in Fonts… the line under the title, "Fonts on <server>…", "Add to <server>" and the sign-in sentences)
now prefers this name too, once the server has one; a person's own rename of a bookmark still wins (D168's notes).
The name is still the only one a history line uses.

**2026-12-01 (owner, answer to a question of the review):** the desktop's shared service keeps the label "Shared on
this computer" (D1623) even when that server has a name of its own; the name is preferred for every other server's
label (`named` in `web/app/lib/server-bookmarks.ts` already does so). A history line still uses the name.
