---
id: D1968
title: "A container's render runs in the document's worker as a view, with a token, and is never dropped for want of one"
status: current
applies-to: all
date: 2026-12-06
round: "E3.15 S6, outcomes, render and packing off the loop (questions of #857 with the owner, 2026-12-06; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1968 · A container's render runs in the document's worker as a view, with a token, and is never dropped for want of one

**The whole render of a container (D395: the tool, checking and measuring the SVG, the cache) runs in the document's
worker as a view (D1882, D1883): its inputs are the container's type, source and settings, compared by value, and its
picture lands through the "Render" step as before. A render takes a token of `heavy_jobs`, so renders count toward
the server's limit of heavy jobs at once instead of two per document without a limit across the server. A render that
finds no token free waits and is tried again every second, until a token is free or a newer change of the container
replaces it; it is never dropped. One worker per document means a render waits behind that document's running export
(D1882). The server makes no PDF (D901), and rasterising runs inside an export, already in the worker.**

**Notes.** Owner, 2026-12-06 (#857, Q6, Q7). The render tools already ran as subprocesses of their own; on the loop
stayed the SVG's check and size, the cache's reads and writes, the job folder and the first LaTeX job's fontconfig.
Each xelatex may take up to 2 GiB. The render cache's plain SVG of sealed documents (Q8) is a finding of its own,
issue #858.
