# Bibliography and Zotero: design conversation of 2026-11-14

Summary of a design chat. Nothing here is a decision yet; no decision ids are reserved. Mockups: `notes/mockups/bib-1-menus.svg` to `bib-6-review-updates.svg` (PNG renders beside them).

## Starting point

- Backlog and decisions that already exist: D86 (composes has bibliographic support, BibTeX is the internal format), E9.15 (bibliography model in BibTeX), E9.16 (citations and reference list), E9.17 (reference manager connectors), E9.18 (Zotero and Mendeley spike, never started). All are composes-only today.
- The conversation was meant to explore how Claudia could connect to bibliographies, with BibTeX inside Claudia, from a local `.bib` file and from Zotero (web and local).

## What Zotero offers (read from the Zotero documentation)

- **Local API:** the Web API v3 served by the desktop client at `localhost:23119/api/`. Offline, no rate limits, reads need no key, but the user must switch on "Allow other applications on this computer to communicate with Zotero". Only the logged-in user's library. Writes need a key granted once. Its versions are local; cached data should be keyed by the `Zotero-Server-ID` header. The page does not mention BibTeX export; `format=bibtex` must be tested (E9.18).
- **Web API:** `api.zotero.org`, API key for private libraries, group libraries too, `format=bibtex` needs an explicit `limit` (max 100), cheap sync through `since` and `If-Modified-Since-Version`, rate limits (`Backoff`, `429`).
- BibTeX has no standard; Zotero's citation keys are not stable without the Better BibTeX plugin. Zotero JSON is a transport format only; Claudia's internal format stays BibTeX (D86).

## Model agreed in the conversation

- **Read-only for now.** Claudia never writes to a `.bib` file or to Zotero.
- **Snapshot plus link.** Every cited entry is stored in the document as BibTeX with a source reference (source, item key, source version, content hash, fetched-at). The document always renders from its own snapshot. The external link is optional and can be removed.
- **Link states:** Linked, Changed in source, Removed in source, Source not reachable, Detached. Edited here and in source is a conflict case. No "stale for N days" warning (owner: not needed).
- **Updates:** only owners and editors can change sources or accept updates (owner). An update is asked for, with a diff, never applied silently; accepting is a command in the history; a dismissed update stays quiet until the source changes again. A locally edited entry plus an upstream change is a conflict, never overwritten.
- **Sending a document:** credentials never travel with the document; local sources cannot resolve on another machine and show as not reachable; the snapshot is always readable. Offer detaching on export or sending.
- **Where processing happens (owner):** the bibliography lives in the document; the client (desktop or web app) opens the `.bib` file and sends it to the server, which consolidates it. Claude's earlier idea that the server holds Zotero keys is superseded by E9.17: keys are never stored in the document and the client sends credentials per request; a connector that needs the local Zotero runs in the client or shell.

## UI decisions and proposals

Owner's decisions in the chat:
- The Bibliography does not go into the History and Chat dock. It is opened from **View ▸ Bibliography**.
- Sources dialog: open at View ▸ Bibliography ▸ Sources… (other entry points are welcome).
- Citation popover opened from Edit (the owner liked it and wants a shortcut).
- Review Updates keeps standard formats editable as text.
- Option A: the Bibliography is a floating, non-modal panel, one component in all three apps.
- Overlays should float over the History and Chat dock, because a clear view of the document matters most, and be movable by mouse. Apply Style opens next to the edit place; All Styles opens in the screen centre.

Proposals still to be confirmed:
- Menus: View ▸ Bibliography ▸ Show Bibliography, Sources…, Review Updates (n)… in the shared View block; Citation… in Edit's app-specific section (Edit ▸ Insert ▸ Citation… in composes, flat in computes and creates).
- Keys: X and Z are the only Ctrl+Alt letters free in all three apps. Citation… Ctrl+Alt+X, Show Bibliography Ctrl+Alt+Z, Sources… Ctrl+Shift+Alt+B, Review Updates… Ctrl+Shift+Alt+Z. Check against `claudia-menus.xlsx` before use.
- Movable overlays in three kinds: transient popovers (not movable), non-modal panels such as Search & Replace and Bibliography (movable by header, position remembered per kind for the session, clamped to the window, bottom sheet on narrow windows), modal dialogs (centred, movable by title bar, focus trap stays). A keyboard alternative for moving (Move in the header menu with arrow keys, Reset Position) is needed for BITV/WCAG. Positions are a client setting, never stored in the document. One shared movable-panel component. Amends D282 (the search panel is `position: fixed` and already covers the dock).
- Updates while the panel is closed: the menu label shows the count; one quiet notice when an owner or editor opens the document; no permanent badge.

## Open questions

- Do citations extend to computes and creates? D86 and E9.15–E9.17 are composes-only. The mockups assume all three; that needs a decision.
- Citation style engine (CSL or biblatex), still open in E9.16.
- Do modal dialogs remember their position, or always reopen centred?
- Does `format=bibtex` work on the Zotero local API in every setup (E9.18)?
- Citation key policy across several sources (prefer the source key, namespace on clash).
- In computes, whether a citation attaches to cells and notes only, or also to ranges and charts.

## Next steps (if agreed)

Add the decision entries (placement and keys, overlay behaviour, snapshot-plus-link), update E9.15–E9.18, ask for a decision id range, then Gherkin scenarios before any code.
