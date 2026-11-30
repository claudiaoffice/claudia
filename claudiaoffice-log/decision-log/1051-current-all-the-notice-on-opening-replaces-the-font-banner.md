---
id: D1051
title: "The notice on opening replaces the font banner: only a missing font or another version, one line, Fonts… and Dismiss"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: [D1320]
superseded-by: []
---

# D1051 · The notice on opening replaces the font banner: only a missing font or another version, one line, Fonts… and Dismiss

**Settled by the owner on 2026-11-30 (E3.13 slice i, `mockups/fonts-10-replace-and-notice.svg` A).** When a document
opens, one line under the header bar names the fonts by which its pages may break differently: those that are
*missing* and those shown in *another version*. A same-width *stand-in* is quiet. The line has **Fonts…**, which opens
Format ▸ Style ▸ Fonts…, and **Dismiss**. Once dismissed, it stays away for that person and that document; another
person who opens the document still sees it. It replaces the banner of D1306 (`FontReportBanner`), and with it "Get"
(D1320): getting a font is Add font… and Add to server… in the dialog (slice k).

**Where.** `web/app/components/FontNotice.vue` draws what `noticeSentence` (`web/app/lib/fonts-in-document.ts`) says
of the rows of `fonts_in_document`. The server method `font_report` is removed with its tests: no client called it
any more. The dismissal is kept in the browser under one key per server, document and person (`claudia.fonts-notice`),
the way the AI mode of D262 is kept.

**Consequences.** A person who opens the same document on another computer or in another browser sees the notice
again until she dismisses it there: no server keeps a person's choices about a document. D1306 stays: the check runs
when a document opens and never blocks it; only how it is shown changed. **Supersedes D1306 in part** (with D1056 and
D1057): its one-click offer to get a missing font is replaced by Fonts… (owner, 2026-11-30).
