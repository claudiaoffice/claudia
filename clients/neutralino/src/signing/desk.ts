// What the core does with the page's `signing_*` requests (E2.14 #914, D2209): the counterpart of the Linux shell's
// clients/linux/src/claudia_shell_gtk/signing_desk.py, with the same flows and the same answers.
//
//  - `signing_status`: the kept key, described without its passphrase, and whether signing is on;
//  - `signing_import`: the Open dialog, the passphrase window, the key checked (page.ts), kept (key-store.ts), on;
//  - `signing_create`: the passphrase window (asked twice there), the key made, then as above;
//  - `signing_turn`: on (needs a key) or off (keeps it).
//
// The page is told what its dialog shows and the public key a document gets (D2207), never the passphrase, the key
// file or the private key (D2209). Import and create open windows of the desktop app, so one of them at a time: while
// one is under way, another is answered at once as busy. Status and on/off open nothing and are always answered.
// Every part is handed in, so this is tested with fakes; nothing of Neutralino or the Mac is known here.

import type { SigningKeyInfo, SigningOutcome } from '../contract.js'
import { KeyStoreProblem, type KeyStore } from './key-store.js'
import type { KeyAnswer, SigningReply } from './page.js'

/** A `signing_*` request of the page, as the bridge checked it. */
export type SigningRequest =
  | { type: 'signing_status'; request: string }
  | { type: 'signing_import'; request: string }
  | { type: 'signing_create'; request: string; name: string; email: string }
  | { type: 'signing_turn'; request: string; on: boolean }

/** The answer, `signing_state` of the contract without its type. */
export interface SigningAnswer {
  request: string
  outcome: SigningOutcome
  on: boolean
  key?: SigningKeyInfo
  problem?: string
  message?: string
}

/** `unlock`: an imported key's passphrase, asked once; `new`: a new key's, asked twice. */
export type PassphraseKind = 'unlock' | 'new'

export interface SigningDeskOptions {
  store: KeyStore
  /** Checks, makes and describes keys (page.ts `handleSigningRequest`). */
  keys: (request: Record<string, unknown>) => Promise<SigningReply>
  /** The Open dialog for a key file: its bytes, or `null` when the person closed it (or it could not be read). */
  chooseFile: () => Promise<Uint8Array | null>
  /** The desktop app's passphrase window: the passphrase, or `null` when the person closed it. */
  askPassphrase: (kind: PassphraseKind) => Promise<string | null>
  loadOn: () => boolean
  saveOn: (on: boolean) => void
  send: (answer: SigningAnswer) => void
  log?: (message: string) => void
}

/** The contract's limit for a public key in one message (base64). */
const MAX_PUBLIC_KEY_TEXT = 48 * 1024

type Details = { key?: KeyAnswer; problem?: string; message?: string }

export class SigningDesk {
  /** The request whose windows are open (import, create): only one at a time. */
  private dialog: string | null = null

  constructor(private readonly options: SigningDeskOptions) {}

  /** Do what a checked request asks; the answer is one `signing_state`. Never throws. */
  handle(request: SigningRequest): void {
    void this.run(request).catch((problem: Error) => {
      this.options.log?.(`signing ${request.request}: ${problem.message}`)
      this.finish(request.request, { outcome: 'failed', on: false, message: problem.message })
    })
  }

  private async run(request: SigningRequest): Promise<void> {
    const id = request.request
    if (request.type === 'signing_import' || request.type === 'signing_create') {
      if (this.dialog !== null) {
        // answered at once; the request under way goes on
        this.options.send({ request: id, outcome: 'refused', on: false, problem: 'busy', message: 'Another signing dialog is open.' })
        return
      }
      this.dialog = id
    }
    switch (request.type) {
      case 'signing_import':
        return this.importKey(id)
      case 'signing_create':
        return this.withPassphrase(id, 'new', (passphrase) => ({ op: 'create', name: request.name, email: request.email, passphrase }))
      case 'signing_turn':
        return this.turn(id, request.on)
      default:
        return this.answer(id, 'done')
    }
  }

  private async importKey(id: string): Promise<void> {
    const file = await this.options.chooseFile()
    if (file === null) return this.answer(id, 'cancelled')
    const encoded = Buffer.from(file).toString('base64')
    return this.withPassphrase(id, 'unlock', (passphrase) => ({ op: 'import', file: encoded, passphrase }))
  }

  private async withPassphrase(id: string, kind: PassphraseKind, build: (passphrase: string) => Record<string, unknown>): Promise<void> {
    const passphrase = await this.options.askPassphrase(kind)
    if (passphrase === null) return this.answer(id, 'cancelled')
    const reply = await this.options.keys({ id, ...build(passphrase) })
    if (!reply.ok) {
      if (reply.problem === 'bad_request') return this.answer(id, 'failed', { message: reply.message })
      return this.answer(id, 'refused', { problem: reply.problem, message: reply.message })
    }
    if (reply.key.publicKey.length > MAX_PUBLIC_KEY_TEXT) {
      const message = 'This key is too large to give to documents: it carries too many signatures.'
      return this.answer(id, 'refused', { problem: 'too_large', message })
    }
    try {
      await this.options.store.save(reply.key.locked)
    } catch (problem) {
      if (!(problem instanceof KeyStoreProblem)) throw problem
      return this.answer(id, 'failed', { message: problem.message })
    }
    this.options.saveOn(true)
    return this.answer(id, 'done', { key: reply.key })
  }

  private async turn(id: string, on: boolean): Promise<void> {
    if (on) {
      let kept: string | null
      try {
        kept = await this.options.store.load()
      } catch (problem) {
        if (!(problem instanceof KeyStoreProblem)) throw problem
        return this.finish(id, { outcome: 'failed', on: false, message: problem.message })
      }
      if (kept === null) return this.answer(id, 'refused', { problem: 'no_key', message: 'There is no signing key on this device yet.' })
    }
    this.options.saveOn(on)
    return this.answer(id, 'done')
  }

  /** End the request with how things stand now: a key just kept is shown as it is; otherwise the kept one is
   * described anew (its public parts open without the passphrase). */
  private async answer(id: string, outcome: SigningOutcome, details: Details = {}): Promise<void> {
    const extra = { ...(details.problem !== undefined ? { problem: details.problem } : {}), ...(details.message !== undefined ? { message: details.message } : {}) }
    if (details.key !== undefined) return this.finish(id, { outcome, on: true, key: shown(details.key), ...extra })
    let kept: string | null
    try {
      kept = await this.options.store.load()
    } catch (problem) {
      if (!(problem instanceof KeyStoreProblem)) throw problem
      return this.finish(id, { outcome: 'failed', on: false, message: details.message ?? problem.message })
    }
    if (kept === null) return this.finish(id, { outcome, on: false, ...extra })
    const described = await this.options.keys({ id, op: 'describe', locked: kept })
    const on = this.options.loadOn()
    this.finish(id, { outcome, on, ...(described.ok ? { key: shown(described.key) } : {}), ...extra })
  }

  private finish(id: string, answer: Omit<SigningAnswer, 'request'>): void {
    if (this.dialog === id) this.dialog = null
    this.options.send({ request: id, ...answer })
  }
}

/** What the page may know of a key (D2209): not `locked`. */
function shown(key: KeyAnswer): SigningKeyInfo {
  return { fingerprint: key.fingerprint, short: key.short, created: key.created, user_ids: [...key.userIds], public_key: key.publicKey }
}
