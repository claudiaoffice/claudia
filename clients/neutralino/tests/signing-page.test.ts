// The signing page's requests (E2.14 #914, D2206): what the Linux shell sends its own signing page, and what the
// Neutralino core will call the same way. A request is plain JSON (it crosses from Python into WebKit); a key file
// travels as base64 so a binary key survives; the answer is plain JSON again.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import * as openpgp from 'openpgp'
import { describe, expect, it } from 'vitest'
import { handleSigningRequest } from '../src/signing/page.js'

const PASSPHRASE = 'test passphrase'
const fixture = (name: string) => readFileSync(join(import.meta.dirname, 'fixtures', 'signing', name))
const base64 = (data: Uint8Array) => Buffer.from(data).toString('base64')

describe('handleSigningRequest', () => {
  it('imports an armored key file and answers the key as the shell keeps and sends it', async () => {
    const reply = await handleSigningRequest({
      id: 'r1',
      op: 'import',
      file: base64(fixture('ed25519-gnupg.sec.asc')),
      passphrase: PASSPHRASE,
    })
    expect(reply.id).toBe('r1')
    if (!reply.ok) throw new Error(reply.message)
    expect(reply.key.fingerprint).toMatch(/^[0-9A-F]{40}$/)
    expect(reply.key.short).toMatch(/^[0-9A-F]{4} [0-9A-F]{4} … [0-9A-F]{4} [0-9A-F]{4}$/)
    expect(new Date(reply.key.created).toISOString()).toBe(reply.key.created)
    expect(reply.key.locked).toContain('BEGIN PGP PRIVATE KEY BLOCK')
    const published = await openpgp.readKey({ binaryKey: Buffer.from(reply.key.publicKey, 'base64') })
    expect(published.isPrivate()).toBe(false)
  })

  it('imports a binary key file too', async () => {
    const armored = await openpgp.readPrivateKey({ armoredKey: fixture('ed25519-gnupg.sec.asc').toString('utf8') })
    const reply = await handleSigningRequest({ id: 'r2', op: 'import', file: base64(armored.write()), passphrase: PASSPHRASE })
    expect(reply.ok).toBe(true)
  })

  it('answers a refusal with its reason and words, not an error', async () => {
    const reply = await handleSigningRequest({
      id: 'r3',
      op: 'import',
      file: base64(fixture('ed25519-gnupg.sec.asc')),
      passphrase: 'wrong',
    })
    expect(reply).toEqual({ id: 'r3', ok: false, problem: 'wrong_passphrase', message: 'The passphrase does not open this key.' })
  })

  it('describes a kept key without its passphrase', async () => {
    const imported = await handleSigningRequest({ id: 'a', op: 'import', file: base64(fixture('ed25519-gnupg.sec.asc')), passphrase: PASSPHRASE })
    if (!imported.ok) throw new Error(imported.message)
    const described = await handleSigningRequest({ id: 'b', op: 'describe', locked: imported.key.locked })
    expect(described).toEqual({ ...imported, id: 'b' })
  })

  it('creates a key', async () => {
    const reply = await handleSigningRequest({ id: 'r4', op: 'create', name: 'Tobi Berger', email: 'tobi@example.org', passphrase: PASSPHRASE })
    if (!reply.ok) throw new Error(reply.message)
    expect(reply.key.userIds).toEqual(['Tobi Berger <tobi@example.org>'])
  })

  it.each([
    [null],
    ['import'],
    [{ id: 'r5' }],
    [{ id: 'r5', op: 'sign' }],
    [{ id: 'r5', op: 'import', file: 42, passphrase: PASSPHRASE }],
    [{ id: 'r5', op: 'create', name: 'Tobi', passphrase: PASSPHRASE }],
  ])('answers a request it does not understand as such: %j', async (request) => {
    const reply = await handleSigningRequest(request)
    expect(reply.ok).toBe(false)
    if (reply.ok) return
    expect(reply.problem).toBe('bad_request')
  })
})
