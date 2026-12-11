---
id: D1043
title: "The step that first asks for a font pins it, in the same history line"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1043 · The step that first asks for a font pins it, in the same history line

**Nobody pins by hand. After every step a person or the ai makes, the document asks the server for the files of each
family its styles ask for that has no pin yet, and puts those pins into the same entry: one history line, which reads
as the step itself ("Change style"), and one undo, which takes the pins away with it.** The owner chose this on
2026-11-30 (Q10 of the fonts round): a separate pin entry would show two lines for one change.

How (the kernel, `claudia_core.document`): `Document.font_pinner` is set by the server for an open document
(`claudia_server.document_fonts.DocumentFonts.attach`). `_commit` applies the step, then the pins (`PinFonts`), and
records `WithFontPins(step, pins)` — a `Batch` whose label, summary and undoability are the step's. An import is not
wrapped: its pins go into the state it loads, so an import stays an `Import` for everything that looks for one.
Undo and redo do not pin; replaying the history gives the same pins whatever the server has by then.

A family that has no files when it is first asked for is not pinned (it is *Stand-in* or *Missing*). It is pinned by
the next step after its files arrive — on the server, or kept in the document — so a font an administrator adds later
is pinned without anybody doing anything for it.

**Notes.** A pinner that fails rolls the step back and the error is raised, as for a step that fails itself; the
server's pinner only reads the catalogue and the document's kept fonts.
