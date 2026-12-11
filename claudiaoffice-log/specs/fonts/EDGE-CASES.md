# Fonts in the document: edge cases with proposed defaults (for the owner's review of the draft scenarios)

Matrix walked: states (empty / one / many / huge / error) × actors (one user / two users / ai) × operations
(create / edit / undo / delete / reload / export / import). Each line: the case → the proposed default → the scenario
that encodes it (or "none yet: say yes and I add it").

| # | Case | Proposed default | Scenario |
|---|---|---|---|
| 1 | Document asks for no font at all (empty) | Dialog lists only the theme's fonts; sentence says all as written | fonts-in-this-document, "all as written" |
| 2 | Hundreds of families (many) | List scrolls, sorted: not-as-written first, then by name; the sentence counts all | none yet |
| 3 | Add font… file is of another family | Refused in words: "is Arial, not Segoe UI" | fonts-add-and-move, refusals |
| 4 | Add font… CFF (.otf) font | **Decided (owner, 2026-11-30, D1056):** accepted, kept like any font (Add font…, import); the screen draws it, print/PDF lays the family out in a stand-in until Claudia can print CFF; the check and the Fonts… line say "shown on screen; printed in a stand-in until Claudia can print this kind of font" | fonts-add-and-move, "A font with CFF outlines (.otf) may be kept" |
| 5 | Font file damaged | Refused: "could not be read"; on import the document still opens | fonts-imported, damaged |
| 6 | Font over 8 MB / document over 24 MB | "not kept: too large"; nothing changes | fonts-kept, limits |
| 7 | Two editors add the same font at once | The second add finds the font kept and changes nothing (same sha256) | none yet |
| 8 | Editor replaces a font while another has Fonts… open | The other's list updates without reload | fonts-add-and-move, another editor |
| 9 | Undo of Replace… after the replaced font was dropped by a download | Line comes back as missing, never an error | fonts-in-this-document, Replace… |
| 10 | Viewer opens Fonts… | List only, no buttons at all (not greyed) | fonts-in-this-document, viewer |
| 11 | AI asks for a family the server lacks | Pinning/status as for a person; ai never adds fonts | none yet |
| 12 | Add to server… with a wrong password | Told it did not work, nothing added, no lock-out beyond D153's rate limit | fonts-add-and-move, sign-in |
| 13 | Person named like the administrator | No rights from the name (D151) | fonts-add-and-move, same name |
| 14 | No administrator sign-in, person wants the server | Default destination "Only to this document" | fonts-add-and-move, without a sign-in |
| 15 | Server restarts / font removed from the server later | Line changes to missing; a kept font is unaffected | none yet |
| 16 | Export to a format with no font embedding (pptx, xlsx) | Names the fonts, carries none, says so once in the export result | none yet |
| 17 | Keyboard: Ctrl+Shift+F taken by the browser/OS | Verify per client (Firefox, WebKitGTK, WebView2, WKWebView); mac overrides; the key is entered in claudia-menus.xlsx | fonts-in-this-document, menu |
| 18 | Fonts used only by charts, LaTeX, Mermaid, Typst containers | Not tracked in this build (stated in the dialog's help) | none (out of build) |

## Getting open fonts from font sources (E3.13 slice d, `fonts-get.feature`, proposed 2026-12-02)

| # | Case | Proposed default | Scenario |
|---|---|---|---|
| 19 | A family whose files on the list are over 64 MB (Noto Sans CJK and the like) | No Get on its row; the row says "too large to get from a font source (… MB)"; Add font… stays | none yet: say yes and I add it |
| 20 | The space runs out in the middle of Get all | The fonts that fit are got, in one history line; the others' rows say the space is full | none yet |
| 21 | The switch is turned off while a Get runs | The running Get finishes; Get buttons go at once (D1803) | none yet |
| 22 | Remove collection… on a got font while a Get of the same family runs | Removal waits for the Get to end, then asks again with the new count | none yet |
| 23 | The ai asks for a family the server lacks | The ai never gets fonts (as it never adds them, row 11); the row offers Get to a person | none yet |
| 24 | A Kept or Other version row whose family a source has | No Get (D1800): getting cannot bring back the file the document was written with | fonts-get, only the rows a font source has |
| 25 | A server with no folder to add fonts to (`added_root` none) | No Get anywhere, as when switched off | none yet |
| 26 | Get, then export to docx or odt | The export names Lato, as for any server font; it embeds no got font (got fonts are not kept) | none yet |
| 27 | Undo of the Get step, then redo | Redo pins again; nothing is downloaded | fonts-get, undo |
| 28 | Two sources have the family | The one listed first answers (D1807) | fonts-get, the first source |

