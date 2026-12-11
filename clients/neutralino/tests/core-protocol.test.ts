import { describe, expect, it } from 'vitest'
import { isCoreMessage, isRequest } from '../src/core-protocol.js'

describe('isRequest', () => {
  it('accepts the four requests', () => {
    expect(isRequest({ kind: 'start' })).toBe(true)
    expect(isRequest({ kind: 'want_servers' })).toBe(true)
    expect(isRequest({ kind: 'connect', address: 'a.example' })).toBe(true)
    expect(isRequest({ kind: 'servers', servers: [] })).toBe(true)
  })

  it('refuses everything else', () => {
    for (const value of [null, undefined, 'start', [], {}, { kind: 'dance' }, { kind: 'connect' }, { kind: 'connect', address: 5 }, { kind: 'connect', address: 'x'.repeat(256) }, { kind: 'servers', servers: 'x' }]) {
      expect(isRequest(value)).toBe(false)
    }
  })
})

describe('isCoreMessage', () => {
  it('accepts the four messages', () => {
    expect(isCoreMessage({ kind: 'show', origin: 'https://a.example' })).toBe(true)
    expect(isCoreMessage({ kind: 'show', origin: 'http://127.0.0.1:8765', setupCode: 'K7QM-4TXR-92HB' })).toBe(true)
    expect(isCoreMessage({ kind: 'show', origin: 'http://127.0.0.1:8765', askAdministrator: true })).toBe(true)
    expect(isCoreMessage({ kind: 'status', title: 'x', error: false })).toBe(true)
    expect(isCoreMessage({ kind: 'status', title: 'x', details: 'y', error: true })).toBe(true)
    expect(isCoreMessage({ kind: 'servers', servers: [] })).toBe(true)
    expect(isCoreMessage({ kind: 'connect_failed', code: 'unreachable', message: 'x' })).toBe(true)
  })

  it('refuses everything else', () => {
    for (const value of [null, 5, [], {}, { kind: 'show' }, { kind: 'show', origin: '' }, { kind: 'show', origin: 'https://a.example', setupCode: 5 }, { kind: 'show', origin: 'https://a.example', setupCode: 'not a code' }, { kind: 'show', origin: 'https://a.example', askAdministrator: 'yes' }, { kind: 'show', origin: 'https://a.example', setupCode: 'K7QM-4TXR-92HB', askAdministrator: true }, { kind: 'status', title: 'x' }, { kind: 'status', title: 'x', details: 5, error: false }, { kind: 'servers' }, { kind: 'connect_failed', code: 5, message: 'x' }, { kind: 'other' }]) {
      expect(isCoreMessage(value)).toBe(false)
    }
  })
})

describe('signing (E2.14 #914)', () => {
  it('takes a signing request with its own fields only, and never one that carries more', () => {
    expect(isRequest({ kind: 'signing', message: { type: 'signing_status', request: 's1' } })).toBe(true)
    expect(isRequest({ kind: 'signing', message: { type: 'signing_create', request: 'c1', name: 'A', email: 'a@b.c' } })).toBe(true)
    expect(isRequest({ kind: 'signing', message: { type: 'signing_turn', request: 't1', on: true } })).toBe(true)
    for (const message of [null, { type: 'signing_import', request: 'i1', passphrase: 'x' }, { type: 'signing_turn', request: 't1', on: 'yes' }, { type: 'signing_sign', request: 'x' }, { type: 'signing_status', request: 'x'.repeat(65) }]) {
      expect(isRequest({ kind: 'signing', message })).toBe(false)
    }
  })

  it('passes an answer to the page', () => {
    expect(isCoreMessage({ kind: 'signing_state', answer: { request: 's1', outcome: 'done', on: false } })).toBe(true)
    expect(isCoreMessage({ kind: 'signing_state', answer: { request: 's1', outcome: 'done' } })).toBe(false)
  })
})
