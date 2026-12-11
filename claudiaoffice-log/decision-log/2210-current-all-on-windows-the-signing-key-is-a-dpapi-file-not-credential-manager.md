---
id: D2210
title: "On Windows the signing key is kept in a file protected by DPAPI, not in Credential Manager"
status: current
applies-to: all
date: 2026-12-11
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #914; branch e2-14-pgp-signing-windows)"
supersedes: []
superseded-by: []
---

# D2210 · On Windows the signing key is kept in a file protected by DPAPI, not in Credential Manager

**Decided by the owner on 2026-12-11 (Taiga E2.14, #914).**

The Windows desktop app keeps the person's signing key (still locked by its passphrase, D2201) in
`%LOCALAPPDATA%\Claudia\signing-key.dpapi`, protected with Windows' data protection for the current user (DPAPI,
`CurrentUser`): only her Windows account on this computer can open it. `%LOCALAPPDATA%` does not roam to other
computers, so the key stays on its device (D2201).

**Notes.** Rejected: Credential Manager, Windows' own store and the counterpart of the Mac's keychain and Linux's
Secret Service, because one entry holds at most 2,560 bytes (`CRED_MAX_CREDENTIAL_BLOB_SIZE`): a GnuPG RSA-3072 key is
already 2,706 bytes armored, and RSA-4096 keys are larger. Splitting a key over several entries, or using Credential
Manager only when the key fits, was rejected as two ways of doing one thing. Credential Manager protects its entries
with DPAPI too, so the protection is the same; the person does not see the key listed in Credential Manager.
