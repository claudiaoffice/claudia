// The core's signing desk (E2.14 #914, D2209) with fakes for the key store, the keys, the Open dialog and the
// passphrase window: the flows, their answers, and that the page never learns the passphrase or the private key.
import { describe, expect, it } from 'vitest'
import { SigningDesk, type SigningAnswer, type SigningDeskOptions } from '../src/signing/desk.js'
import { KeyStoreProblem, type KeyStore } from '../src/signing/key-store.js'
import type { KeyAnswer, SigningReply } from '../src/signing/page.js'

const settle = () => new Promise((resolve) => setTimeout(resolve, 0))

const KEY: KeyAnswer = {
  fingerprint: 'A'.repeat(40),
  short: 'AAAA AAAA',
  created: '2026-12-11T10:00:00.000Z',
  userIds: ['Anna <anna@example.org>'],
  locked: '-----BEGIN PGP PRIVATE KEY BLOCK-----locked',
  publicKey: 'cHVibGlj',
}
const SHOWN = { fingerprint: KEY.fingerprint, short: KEY.short, created: KEY.created, user_ids: KEY.userIds, public_key: KEY.publicKey }

function memoryStore(kept: string | null = null): KeyStore & { kept: string | null } {
  return {
    kept,
    async load() {
      return this.kept
    },
    async save(locked) {
      this.kept = locked
    },
    async remove() {
      this.kept = null
    },
  }
}

function setup(overrides: Partial<SigningDeskOptions> = {}) {
  const sent: SigningAnswer[] = []
  const asked: Array<Record<string, unknown>> = []
  const store = memoryStore()
  let on = false
  const options: SigningDeskOptions = {
    store,
    keys: async (request): Promise<SigningReply> => {
      asked.push(request)
      return { id: String(request.id), ok: true, key: KEY }
    },
    chooseFile: async () => new Uint8Array([1, 2, 3]),
    askPassphrase: async () => 'correct horse',
    loadOn: () => on,
    saveOn: (value) => {
      on = value
    },
    send: (answer) => sent.push(answer),
    ...overrides,
  }
  return { desk: new SigningDesk(options), sent, asked, store: (options.store as ReturnType<typeof memoryStore>) ?? store, isOn: () => on }
}

describe('SigningDesk', () => {
  it('says there is no key and signing is off on a new device', async () => {
    const { desk, sent } = setup()
    desk.handle({ type: 'signing_status', request: 's1' })
    await settle()
    expect(sent).toEqual([{ request: 's1', outcome: 'done', on: false }])
  })

  it('creates a key with the passphrase of its window, keeps it, turns signing on, and shows no private key', async () => {
    const kinds: string[] = []
    const { desk, sent, asked, store, isOn } = setup({ askPassphrase: async (kind) => (kinds.push(kind), 'correct horse') })
    desk.handle({ type: 'signing_create', request: 'c1', name: 'Anna', email: 'anna@example.org' })
    await settle()
    expect(kinds).toEqual(['new'])
    expect(asked).toEqual([{ id: 'c1', op: 'create', name: 'Anna', email: 'anna@example.org', passphrase: 'correct horse' }])
    expect(store.kept).toBe(KEY.locked)
    expect(isOn()).toBe(true)
    expect(sent).toEqual([{ request: 'c1', outcome: 'done', on: true, key: SHOWN }])
    expect(JSON.stringify(sent)).not.toContain('correct horse')
    expect(JSON.stringify(sent)).not.toContain('PRIVATE')
  })

  it('imports the chosen file as base64 with the passphrase asked to unlock it', async () => {
    const kinds: string[] = []
    const { desk, sent, asked } = setup({ askPassphrase: async (kind) => (kinds.push(kind), 'secret words') })
    desk.handle({ type: 'signing_import', request: 'i1' })
    await settle()
    expect(kinds).toEqual(['unlock'])
    expect(asked[0]).toEqual({ id: 'i1', op: 'import', file: 'AQID', passphrase: 'secret words' })
    expect(sent).toEqual([{ request: 'i1', outcome: 'done', on: true, key: SHOWN }])
  })

  it('answers cancelled when the Open dialog or the passphrase window is closed', async () => {
    const closedFile = setup({ chooseFile: async () => null })
    closedFile.desk.handle({ type: 'signing_import', request: 'i1' })
    const closedWindow = setup({ askPassphrase: async () => null })
    closedWindow.desk.handle({ type: 'signing_create', request: 'c1', name: 'A', email: 'a@b.c' })
    await settle()
    expect(closedFile.sent).toEqual([{ request: 'i1', outcome: 'cancelled', on: false }])
    expect(closedWindow.sent).toEqual([{ request: 'c1', outcome: 'cancelled', on: false }])
    expect(closedWindow.asked).toEqual([])
  })

  it('passes a refusal of the key on with its problem, and keeps nothing', async () => {
    const { desk, sent, store } = setup({ keys: async (r) => ({ id: String(r.id), ok: false, problem: 'wrong_passphrase', message: 'The passphrase does not open this key.' }) })
    desk.handle({ type: 'signing_import', request: 'i1' })
    await settle()
    expect(store.kept).toBeNull()
    expect(sent).toEqual([{ request: 'i1', outcome: 'refused', on: false, problem: 'wrong_passphrase', message: 'The passphrase does not open this key.' }])
  })

  it('refuses a public key too large for one message', async () => {
    const { desk, sent, store } = setup({ keys: async (r) => ({ id: String(r.id), ok: true, key: { ...KEY, publicKey: 'A'.repeat(48 * 1024 + 4) } }) })
    desk.handle({ type: 'signing_create', request: 'c1', name: 'A', email: 'a@b.c' })
    await settle()
    expect(store.kept).toBeNull()
    expect(sent[0]).toMatchObject({ outcome: 'refused', problem: 'too_large' })
  })

  it('says failed with the keychain\'s words when the key cannot be kept, and can be asked again', async () => {
    const store = memoryStore()
    store.save = async () => {
      throw new KeyStoreProblem('User interaction is not allowed.')
    }
    const { desk, sent } = setup({ store })
    desk.handle({ type: 'signing_create', request: 'c1', name: 'A', email: 'a@b.c' })
    await settle()
    expect(sent[0]).toEqual({ request: 'c1', outcome: 'failed', on: false, message: 'User interaction is not allowed.' })
    desk.handle({ type: 'signing_create', request: 'c2', name: 'A', email: 'a@b.c' })
    await settle()
    expect(sent[1]).toMatchObject({ request: 'c2', outcome: 'failed' }) // not refused as busy
  })

  it('allows one dialog at a time and answers a status while it is open', async () => {
    let give: (passphrase: string | null) => void = () => {}
    const { desk, sent } = setup({ askPassphrase: () => new Promise((resolve) => (give = resolve)) })
    desk.handle({ type: 'signing_create', request: 'c1', name: 'A', email: 'a@b.c' })
    await settle()
    desk.handle({ type: 'signing_import', request: 'i2' })
    desk.handle({ type: 'signing_status', request: 's3' })
    await settle()
    expect(sent).toEqual([
      { request: 'i2', outcome: 'refused', on: false, problem: 'busy', message: 'Another signing dialog is open.' },
      { request: 's3', outcome: 'done', on: false },
    ])
    give('correct horse')
    await settle()
    expect(sent[2]).toMatchObject({ request: 'c1', outcome: 'done', on: true })
  })

  it('turns signing on only with a key, and off keeping the key', async () => {
    const { desk, sent, store, isOn } = setup()
    desk.handle({ type: 'signing_turn', request: 't1', on: true })
    await settle()
    expect(sent[0]).toMatchObject({ request: 't1', outcome: 'refused', problem: 'no_key', on: false })
    store.kept = KEY.locked
    desk.handle({ type: 'signing_turn', request: 't2', on: true })
    await settle()
    expect(isOn()).toBe(true)
    expect(sent[1]).toEqual({ request: 't2', outcome: 'done', on: true, key: SHOWN })
    desk.handle({ type: 'signing_turn', request: 't3', on: false })
    await settle()
    expect(store.kept).toBe(KEY.locked)
    expect(sent[2]).toEqual({ request: 't3', outcome: 'done', on: false, key: SHOWN })
  })

  it('describes the kept key without its passphrase', async () => {
    const { desk, asked, store } = setup()
    store.kept = KEY.locked
    desk.handle({ type: 'signing_status', request: 's1' })
    await settle()
    expect(asked).toEqual([{ id: 's1', op: 'describe', locked: KEY.locked }])
  })

  it('answers failed when the keychain cannot be read', async () => {
    const store = memoryStore()
    store.load = async () => {
      throw new KeyStoreProblem('The keychain is locked.')
    }
    const { desk, sent } = setup({ store })
    desk.handle({ type: 'signing_status', request: 's1' })
    await settle()
    expect(sent).toEqual([{ request: 's1', outcome: 'failed', on: false, message: 'The keychain is locked.' }])
  })

  it('answers failed, never throws, when a part breaks unexpectedly', async () => {
    const logged: string[] = []
    const { desk, sent } = setup({ askPassphrase: async () => Promise.reject(new Error('osascript ended with 1')), log: (m) => logged.push(m) })
    desk.handle({ type: 'signing_create', request: 'c1', name: 'A', email: 'a@b.c' })
    await settle()
    expect(sent).toEqual([{ request: 'c1', outcome: 'failed', on: false, message: 'osascript ended with 1' }])
    expect(logged).toEqual(['signing c1: osascript ended with 1'])
  })
})
