---
id: D1802
title: "One Get per family at a time; it runs to its end as one command, and every document that asked gets its own history line"
status: current
applies-to: all
date: 2026-12-01
round: "Get open fonts from font sources (E3.13 slice d, branch font-sources)"
supersedes: []
superseded-by: []
---

# D1802 · One Get per family at a time; it runs to its end as one command, and every document that asked gets its own history line

**Settled by the owner on 2026-12-01 (grilling Q8, Q12, Q13, Q16, Q19, Q20).**

* **It registers itself.** A Get that starts puts its family into the server's register of Gets in progress; a Get for
  a family already in it waits for that one instead of downloading again. A family the server already has is not
  downloaded: the Get only pins. Files of the list that some other font collection already holds are used, not added
  twice.
* **One command for the person who clicked:** download into a temporary folder, check size and hash, then the
  catalogue's check, then move into place as a font collection (D1804), pin in the document, history line. It runs to
  its end if she closes the dialog or loses the connection. Meanwhile the row says "Getting… 0.4 of 1.2 MB"; a failure
  is said in words ("Google Fonts could not be reached", "a file was not the one expected") and changes nothing.
* **A restart loses it.** The register lives in memory and the temporary folder is discarded: nothing added, nothing
  pinned; the row offers Get again, without an error of its own.
* **The history line names the person and the server** (D1060): "Ann got Lato from Google Fonts for Studio server",
  "… for this server" while it has no name; Get all is one line: "Ann got 3 fonts from Google Fonts for Studio
  server: Lato, Roboto, Lora". A document whose Get waited on another one gets its own line with its own person. Undo
  takes the pins back; the server keeps the fonts.

**Notes.** All font work runs in the server's main process today, so the register is a plain in-memory one. When
module workers come (E3.15), it has to stay with the catalogue.
