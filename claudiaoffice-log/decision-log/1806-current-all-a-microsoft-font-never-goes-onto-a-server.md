---
id: D1806
title: "A font that comes with Windows or Office never goes onto a server; it may still be kept in a document"
status: current
applies-to: all
date: 2026-12-01
round: "Get open fonts from font sources (E3.13 slice d, branch font-sources)"
supersedes: []
superseded-by: []
---

# D1806 · A font that comes with Windows or Office never goes onto a server; it may still be kept in a document

**Settled by the owner on 2026-12-01 (grilling Q27, answer a; bug CODE-148).** Microsoft's font FAQ forbids copying the
fonts supplied with its products to a server and converting them to other formats; a document may carry them where
their embedding bits allow (D1048).

* **Recognised by a shipped list:** the families Microsoft supplies with Windows and Office (Calibri, Cambria, Candara,
  Consolas, Constantia, Corbel, Segoe UI, Aptos, Arial, Times New Roman, Courier New, Georgia, Verdana, Tahoma,
  Trebuchet MS, …), each matched by family name **and** by the font's own fields: OS/2 vendor `MS  ` or a copyright or
  trademark naming Microsoft; for the families Monotype made for Windows (Arial, Times New Roman, Courier New, …),
  whose files name only Monotype (vendor `TMC ` or `MONO`), a Monotype copyright. A font of the same name from someone
  else (a free clone) is not refused. **Known limit:** a copy of Arial an organisation bought from Monotype with a
  server licence is refused too; the way round is a font collection an operator puts in a `--fonts` folder, which the
  check does not touch.
* **Refused for the server in words**, in every way onto it: Add font… ▸ *Add to <server>* (D1057), *Add to server…*
  on a Kept row (D1058), Server settings ▸ Fonts ▸ Add fonts… and Add files…: "Calibri comes with Windows or Office;
  its licence lets it travel inside a document, not onto a server." Nothing is added. The page may hide *Add to
  server…* on such a row; the server refuses whatever the page sends.
* **Only to this document stays as it is** (D1056).
* **Not chosen:** asking an administrator to confirm a licence for every other font whose licence is not stated (b, c).
  D1058's "licence not stated" stays as it is.

**Narrows D1057 and D1058.** The list lives beside the list of font sources in `claudia-fonts` (D1801) and is checked
by a test against the font fields it names.
