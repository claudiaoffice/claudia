// The signing key on this device (E2.14 #914): importing or creating it, with openpgp.js, the one OpenPGP
// implementation (D2206). The private key never leaves the device (D2201): what this module hands out for a document is
// `publicKey`, and what is kept is `locked`, the private key still sealed by its passphrase.
//
// This file imports openpgp.js and nothing of Node's, so that the Linux shell can bundle the same code for the page it
// signs in (D2206); keeping the key is the shell's own business (key-store.ts).
import * as openpgp from 'openpgp'

/** Why a key was not taken. The dialog says it in the person's words (signing-key.feature). */
export type KeyProblem = 'not_a_key' | 'no_private_key' | 'wrong_passphrase' | 'cannot_sign' | 'no_passphrase'

export class KeyRefused extends Error {
  constructor(
    readonly problem: KeyProblem,
    message: string,
  ) {
    super(message)
    this.name = 'KeyRefused'
  }
}

/** What the dialog shows of a key. */
export interface SigningKeyInfo {
  /** The full fingerprint, upper-case hex. */
  fingerprint: string
  created: Date
  /** The key's own user ids, as `Name <email>`. */
  userIds: string[]
}

/** A key as the device holds it. */
export interface HeldKey {
  info: SigningKeyInfo
  /** The private key, armored and locked by its passphrase: what the key store keeps. */
  locked: string
  /** The public key as binary OpenPGP packets: what a document gets (D2207). */
  publicKey: Uint8Array
}

export interface Person {
  name: string
  email: string
}

/** Import a private key from a file, armored or binary, and check `passphrase` opens it and that it can sign. A key
 * that had no passphrase is locked with `passphrase`; one that had one keeps it. */
export async function importKey(file: string | Uint8Array, passphrase: string): Promise<HeldKey> {
  requirePassphrase(passphrase)
  const key = await readPrivate(file)
  const unlocked = key.isDecrypted() ? key : await unlock(key, passphrase)
  await requireSigning(unlocked)
  const locked = key.isDecrypted() ? await openpgp.encryptKey({ privateKey: unlocked, passphrase }) : key
  return held(locked, unlocked)
}

/** Create an Ed25519 key, the kind GnuPG makes by default, with no expiry, locked by `passphrase`. */
export async function createKey(person: Person, passphrase: string, date: Date = new Date()): Promise<HeldKey> {
  requirePassphrase(passphrase)
  const { privateKey } = await openpgp.generateKey({
    type: 'ecc',
    curve: 'ed25519Legacy',
    userIDs: [person],
    passphrase,
    date,
    format: 'object',
  })
  const unlocked = await openpgp.decryptKey({ privateKey, passphrase })
  return held(privateKey, unlocked)
}

/** What a kept key is, read from `locked` without its passphrase: OpenPGP keeps the public parts of a locked key
 * readable, so the dialog shows the fingerprint and a document gets the public key without unlocking anything. */
export async function describeKey(locked: string): Promise<HeldKey> {
  const key = await readPrivate(locked)
  return held(key, key)
}

/** The fingerprint as the mock-up draws it: the first and last eight digits, in groups of four. */
export function shortFingerprint(fingerprint: string): string {
  const groups = (digits: string) => digits.match(/.{1,4}/g)!.join(' ')
  return `${groups(fingerprint.slice(0, 8))} … ${groups(fingerprint.slice(-8))}`
}

function requirePassphrase(passphrase: string): void {
  if (!passphrase) throw new KeyRefused('no_passphrase', 'A signing key is kept locked by a passphrase.')
}

async function readPrivate(file: string | Uint8Array): Promise<openpgp.PrivateKey> {
  let key: openpgp.Key
  try {
    key = typeof file === 'string' ? await openpgp.readKey({ armoredKey: file }) : await openpgp.readKey({ binaryKey: file })
  } catch {
    throw new KeyRefused('not_a_key', 'This file holds no OpenPGP key.')
  }
  if (!key.isPrivate()) {
    throw new KeyRefused('no_private_key', 'This file holds no private key. Signing needs the key you keep secret.')
  }
  return key
}

async function unlock(key: openpgp.PrivateKey, passphrase: string): Promise<openpgp.PrivateKey> {
  try {
    return await openpgp.decryptKey({ privateKey: key, passphrase })
  } catch {
    throw new KeyRefused('wrong_passphrase', 'The passphrase does not open this key.')
  }
}

async function requireSigning(key: openpgp.PrivateKey): Promise<void> {
  try {
    await key.getSigningKey()
  } catch (error) {
    const reason = error instanceof Error ? error.message : String(error)
    throw new KeyRefused('cannot_sign', `This key can no longer sign: ${reason}`)
  }
}

function held(locked: openpgp.PrivateKey, unlocked: openpgp.PrivateKey): HeldKey {
  return {
    info: {
      fingerprint: unlocked.getFingerprint().toUpperCase(),
      created: unlocked.getCreationTime(),
      userIds: unlocked.getUserIDs(),
    },
    locked: locked.armor(),
    publicKey: unlocked.toPublic().write(),
  }
}
