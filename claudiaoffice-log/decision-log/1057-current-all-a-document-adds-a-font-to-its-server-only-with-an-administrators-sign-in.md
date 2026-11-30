---
id: D1057
title: "A document adds a font to its server only with an administrator's sign-in, which the server checks"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: [D1320]
superseded-by: []
---

# D1057 · A document adds a font to its server only with an administrator's sign-in, which the server checks

**Settled by the owner on 2026-11-30 (E3.13 slice k).** Add font… offers two places: *Only to this document* (D1056)
and *Add to <server>*. Both are shown to every editor and owner; this supersedes the part of D1320 that drew the way
to the server's fonts only for a tab signed in to the server's settings (D1051 had already replaced its banner).

* **Administrators are never recognised on a page** (D151): a name in a document is never an administrator account,
  even the same string. When this tab has no administrator's sign-in (the D153 token, kept per tab), choosing the
  server asks for the administrator's name and password in the dialog, through the same sign-in as Server settings
  (its rate limit, D1266); a wrong password says so and nothing is added. Without a sign-in the choice starts on *Only
  to this document*; with one, on the server.
* **The server decides.** `add_font_to_server` takes the token and answers `unauthorized`, changing nothing, unless it
  is an administrator's current sign-in, whatever the page sent and whoever asks. A viewer is refused before that.
* **Through the settings' own check and add.** The files go to the server as a collection named after the family,
  for this server's people only (*This server*, D1041), with a licence in words and the administrator as who added
  it (`admin_fonts.ServerFonts`, the same `add_collection` as Server settings ▸ Fonts, one change of the catalogue at
  a time from either side).
* **The document pins the server's files** (not kept; the line says *As written*) in one step whose history line
  names the **person** in the document and the server by its own name: "Segoe UI was added to Studio server", or
  "this server" while it has none (D1060, owner 2026-11-30; it was the name the page gives the server, which for a
  server nobody named is made from its first administrator's account).
  The administrator's account is never named by the step. Undo takes the pin back; the server keeps the font.

**Where.** `admin_fonts.ServerFonts`, set on every app's hub by `create_app` for a server with its settings
(`Context.server_fonts`); `document_fonts.add_fonts_in_document_methods`; web `AdminSignIn.vue`, `AddFontDialog.vue`.

**Supersedes D1306 in part** (owner, 2026-11-30; with D1051): the way to get a missing font is Add font… and Add
to server… in Fonts…, not D1306's one-click offer.
