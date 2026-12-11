---
id: D1440
title: "The web session's open restore proposal is `state.restoreProposal`, so that it is not one letter away from composes' `state.proposals`"
status: current
applies-to: all
date: 2026-11-30
round: "The remaining renames of E1.18 (branch e1-18-remaining-names)"
supersedes: []
superseded-by: []
---

# D1440 · `state.restoreProposal`

After D1439 the web's base session had `state.proposal` (the one open proposal to restore a checkpoint or a step, or
to switch branch: a `RestoreProposal`) and the text session `state.proposals` (composes' proposals). The owner decided,
on 2026-11-30, that the first is `state.restoreProposal`.

Names only. The welcome's key on the wire stays `proposal` (the server's `restore_proposed` event and the welcome are
not renamed by this decision); the history panel's `myProposal` reads `state.restoreProposal`.
