// The requests of the signing page (E2.14 #914, D2206): `import`, `create` and `describe` (a kept key, without its
// passphrase), one entry for every shell. The Linux shell sends them to a page
// of its own, through WebKit (signing-page-entry.ts); the Neutralino core calls this directly. A request is plain JSON
// that has crossed from another process, so it is checked here; a key file travels as base64 so that a binary key
// survives. Like keys.ts, nothing of Node's is imported.
import { KeyRefused, createKey, describeKey, importKey, shortFingerprint, type HeldKey, type KeyProblem } from './keys.js'

/** A key as a shell receives it: kept (`locked`), shown (`fingerprint`, `short`, `created`, `userIds`) and given to
 * documents (`publicKey`, base64 of the binary packets). */
export interface KeyAnswer {
  fingerprint: string
  short: string
  /** ISO 8601. */
  created: string
  userIds: string[]
  locked: string
  publicKey: string
}

export type SigningReply =
  | { id: string; ok: true; key: KeyAnswer }
  | { id: string; ok: false; problem: KeyProblem | 'bad_request'; message: string }

/** Do what `request` asks and answer it; never throws. */
export async function handleSigningRequest(request: unknown): Promise<SigningReply> {
  const id = isRecord(request) && typeof request.id === 'string' ? request.id : ''
  try {
    return { id, ok: true, key: answer(await perform(request)) }
  } catch (error) {
    if (error instanceof KeyRefused) return { id, ok: false, problem: error.problem, message: error.message }
    if (error instanceof BadRequest) return { id, ok: false, problem: 'bad_request', message: error.message }
    throw error
  }
}

class BadRequest extends Error {}

async function perform(request: unknown): Promise<HeldKey> {
  if (!isRecord(request) || typeof request.id !== 'string') throw new BadRequest('a request is an object with an id')
  if (request.op === 'import') {
    return importKey(keyFile(text(request, 'file')), text(request, 'passphrase'))
  }
  if (request.op === 'describe') {
    return describeKey(text(request, 'locked'))
  }
  if (request.op === 'create') {
    const person = { name: text(request, 'name'), email: text(request, 'email') }
    return createKey(person, text(request, 'passphrase'))
  }
  throw new BadRequest(`unknown request ${JSON.stringify(request.op)}`)
}

/** An armored key stays text (openpgp.js reads it as such); anything else is binary packets. */
function keyFile(encoded: string): string | Uint8Array {
  const bytes = Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0))
  const start = new TextDecoder().decode(bytes.subarray(0, 64)).trimStart()
  return start.startsWith('-----BEGIN PGP') ? new TextDecoder().decode(bytes) : bytes
}

function text(request: Record<string, unknown>, name: string): string {
  const value = request[name]
  if (typeof value !== 'string') throw new BadRequest(`"${name}" must be text`)
  return value
}

function answer(held: HeldKey): KeyAnswer {
  return {
    fingerprint: held.info.fingerprint,
    short: shortFingerprint(held.info.fingerprint),
    created: held.info.created.toISOString(),
    userIds: held.info.userIds,
    locked: held.locked,
    publicKey: toBase64(held.publicKey),
  }
}

/** Byte by byte: spreading a large key into `String.fromCharCode` can exceed the limit on arguments. */
function toBase64(bytes: Uint8Array): string {
  let binary = ''
  for (const byte of bytes) binary += String.fromCharCode(byte)
  return btoa(binary)
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}
