// The Mac's passphrase window (E2.14 #914, D2209) with a fake osascript: what it is asked, that the passphrase is never
// an argument, and that a new key's passphrase is asked again until it can lock a key.
import { describe, expect, it } from 'vitest'
import { PASSPHRASE_SCRIPT, macPassphrase } from '../../src/platform/macos-passphrase.js'
import { MIN_LENGTH, newPassphraseProblem } from '../../src/signing/passphrases.js'

type Answer = { code: number; stdout: string; stderr: string }
const typed = (first: string, second = '') => ({ code: 0, stdout: `${JSON.stringify({ first, second })}\n`, stderr: '' })

function fake(...answers: Answer[]) {
  const calls: string[][] = []
  const run = async (_program: string, args: string[]) => {
    calls.push(args)
    return answers.shift() ?? { code: 0, stdout: '', stderr: '' }
  }
  return { calls, run }
}

describe('macPassphrase', () => {
  it('asks AppKit for an alert in front with one secure field to unlock a key', async () => {
    const { calls, run } = fake(typed('secret words'))
    expect(await macPassphrase(run)('unlock')).toBe('secret words')
    expect(calls[0]!.slice(0, 5)).toEqual(['-l', 'JavaScript', '-e', PASSPHRASE_SCRIPT, 'unlock'])
    expect(calls[0]!.slice(5)).toEqual(['Passphrase of your signing key', 'Type the passphrase this key was saved with.', 'Use Key', 'Cancel', 'Passphrase', 'The same again'])
    expect(PASSPHRASE_SCRIPT).toContain('NSSecureTextField')
    expect(PASSPHRASE_SCRIPT).toContain('activateIgnoringOtherApps(true)')
  })

  it('answers null when the person cancelled', async () => {
    const { run } = fake({ code: 0, stdout: '\n', stderr: '' })
    expect(await macPassphrase(run)('new')).toBeNull()
  })

  it('asks a new key\'s passphrase again with the reason until it is long enough and typed twice the same', async () => {
    const { calls, run } = fake(typed('short', 'short'), typed('long enough', 'long enuogh'), typed('long enough', 'long enough'))
    expect(await macPassphrase(run)('new')).toBe('long enough')
    expect(calls).toHaveLength(3)
    expect(calls[1]![6]).toMatch(/^A passphrase has at least 8 characters\./)
    expect(calls[2]![6]).toMatch(/^The two passphrases are not the same\./)
    for (const args of calls) expect(args.join(' ')).not.toContain('long enough') // never on a command line
  })

  it('asks again for an empty passphrase to unlock', async () => {
    const { calls, run } = fake(typed(''), typed('x'))
    expect(await macPassphrase(run)('unlock')).toBe('x')
    expect(calls[1]![6]).toMatch(/^Type the passphrase\./)
  })

  it('throws with osascript\'s words when the window cannot be shown, and never with what was typed', async () => {
    await expect(macPassphrase(fake({ code: 1, stdout: '', stderr: 'execution error: ObjC is not defined' }).run)('new')).rejects.toThrow('ObjC is not defined')
    await expect(macPassphrase(fake({ code: 0, stdout: 'my secret', stderr: '' }).run)('new')).rejects.toThrow(/^the passphrase window answered something unexpected$/)
  })
})

describe('newPassphraseProblem', () => {
  it('has the Linux shell\'s rule', () => {
    expect(MIN_LENGTH).toBe(8)
    expect(newPassphraseProblem('', '')).toBe('Choose a passphrase.')
    expect(newPassphraseProblem('1234567', '1234567')).toBe('A passphrase has at least 8 characters.')
    expect(newPassphraseProblem('12345678', '12345679')).toBe('The two passphrases are not the same.')
    expect(newPassphraseProblem('12345678', '12345678')).toBeNull()
  })
})
