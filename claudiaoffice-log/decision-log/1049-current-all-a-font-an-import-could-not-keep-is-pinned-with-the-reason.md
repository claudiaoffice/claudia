---
id: D1049
title: "A font an imported file carries that cannot be kept is pinned to the files it came with, and the pin says why"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1049 · A font an imported file carries that cannot be kept is pinned to the files it came with, and the pin says why

**When none of the files an imported file carries for a family can be kept (D1048), the import pins the family to
those files (their hash, and the style, weight and slant the file gives them) with a `problem`: the code of the first
refusal.** The pin goes into the state the `core.Import` loads, so it is in the same history line, replayed with the
history and seen by everybody who can read the document (a viewer too). `fonts_in_document` gives it in each row as
`problem` (`null` for every other family); the status is what the files here allow (*missing* or *stand-in*, or
*other version* once the server has the family).

**Why there.** The reason is a fact about the import, and the pin is the record of which files a document was written
with (D1042): the file the person brought was written with those files. A note beside the history (in the document
file) would need a new part and new reader limits for a few words; the `core.Import` command alone is history, which a
viewer may not read.

**Consequences.** A pinned family is not pinned again by a later step (D1043): when the server gets the family later,
it is *other version*, and "Use this version" (slice i) re-pins it. A family some of whose files were kept is pinned as
kept by the import step, and the refused files of it are not recorded.

**Subsetted fonts (owner, 2026-11-30).** A font Word embedded with only the letters the document uses
(`w:subsetted="1"` on `w:embedRegular`, `w:embedBold`, …) is not kept: a person who types a letter the subset lacks
would see it in another font, while the dialog said *as written*. It is pinned with the reason `subsetted` and shown in
a stand-in or as missing until the whole font is added. ODF files embed whole fonts, so this concerns docx only.

