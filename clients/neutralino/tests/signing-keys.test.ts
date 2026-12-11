// The signing core (E2.14 #914, D2201, D2206): importing and creating a key on the device with openpgp.js.
// The fixtures are throwaway keys made by GnuPG 2.4.8, all with the passphrase "test passphrase". ed25519-gnupg is one
// that pysequoia 0.1.36 could not import (the spike behind D2206), kept as the case that decided the library.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import * as openpgp from 'openpgp'
import { describe, expect, it } from 'vitest'
import { KeyRefused, createKey, describeKey, importKey, shortFingerprint } from '../src/signing/keys.js'

const PASSPHRASE = 'test passphrase'
const fixture = (name: string) => readFileSync(join(import.meta.dirname, 'fixtures', 'signing', name), 'utf8')

async function refusal(promise: Promise<unknown>): Promise<string> {
  try {
    await promise
  } catch (error) {
    if (error instanceof KeyRefused) return error.problem
    throw error
  }
  throw new Error('the key was not refused')
}

describe('importing a key', () => {
  it.each(['ed25519-gnupg', 'rsa3072-gnupg', 'nistp256-gnupg'])('imports %s as GnuPG exports it', async (name) => {
    const held = await importKey(fixture(`${name}.sec.asc`), PASSPHRASE)
    expect(held.info.fingerprint).toMatch(/^[0-9A-F]{40}$/)
    expect(held.info.userIds[0]).toContain('(Claudia test key)')
  })

  it('reads the same fingerprint and creation date as the public key says', async () => {
    const held = await importKey(fixture('ed25519-gnupg.sec.asc'), PASSPHRASE)
    const published = await openpgp.readKey({ armoredKey: fixture('ed25519-gnupg.pub.asc') })
    expect(held.info.fingerprint).toBe(published.getFingerprint().toUpperCase())
    expect(held.info.created.getTime()).toBe(published.getCreationTime().getTime())
  })

  it('[must not break: E2.14] gives a public key that holds no secret, as the server takes it', async () => {
    // The key risk of D2201 on the device: the bytes that go to a document are the public key and nothing more.
    const held = await importKey(fixture('ed25519-gnupg.sec.asc'), PASSPHRASE)
    const sent = await openpgp.readKey({ binaryKey: held.publicKey })
    expect(sent.isPrivate()).toBe(false)
    expect(sent.getFingerprint().toUpperCase()).toBe(held.info.fingerprint)
    expect(held.publicKey[0]! & 0x80).toBe(0x80) // binary OpenPGP packets, not armored text
  })

  it('keeps the private key locked by its passphrase', async () => {
    const held = await importKey(fixture('ed25519-gnupg.sec.asc'), PASSPHRASE)
    const kept = await openpgp.readPrivateKey({ armoredKey: held.locked })
    expect(kept.isDecrypted()).toBe(false)
    await expect(openpgp.decryptKey({ privateKey: kept, passphrase: PASSPHRASE })).resolves.toBeTruthy()
  })

  it('refuses a wrong passphrase', async () => {
    expect(await refusal(importKey(fixture('ed25519-gnupg.sec.asc'), 'wrong'))).toBe('wrong_passphrase')
  })

  it('refuses a public key alone', async () => {
    expect(await refusal(importKey(fixture('ed25519-gnupg.pub.asc'), PASSPHRASE))).toBe('no_private_key')
  })

  it('refuses a key that can no longer sign', async () => {
    expect(await refusal(importKey(fixture('expired-gnupg.sec.asc'), PASSPHRASE))).toBe('cannot_sign')
  })

  it.each([['not a key at all'], [new Uint8Array([1, 2, 3])]])('refuses what is not a key', async (data) => {
    expect(await refusal(importKey(data, PASSPHRASE))).toBe('not_a_key')
  })

  it('reads a binary key file as well as an armored one', async () => {
    const armored = await openpgp.readPrivateKey({ armoredKey: fixture('ed25519-gnupg.sec.asc') })
    const held = await importKey(armored.write(), PASSPHRASE)
    expect(held.info.fingerprint).toBe(armored.getFingerprint().toUpperCase())
  })

  it('locks a key that had no passphrase with the one given', async () => {
    const { privateKey } = await openpgp.generateKey({ userIDs: [{ name: 'Open' }], format: 'object' })
    const held = await importKey(privateKey.armor(), PASSPHRASE)
    const kept = await openpgp.readPrivateKey({ armoredKey: held.locked })
    expect(kept.isDecrypted()).toBe(false)
  })

  it('wants a passphrase', async () => {
    expect(await refusal(importKey(fixture('ed25519-gnupg.sec.asc'), ''))).toBe('no_passphrase')
  })
})

describe('describing a kept key', () => {
  it('reads what the dialog shows and the public key from the locked key, without its passphrase', async () => {
    const held = await importKey(fixture('ed25519-gnupg.sec.asc'), PASSPHRASE)
    const described = await describeKey(held.locked)
    expect(described.info).toEqual(held.info)
    expect(Buffer.from(described.publicKey)).toEqual(Buffer.from(held.publicKey))
  })

  it('refuses what is not a locked private key', async () => {
    expect(await refusal(describeKey(fixture('ed25519-gnupg.pub.asc')))).toBe('no_private_key')
    expect(await refusal(describeKey('nonsense'))).toBe('not_a_key')
  })
})

describe('creating a key', () => {
  it('makes an Ed25519 key with the name and email, locked by the passphrase, that can sign', async () => {
    const date = new Date('2026-12-10T12:00:00Z')
    const held = await createKey({ name: 'Tobi Berger', email: 'tobi@example.org' }, PASSPHRASE, date)
    expect(held.info.userIds).toEqual(['Tobi Berger <tobi@example.org>'])
    expect(held.info.created.getTime()).toBe(date.getTime())
    const kept = await openpgp.readPrivateKey({ armoredKey: held.locked })
    expect(kept.isDecrypted()).toBe(false)
    expect(kept.getAlgorithmInfo().algorithm).toBe('eddsaLegacy')
    const unlocked = await openpgp.decryptKey({ privateKey: kept, passphrase: PASSPHRASE })
    await expect(unlocked.getSigningKey(undefined, date)).resolves.toBeTruthy()
  })

  it('wants a passphrase', async () => {
    expect(await refusal(createKey({ name: 'Tobi', email: 'tobi@example.org' }, ''))).toBe('no_passphrase')
  })
})

describe('the fingerprint as the dialog shows it', () => {
  it('is the first and last eight digits in groups of four', () => {
    expect(shortFingerprint('9F3AE2B0112233445566778899AABBCCB271008A')).toBe('9F3A E2B0 … B271 008A')
  })
})
