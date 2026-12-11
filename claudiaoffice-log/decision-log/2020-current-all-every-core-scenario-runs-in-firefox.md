---
id: D2020
title: "Every @core scenario runs in Firefox on every push; @firefox adds @extended ones"
status: current
applies-to: all
date: 2026-12-04
round: "PROC-79 and PROC-80 (branch proc-79-80-e2e-reporting)"
supersedes: []
superseded-by: []
---

# D2020 · Every `@core` scenario runs in Firefox on every push; `@firefox` adds `@extended` ones

**Decided 2026-12-04** by the owner, of three choices: `@core` implies Firefox (taken); tag the 243 scenarios one by one;
keep `@firefox` a choice and change the README.

**Rule.** In Firefox (`CLAUDIA_E2E_BROWSER=firefox`) `tests/e2e/specs/conftest.py` keeps every `@core` scenario and the
`@extended` ones tagged `@firefox`. CI's Firefox job runs them on every push. A step file does not skip a scenario
because of the browser.

**Why.** Firefox is the browser people test the web app in (PROC-59), and the `@core` journeys are the ones that must
always work. With an opt-in tag, 243 of 430 `@core` scenarios had never run in Firefox: a new scenario was missed
unless somebody remembered the tag. A rule in one place cannot be forgotten.

**Consequences.** The Firefox job about doubles (16 minutes for 166 scenarios on 2026-12-03); its limit goes from 30 to
60 minutes, and it installs poppler as the Chromium job does, for the print scenarios. `@firefox` on a `@core` scenario
is now redundant; it is left where it is. A `@core` scenario that fails in Firefox is a bug of the app or of its step
code, logged and fixed, or tagged `@pending:<bug>` until it is. This replaces answer O6 of `notes/e2e-rework-plan.md`
(`@firefox` on every push, every `@core` scenario nightly; the nightly run was never built).
