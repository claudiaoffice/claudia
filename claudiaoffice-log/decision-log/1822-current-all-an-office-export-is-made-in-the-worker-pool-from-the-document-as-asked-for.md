---
id: D1822
title: "An office export is made in the worker pool from the document as it was when it was asked for; the answer names that revision"
status: current
applies-to: all
date: 2026-12-02
round: "One office format interface; import and export on the worker pool (E3.17, branch e3-17-office-formats)"
supersedes: []
superseded-by: []
---

# D1822 · An office export is made in the worker pool from the document as it was when it was asked for; the answer names that revision

**Settled by the owner on 2026-12-01 (grilling Q3, Q7, Q13, Q15, Q16, Q20).**

* **The job is taken on the loop, the file is made in the pool.** `office_export.export_job` reads from the server
  what the file needs (the state, what the document says about itself, the kept fonts and the hashes of those that stay
  here, the kept original) as plain values (`claudia_office_io.ExportJob`); `office_formats.export_file` runs in a
  worker. What had to become plain: the SVG converter (`SvgRasteriser`) and a server's message (`i18n.Message`, which
  could not be unpickled). An import already ran in the pool (D436); it now reads with `OfficeFormat.read`.
* **The revision of the request.** Edits made while the file is made are not in it; the answer says `revision`. In
  composes the words typed before the export are sent first, and typing on does not wait for it (CODE-150).
* **A full pool says so** (`busy`, "The server is busy, try again in a moment."); nothing is made on the event loop
  instead (D1316). A worker that dies fails only its own export (`internal`, "The file could not be made. Try again.").
  **No time limit:** a worker cannot be stopped from outside, so a limit would only hide the file.
* **Budget (§14):** another document's ping is answered within 50 ms while a 5,000-paragraph text is exported to docx
  and while a kept workbook of 10,000 formulas is exported to xlsx (PERF-15, PERF-16).

**Why.** Every document on a server is answered from one thread: an export of a long text held everybody for 3.4 s,
a kept workbook's for 1.75 s.
