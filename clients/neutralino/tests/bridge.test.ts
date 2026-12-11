// The shell's side of the contract, TypeScript twin of clients/linux/tests/test_bridge.py.
import { describe, expect, it } from 'vitest'
import { Bridge, type BridgeOptions } from '../src/bridge.js'
import type { KnownAction } from '../src/menu-actions.js'

const KNOWN: KnownAction[] = [
  { id: 'file.new', checkable: false },
  { id: 'view.panel', checkable: true },
  { id: 'help.about', checkable: false },
]

function make(overrides: Partial<BridgeOptions> = {}) {
  const sent: Array<Record<string, unknown>> = []
  const calls = { states: [] as unknown[], empty: [] as unknown[], ready: 0, connect: [] as string[], servers: [] as unknown[] }
  const bridge = new Bridge({
    app: 'creates',
    known: KNOWN,
    shell: { name: 'neutralino', platform: 'macos', version: '0.1.0' },
    send: (raw) => sent.push(JSON.parse(raw)),
    onStates: (s, e) => {
      calls.states.push(s)
      if (e) calls.empty.push(e)
    },
    onReady: () => calls.ready++,
    onConnect: (a) => calls.connect.push(a),
    onServers: (s) => calls.servers.push(s),
    ...overrides,
  })
  const say = (message: unknown) => bridge.receive(JSON.stringify(message))
  const hello = () => say({ type: 'hello', contract: 1, app: 'creates' })
  return { bridge, sent, calls, say, hello }
}

describe('hello', () => {
  it('is answered with a welcome that says who the shell is and what it offers', () => {
    const { sent, hello, calls, bridge } = make()
    hello()
    expect(sent).toEqual([
      { type: 'welcome', contract: 1, shell: { name: 'neutralino', platform: 'macos', version: '0.1.0' }, capabilities: ['native-menu', 'actions', 'connect', 'servers'], app: 'creates' },
    ])
    expect(bridge.ready).toBe(true)
    expect(calls.ready).toBe(1)
  })

  it('carries the setup code the window gives it, or "ask an administrator", asked at every hello (D1373, D1624)', () => {
    const setups = [{ setupCode: 'K7QM-4TXR-92HB' }, { askAdministrator: true as const }, {}]
    const { sent, hello } = make({ setup: () => setups.shift() ?? {} })
    hello()
    hello()
    hello()
    expect(sent.map((message) => [message.setup_code, message.ask_administrator])).toEqual([
      ['K7QM-4TXR-92HB', undefined],
      [undefined, true],
      [undefined, undefined],
    ])
    expect(Object.keys(sent[2]!)).not.toContain('setup_code')
    expect(Object.keys(sent[2]!)).not.toContain('ask_administrator')
  })

  it('offers connect and servers only when the shell can do them', () => {
    const { sent, hello } = make({ onConnect: undefined, onServers: undefined })
    hello()
    expect(sent[0]!.capabilities).toEqual(['native-menu', 'actions'])
  })

  it('passes the locale on', () => {
    const { sent, hello } = make({ locale: 'de-DE' })
    hello()
    expect(sent[0]!.locale).toBe('de-DE')
  })

  it('takes a page that does not say its app (it asks for a secret first) to be the shell\'s app', () => {
    const { sent, say } = make()
    say({ type: 'hello', contract: 1 })
    expect(sent[0]!.type).toBe('welcome')
  })

  it('refuses a page of another app', () => {
    const { sent, say, bridge } = make()
    say({ type: 'hello', contract: 1, app: 'composes' })
    expect(sent).toMatchObject([{ type: 'error', code: 'bad_message' }])
    expect(bridge.ready).toBe(false)
  })

  it('refuses a contract version it does not speak, naming the ones it does', () => {
    const { sent, say } = make()
    say({ type: 'hello', contract: 9, app: 'creates' })
    expect(sent).toMatchObject([{ type: 'error', code: 'unsupported_contract', supported: [1] }])
  })
})

describe('the view a page says it is (sheet 11)', () => {
  it('remembers the front page and a document, and takes a page that does not say for a document', () => {
    const { say, bridge, sent } = make()
    expect(bridge.view).toBe('document')
    say({ type: 'hello', contract: 1, view: 'start' })
    expect(bridge.view).toBe('start')
    say({ type: 'hello', contract: 1, app: 'creates', view: 'document' })
    expect(bridge.view).toBe('document')
    say({ type: 'hello', contract: 1, view: 'start' })
    say({ type: 'hello', contract: 1, app: 'creates' })
    expect(bridge.view).toBe('document')
    say({ type: 'hello', contract: 1, view: 'settings' })
    expect(sent.at(-1)).toMatchObject({ type: 'error', code: 'bad_message' })
  })
})

describe('messages that need a hello first', () => {
  it('are refused before it', () => {
    const { sent, say, calls } = make()
    say({ type: 'connect', address: 'a.example' })
    say({ type: 'servers', servers: [] })
    say({ type: 'action_state', states: { 'file.new': { enabled: false } } })
    expect(sent.map((m) => m.code)).toEqual(['bad_message', 'bad_message', 'bad_message'])
    expect(calls.connect).toEqual([])
    expect(calls.servers).toEqual([])
    expect(calls.states).toEqual([])
  })
})

describe('after hello', () => {
  it('passes a connect request on', () => {
    const { say, hello, calls } = make()
    hello()
    say({ type: 'connect', address: 'demo.example.org' })
    expect(calls.connect).toEqual(['demo.example.org'])
  })

  it('refuses a connect request when the shell cannot connect', () => {
    const { say, hello, sent } = make({ onConnect: undefined })
    hello()
    say({ type: 'connect', address: 'a.example' })
    expect(sent.at(-1)).toMatchObject({ type: 'error', code: 'bad_message' })
  })

  it('passes the server list on', () => {
    const { say, hello, calls } = make()
    hello()
    say({ type: 'servers', servers: [{ origin: 'https://a.example', label: 'A', custom: false }] })
    expect(calls.servers).toHaveLength(1)
  })

  it('applies the states of known actions and says which it does not know', () => {
    const { say, hello, calls, sent } = make()
    hello()
    say({ type: 'action_state', states: { 'file.new': { enabled: false }, 'file.nope': { enabled: true } } })
    expect(calls.states).toEqual([{ 'file.new': { enabled: false } }])
    expect(sent.at(-1)).toMatchObject({ type: 'error', code: 'unknown_action', message: 'no such action: file.nope' })
  })

  it('passes on which menus have nothing left (D1645)', () => {
    const { say, hello, calls, sent } = make()
    hello()
    say({ type: 'action_state', states: { 'file.new': { enabled: true } }, empty: { insert: 'Nothing to insert: you can only look at this document.' } })
    expect(calls.states).toEqual([{ 'file.new': { enabled: true } }])
    expect(calls.empty).toEqual([{ insert: 'Nothing to insert: you can only look at this document.' }])
    expect(sent).toHaveLength(1) // only the welcome: nothing was wrong
  })

  it('does not call back for a report of unknown actions only', () => {
    const { say, hello, calls } = make()
    hello()
    say({ type: 'action_state', states: { 'file.nope': { enabled: true } } })
    expect(calls.states).toEqual([])
  })

  it('keeps what the page reports as wrong', () => {
    const { say, hello, bridge, sent } = make()
    hello()
    say({ type: 'error', code: 'bad_message', message: 'your action was odd' })
    expect(bridge.pageErrors).toEqual(['bad_message: your action was odd'])
    expect(sent).toHaveLength(1) // only the welcome: an error is not answered
  })

  it('refuses the shell-to-page message types from the page', () => {
    const { say, hello, sent } = make()
    hello()
    say({ type: 'action', action: 'file.new' })
    say({ type: 'welcome', contract: 1, shell: { name: 'x', platform: 'macos', version: '1' }, capabilities: [] })
    expect(sent.slice(1).map((m) => m.code)).toEqual(['bad_message', 'bad_message'])
  })
})

describe('what the page sends wrongly', () => {
  it('is answered with an error for bad JSON and for a message that breaks the contract', () => {
    const { bridge, sent } = make()
    bridge.receive('{nope')
    bridge.receive(JSON.stringify({ type: 'hello' }))
    expect(sent.map((m) => m.code)).toEqual(['bad_json', 'bad_message'])
  })

  it('is ignored for a type it does not know (a newer page may say more)', () => {
    const { bridge, sent } = make()
    bridge.receive(JSON.stringify({ type: 'dance' }))
    expect(sent).toEqual([])
  })
})

describe('to the page', () => {
  it('sends an action only to a page that has said hello, and only a known one', () => {
    const { bridge, sent, hello } = make()
    expect(bridge.sendAction('file.new')).toBe(false)
    hello()
    expect(bridge.sendAction('view.panel', 'on')).toBe(true)
    expect(sent.at(-1)).toEqual({ type: 'action', action: 'view.panel', target: 'on' })
    expect(() => bridge.sendAction('file.nope')).toThrow(/no such action/)
  })

  it('sends servers and a connect failure only to a page that is there', () => {
    const { bridge, sent, hello } = make()
    expect(bridge.sendServers([])).toBe(false)
    expect(bridge.sendConnectFailed('unreachable', 'x')).toBe(false)
    hello()
    expect(bridge.sendServers([{ origin: 'https://a.example', label: 'A', custom: false }])).toBe(true)
    expect(bridge.sendConnectFailed('wrong_app', 'That server runs another app.')).toBe(true)
    expect(sent.slice(1)).toEqual([
      { type: 'servers', servers: [{ origin: 'https://a.example', label: 'A', custom: false }] },
      { type: 'connect_failed', code: 'wrong_app', message: 'That server runs another app.' },
    ])
  })

  it('forgets the page on reset', () => {
    const { bridge, hello } = make()
    hello()
    bridge.reset()
    expect(bridge.ready).toBe(false)
    expect(bridge.sendAction('file.new')).toBe(false)
  })
})

describe('signing (E2.14 #914, D2209)', () => {
  function withSigning() {
    const asked: unknown[] = []
    return { ...make({ signing: (message) => void asked.push(message) }), asked }
  }

  it('offers signing only when the shell can sign', () => {
    const signing = withSigning()
    signing.hello()
    expect(signing.sent[0]!.capabilities).toContain('signing')
    const plain = make()
    plain.hello()
    expect(plain.sent[0]!.capabilities).not.toContain('signing')
    plain.say({ type: 'signing_status', request: 's1' })
    expect(plain.sent.at(-1)).toMatchObject({ type: 'error', message: 'this shell cannot sign' })
  })

  it('passes the checked requests on with their own fields only', () => {
    const { hello, say, asked, sent } = withSigning()
    hello()
    sent.length = 0
    say({ type: 'signing_status', request: 's1' })
    say({ type: 'signing_import', request: 'i1', file: 'AAAA' })
    say({ type: 'signing_create', request: 'c1', name: 'Anna', email: 'anna@example.org', passphrase: 'x' })
    say({ type: 'signing_turn', request: 't1', on: false })
    say({ type: 'signing_create', request: 'c2', name: 'Anna', email: 'not an address' })
    expect(asked).toEqual([
      { type: 'signing_status', request: 's1' },
      { type: 'signing_import', request: 'i1' },
      { type: 'signing_create', request: 'c1', name: 'Anna', email: 'anna@example.org' },
      { type: 'signing_turn', request: 't1', on: false },
    ])
    expect(sent).toEqual([expect.objectContaining({ type: 'error', code: 'bad_message' })])
  })

  it('refuses signing before hello, and sends the answer only while the page is there', () => {
    const { bridge, say, asked, sent, hello } = withSigning()
    say({ type: 'signing_status', request: 's1' })
    expect(asked).toEqual([])
    expect(bridge.sendSigningState({ request: 's1', outcome: 'done', on: false })).toBe(false)
    hello()
    sent.length = 0
    expect(bridge.sendSigningState({ request: 's1', outcome: 'refused', on: false, problem: 'busy', message: 'Another signing dialog is open.' })).toBe(true)
    expect(sent).toEqual([{ type: 'signing_state', request: 's1', outcome: 'refused', on: false, problem: 'busy', message: 'Another signing dialog is open.' }])
  })
})

describe('files (D501, D502)', () => {
  function withFiles() {
    const calls: unknown[][] = []
    const files = {
      pick: (...args: unknown[]) => void calls.push(['pick', ...args]),
      begin: (...args: unknown[]) => void calls.push(['begin', ...args]),
      chunk: (...args: unknown[]) => void calls.push(['chunk', ...args]),
      done: (...args: unknown[]) => void calls.push(['done', ...args]),
    }
    return { ...make({ files }), fileCalls: calls }
  }

  it('offers files only when the shell can handle them', () => {
    const { sent, hello } = withFiles()
    hello()
    expect(sent[0]!.capabilities).toEqual(['native-menu', 'actions', 'connect', 'servers', 'files'])
  })

  it('hands every file message of the page to the desk, checked', () => {
    const { hello, say, fileCalls, sent } = withFiles()
    hello()
    sent.length = 0
    say({ type: 'pick_file', request: 'f1', accept: ['docx'], title: 'Open' })
    say({ type: 'save_file', request: 'f2', name: 'a.pdf', size: 3, purpose: 'print' })
    say({ type: 'save_file', request: 'f3', name: 'a.txt', size: 3 })
    say({ type: 'file_chunk', request: 'f2', index: 0, data: 'YWJj' })
    say({ type: 'file_done', request: 'f2', chunks: 1 })
    say({ type: 'save_file', request: 'f4', name: '../a.txt', size: 3 })
    expect(fileCalls).toEqual([
      ['pick', 'f1', ['docx'], 'Open'],
      ['begin', 'f2', 'a.pdf', 3, 'print'],
      ['begin', 'f3', 'a.txt', 3, 'save'],
      ['chunk', 'f2', 0, 'YWJj'],
      ['done', 'f2', 1],
    ])
    expect(sent).toEqual([expect.objectContaining({ type: 'error', code: 'bad_message' })]) // the name with a folder in it
  })

  it('refuses file messages before hello, and from a page of a shell that does not handle files', () => {
    const early = withFiles()
    early.say({ type: 'pick_file', request: 'f1', accept: [] })
    expect(early.fileCalls).toEqual([])
    expect(early.sent[0]).toMatchObject({ type: 'error', code: 'bad_message' })
    const plain = make()
    plain.hello()
    plain.say({ type: 'pick_file', request: 'f1', accept: [] })
    expect(plain.sent.at(-1)).toMatchObject({ type: 'error', message: 'this shell does not handle files' })
  })

  it('sends what became of a file, and its pieces, while the page is there', () => {
    const { bridge, hello, sent } = withFiles()
    expect(bridge.sendFileResult('f1', 'cancelled')).toBe(false)
    hello()
    sent.length = 0
    bridge.sendFileResult('f1', 'picked', { name: 'a.docx', size: 3 })
    bridge.sendFileChunk('f1', 0, 'YWJj')
    bridge.sendFileDone('f1', 1)
    expect(sent).toEqual([
      { type: 'file_result', request: 'f1', outcome: 'picked', name: 'a.docx', size: 3 },
      { type: 'file_chunk', request: 'f1', index: 0, data: 'YWJj' },
      { type: 'file_done', request: 'f1', chunks: 1 },
    ])
  })
})
