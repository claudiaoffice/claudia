// The TypeScript port of the shell contract (E5.12) against the contract itself: every message below is judged by
// the JSON schema in clients/contract/ *and* by `parse`, and the two must agree. Whatever the shell builds must pass
// the schema too.
import Ajv2020 from 'ajv/dist/2020.js'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import * as contract from '../src/contract.js'

const schema = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'contract', 'shell-contract.v1.schema.json'), 'utf8'))
// ajv is CommonJS: under NodeNext its default export arrives wrapped in `{ default }`
type AjvConstructor = new (options: { strict: boolean }) => { compile: (schema: unknown) => ((data: unknown) => boolean) }
const AjvClass = ((Ajv2020 as unknown as { default?: AjvConstructor }).default ?? Ajv2020) as unknown as AjvConstructor
const validate = new AjvClass({ strict: false }).compile(schema)
const SHELL = { name: 'neutralino', platform: 'macos', version: '0.1.0' } as const
const SERVER = { origin: 'https://a.example', label: 'A', custom: false }

// What the page may know of a signing key (E2.14, D2209).
const SIGNING_KEY = {
  fingerprint: '9F3AE2B0112233445566778899AABBCCB271008A',
  short: '9F3A E2B0 … B271 008A',
  created: '2026-11-07T09:00:00.000Z',
  user_ids: ['Tobi <tobi@example.org>'],
  public_key: 'xjMEZ0==',
}

const VALID: Array<[string, unknown]> = [
  ['hello', { type: 'hello', contract: 1, app: 'creates', frontend: '0.1.0' }],
  ['hello without an app', { type: 'hello', contract: 1 }],
  ['hello with an extra field', { type: 'hello', contract: 1, app: 'creates', future: true }],
  ['welcome', { type: 'welcome', contract: 1, shell: SHELL, capabilities: ['native-menu', 'actions', 'connect', 'servers'] }],
  ['welcome with a locale', { type: 'welcome', contract: 1, shell: SHELL, capabilities: [], locale: 'de-DE' }],
  ['welcome asking for an administrator (D1624)', { type: 'welcome', contract: 1, shell: SHELL, capabilities: [], ask_administrator: true }],
  ['action', { type: 'action', action: 'file.save' }],
  ['action with a target', { type: 'action', action: 'view.panel', target: 'on' }],
  ['action_state', { type: 'action_state', states: { 'file.save': { enabled: false }, 'view.panel': { checked: true, label: 'Panel' } } }],
  ['action_state with an entry left out and an empty menu (D1645)', { type: 'action_state', states: { 'insert.image': { enabled: false, visible: false } }, empty: { insert: 'x' } }],
  ['error', { type: 'error', code: 'bad_message', message: 'no' }],
  ['error with the versions', { type: 'error', code: 'unsupported_contract', message: 'no', supported: [1] }],
  ['connect', { type: 'connect', address: 'demo.example.org:8420' }],
  ['connect_failed', { type: 'connect_failed', code: 'wrong_app', message: 'That server runs another app.' }],
  ['servers', { type: 'servers', servers: [SERVER, { ...SERVER, origin: 'http://127.0.0.1:5000', local: true, custom: true }] }],
  ['no servers', { type: 'servers', servers: [] }],
  ['servers with the shared service (D1622)', { type: 'servers', servers: [{ ...SERVER, origin: 'http://127.0.0.1:8765', shared: true }] }],
  ['pick_file (D501)', { type: 'pick_file', request: 'f1-abc', accept: ['docx', 'odt'], title: 'Open a File' }],
  ['pick_file for any file', { type: 'pick_file', request: 'f1', accept: [] }],
  ['save_file', { type: 'save_file', request: 'f2', name: 'Budget 2027.xlsx', size: 1234, mime: 'application/vnd.ms-excel' }],
  ['save_file to print (D502)', { type: 'save_file', request: 'f3', name: 'pages.pdf', size: 0, purpose: 'print' }],
  ['file_chunk', { type: 'file_chunk', request: 'f2', index: 0, data: 'aGVsbG8=' }],
  ['file_done', { type: 'file_done', request: 'f2', chunks: 1 }],
  ['file_result picked', { type: 'file_result', request: 'f1', outcome: 'picked', name: 'a.docx', size: 5 }],
  ['file_result saved', { type: 'file_result', request: 'f2', outcome: 'saved', path: '/Users/ann/Documents/Budget 2027.xlsx' }],
  ['file_result failed', { type: 'file_result', request: 'f2', outcome: 'failed', message: 'The disk is full.' }],
  ['offer_file (D505)', { type: 'offer_file', request: 'd1', name: 'Budget.xlsx', size: 1234 }],
  ['signing_status (E2.14)', { type: 'signing_status', request: 's1' }],
  ['signing_import (D2209)', { type: 'signing_import', request: 's2' }],
  ['signing_create', { type: 'signing_create', request: 's3', name: 'Tobi Berger', email: 'tobi@example.org' }],
  ['signing_turn', { type: 'signing_turn', request: 's4', on: false }],
  ['signing_state off', { type: 'signing_state', request: 's1', outcome: 'done', on: false }],
  ['signing_state with a key', { type: 'signing_state', request: 's2', outcome: 'done', on: true, key: SIGNING_KEY }],
  ['signing_state cancelled', { type: 'signing_state', request: 's2', outcome: 'cancelled', on: false }],
  [
    'signing_state refused',
    { type: 'signing_state', request: 's2', outcome: 'refused', problem: 'wrong_passphrase', message: 'The passphrase does not open this key.', on: false },
  ],
  ['signing_state failed', { type: 'signing_state', request: 's2', outcome: 'failed', message: 'No keyring.', on: false }],
]

const UNDO_ON = { 'edit.undo': { enabled: true } }

const INVALID: Array<[string, unknown]> = [
  ['hello without a version', { type: 'hello' }],
  ['hello with version 0', { type: 'hello', contract: 0 }],
  ['hello with a version that is text', { type: 'hello', contract: '1' }],
  ['hello with an app that is not a word', { type: 'hello', contract: 1, app: 'Creates!' }],
  ['hello with a long frontend', { type: 'hello', contract: 1, frontend: 'x'.repeat(65) }],
  ['welcome without a shell', { type: 'welcome', contract: 1, capabilities: [] }],
  ['welcome with another platform', { type: 'welcome', contract: 1, shell: { ...SHELL, platform: 'beos' }, capabilities: [] }],
  ['welcome with a doubled capability', { type: 'welcome', contract: 1, shell: SHELL, capabilities: ['connect', 'connect'] }],
  ['welcome with a capability that is not a word', { type: 'welcome', contract: 1, shell: SHELL, capabilities: ['Native Menu'] }],
  ['welcome with an app that is not a word', { type: 'welcome', contract: 1, shell: SHELL, capabilities: [], app: 'Creates It' }],
  ['welcome with a bad locale', { type: 'welcome', contract: 1, shell: SHELL, capabilities: [], locale: 'de_DE' }],
  ['servers with shared as text', { type: 'servers', servers: [{ ...SERVER, shared: 'yes' }] }],
  ['welcome with a setup code and asking for an administrator', { type: 'welcome', contract: 1, shell: SHELL, capabilities: [], setup_code: 'K7QM-4TXR-92HB', ask_administrator: true }],
  ['welcome asking for an administrator with text', { type: 'welcome', contract: 1, shell: SHELL, capabilities: [], ask_administrator: 'yes' }],
  ['action without a name', { type: 'action' }],
  ['action that is not namespaced', { type: 'action', action: 'save' }],
  ['action in capitals', { type: 'action', action: 'File.Save' }],
  ['action with a long target', { type: 'action', action: 'view.panel', target: 'x'.repeat(257) }],
  ['action_state without states', { type: 'action_state' }],
  ['action_state with no action', { type: 'action_state', states: {} }],
  ['action_state with only empty: an action is always named, so version 1 stays', { type: 'action_state', states: {}, empty: {} }],
  ['action_state with visible that is text', { type: 'action_state', states: { 'file.save': { visible: 'no' } } }],
  ['action_state with a menu that is not a word', { type: 'action_state', states: UNDO_ON, empty: { 'Insert!': 'x' } }],
  ['action_state with a why that is not text', { type: 'action_state', states: UNDO_ON, empty: { insert: 3 } }],
  ['action_state with a long why', { type: 'action_state', states: UNDO_ON, empty: { insert: 'x'.repeat(257) } }],
  ['action_state with a bad name', { type: 'action_state', states: { save: { enabled: true } } }],
  ['action_state with a flag that is text', { type: 'action_state', states: { 'file.save': { enabled: 'yes' } } }],
  ['error with an unknown code', { type: 'error', code: 'oops', message: 'x' }],
  ['error without a message', { type: 'error', code: 'bad_message' }],
  ['connect without an address', { type: 'connect' }],
  ['connect with an empty address', { type: 'connect', address: '' }],
  ['connect with a long address', { type: 'connect', address: 'a'.repeat(256) }],
  ['connect_failed with an unknown code', { type: 'connect_failed', code: 'nope', message: 'x' }],
  ['servers that is not a list', { type: 'servers', servers: 'x' }],
  ['a server without an origin', { type: 'servers', servers: [{ label: 'A', custom: false }] }],
  ['a server whose custom is text', { type: 'servers', servers: [{ ...SERVER, custom: 'yes' }] }],
  ['too many servers', { type: 'servers', servers: Array.from({ length: 65 }, () => SERVER) }],
  ['pick_file without a request', { type: 'pick_file', accept: [] }],
  ['pick_file with a dotted extension', { type: 'pick_file', request: 'f1', accept: ['.docx'] }],
  ['pick_file with too many extensions', { type: 'pick_file', request: 'f1', accept: Array.from({ length: 33 }, () => 'a') }],
  ['save_file with a folder in the name', { type: 'save_file', request: 'f2', name: '../etc/passwd', size: 1 }],
  ['save_file with a backslash in the name', { type: 'save_file', request: 'f2', name: 'a\\b.txt', size: 1 }],
  ['save_file that is too large', { type: 'save_file', request: 'f2', name: 'a', size: 104857601 }],
  ['save_file with another purpose', { type: 'save_file', request: 'f2', name: 'a', size: 1, purpose: 'mail' }],
  ['file_chunk that is not base64', { type: 'file_chunk', request: 'f2', index: 0, data: 'not base64!' }],
  ['file_chunk that is too large', { type: 'file_chunk', request: 'f2', index: 0, data: 'A'.repeat(49153) }],
  ['file_chunk with a negative index', { type: 'file_chunk', request: 'f2', index: -1, data: '' }],
  ['file_done without a count', { type: 'file_done', request: 'f2' }],
  ['file_result with an unknown outcome', { type: 'file_result', request: 'f2', outcome: 'lost' }],
  ['signing_status without a request', { type: 'signing_status' }],
  ['signing_create without an email', { type: 'signing_create', request: 's3', name: 'Tobi' }],
  ['signing_create without a name', { type: 'signing_create', request: 's3', name: '', email: 'tobi@example.org' }],
  ['signing_create with no address', { type: 'signing_create', request: 's3', name: 'Tobi', email: 'not an address' }],
  ['signing_turn with text for on', { type: 'signing_turn', request: 's4', on: 'yes' }],
  ['signing_state without on', { type: 'signing_state', request: 's1', outcome: 'done' }],
  ['signing_state with an unknown outcome', { type: 'signing_state', request: 's1', outcome: 'lost', on: false }],
  ['signing_state with a broken key', { type: 'signing_state', request: 's1', outcome: 'done', on: true, key: { fingerprint: 'ab' } }],
  [
    'signing_state with a public key too large for a message',
    { type: 'signing_state', request: 's1', outcome: 'done', on: true, key: { ...SIGNING_KEY, public_key: 'A'.repeat(49153) } },
  ],
  ['offer_file without a size', { type: 'offer_file', request: 'd1', name: 'a.txt' }],
  ['offer_file with an empty name', { type: 'offer_file', request: 'd1', name: '', size: 1 }],
  ['a type nobody knows', { type: 'dance' }],
  ['no type', { contract: 1 }],
]

describe('parse agrees with the contract schema', () => {
  it.each(VALID)('accepts %s', (_name, message) => {
    expect(validate(message)).toBe(true)
    expect(contract.parse(JSON.stringify(message))).toMatchObject(message as object)
  })

  it.each(INVALID)('refuses %s', (_name, message) => {
    expect(validate(message)).toBe(false)
    expect(() => contract.parse(JSON.stringify(message))).toThrow()
  })
})

describe('parse', () => {
  it('refuses what is not JSON, and what is JSON but not an object', () => {
    expect(() => contract.parse('{nope')).toThrow(contract.ContractError)
    try {
      contract.parse('{nope')
    } catch (problem) {
      expect((problem as contract.ContractError).code).toBe('bad_json')
    }
    for (const raw of ['[]', '"x"', 'null', '1']) {
      expect(() => contract.parse(raw)).toThrow(/object/)
    }
  })

  it('refuses a message that is too large', () => {
    expect(() => contract.parse(JSON.stringify({ type: 'servers', servers: [], pad: 'x'.repeat(contract.MAX_MESSAGE_BYTES) }))).toThrow(/too large/)
  })

  it('says a type it does not know apart from a message that is wrong (a newer page may say more)', () => {
    expect(() => contract.parse('{"type":"dance"}')).toThrow(contract.UnknownMessageType)
    expect(() => contract.parse('{"type":"hello"}')).toThrow(contract.ContractError)
    expect(() => contract.parse('{"type":"constructor"}')).toThrow(contract.UnknownMessageType)
    expect(() => contract.parse('{"type":"__proto__"}')).toThrow(contract.UnknownMessageType)
  })
})

describe('negotiate', () => {
  it('speaks the version the page asked for when it knows it', () => {
    expect(contract.negotiate({ type: 'hello', contract: 1 })).toBe(1)
  })

  it('refuses another version, saying which ones it speaks', () => {
    try {
      contract.negotiate({ type: 'hello', contract: 2 })
      throw new Error('accepted')
    } catch (problem) {
      expect((problem as contract.ContractError).code).toBe('unsupported_contract')
      expect((problem as contract.ContractError).supported).toEqual([1])
    }
  })
})

describe('what the shell builds passes the schema', () => {
  it('welcome, action, error, connect_failed, servers', () => {
    const built = [
      contract.welcome({ shell: SHELL, capabilities: ['native-menu', 'actions'], locale: 'de' }),
      contract.welcome({ shell: SHELL, capabilities: [] }),
      contract.welcome({ shell: SHELL, capabilities: [], app: 'creates' }), // D444
      contract.action('file.new'),
      contract.action('view.panel', 'on'),
      contract.error('bad_message', 'x'),
      contract.error('unsupported_contract', 'x', [1]),
      contract.errorFor(new contract.ContractError('bad_json', 'x')),
      contract.connectFailed('unreachable', 'Could not reach a.example.'),
      contract.servers([SERVER]),
      contract.fileResult('f1', 'picked', { name: 'a.docx', size: 3 }),
      contract.fileResult('f2', 'saved', { path: '/Users/ann/a.docx' }),
      contract.fileResult('f2', 'failed', { message: 'x'.repeat(2000) }),
      contract.fileChunk('f1', 0, 'aGk='),
      contract.fileDone('f1', 1),
      contract.signingState('s1', 'done', { on: false }),
      contract.signingState('s1', 'refused', { on: false, problem: 'no_private_key', message: 'x'.repeat(2000) }),
      contract.signingState('s1', 'done', { on: true, key: SIGNING_KEY }),
    ]
    for (const message of built) expect(validate(message), JSON.stringify(message)).toBe(true)
  })

  it('cuts a message text that is too long instead of breaking the contract', () => {
    const message = contract.connectFailed('unreachable', 'x'.repeat(2000))
    expect(validate(message)).toBe(true)
  })

  it('refuses to build a message that breaks the contract', () => {
    expect(() => contract.action('Save')).toThrow()
    expect(() => contract.servers([{ origin: '', label: '', custom: false }])).toThrow()
  })
})
