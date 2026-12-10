// Where the device keeps its signing key (E2.14 #914): the Mac's keychain, Windows' data protection (DPAPI). The key
// that is kept is already locked by its passphrase (keys.ts); the store adds the operating system's protection. The
// tests fake the programs (`security`, PowerShell) and check what they are asked, and that the key is never on a
// command line, where any other process could read it.
import { mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { KeyStoreProblem, macKeychain, windowsProtected, type Run } from '../src/signing/key-store.js'

const LOCKED = '-----BEGIN PGP PRIVATE KEY BLOCK-----\n\nxVgEZ"quoted" \\ back\n-----END PGP PRIVATE KEY BLOCK-----\n'

interface Call {
  program: string
  args: string[]
  input: string | undefined
}

function recording(answer: (call: Call) => { code: number; stdout: string; stderr: string }) {
  const calls: Call[] = []
  const run: Run = async (program, args, input) => {
    const call = { program, args, input }
    calls.push(call)
    return answer(call)
  }
  return { calls, run }
}

/** A fake `security` that keeps one generic password, as the keychain would. */
function fakeSecurity() {
  let kept: string | null = null
  return recording(({ args, input }) => {
    if (args[0] === '-i') {
      const match = /^add-generic-password -U -s (\S+) -a (\S+) -w "([^"]*)"\n$/.exec(input ?? '')
      if (!match) return { code: 1, stdout: '', stderr: `unexpected: ${input}` }
      kept = match[3]!
      return { code: 0, stdout: '', stderr: '' }
    }
    if (args[0] === 'find-generic-password') {
      return kept === null ? { code: 44, stdout: '', stderr: 'could not be found' } : { code: 0, stdout: `${kept}\n`, stderr: '' }
    }
    if (args[0] === 'delete-generic-password') {
      const had = kept !== null
      kept = null
      return had ? { code: 0, stdout: '', stderr: '' } : { code: 44, stdout: '', stderr: 'could not be found' }
    }
    return { code: 1, stdout: '', stderr: 'unknown command' }
  })
}

describe('the Mac keychain', () => {
  it('[must not break: E2.14] keeps the key and gives it back, and never puts it on a command line', async () => {
    // The key risk of keeping the key: another process reading it from the arguments of `security`.
    const { calls, run } = fakeSecurity()
    const store = macKeychain(run)
    await store.save(LOCKED)
    expect(await store.load()).toBe(LOCKED)
    for (const call of calls) {
      expect(call.args.join(' ')).not.toContain('PGP PRIVATE KEY')
      expect(call.args.join(' ')).not.toContain(Buffer.from(LOCKED).toString('base64'))
    }
    expect(calls[0]!.args).toEqual(['-i'])
  })

  it('has nothing before a key was kept', async () => {
    expect(await macKeychain(fakeSecurity().run).load()).toBeNull()
  })

  it('removes the key, and removing nothing is not a problem', async () => {
    const store = macKeychain(fakeSecurity().run)
    await store.save(LOCKED)
    await store.remove()
    expect(await store.load()).toBeNull()
    await store.remove()
  })

  it('says what went wrong when the keychain refuses', async () => {
    const { run } = recording(() => ({ code: 51, stdout: '', stderr: 'User interaction is not allowed.' }))
    await expect(macKeychain(run).save(LOCKED)).rejects.toThrow(KeyStoreProblem)
    await expect(macKeychain(run).load()).rejects.toThrow('User interaction is not allowed.')
  })
})

describe('Windows data protection', () => {
  let folder: string
  let file: string
  beforeEach(() => {
    folder = mkdtempSync(join(tmpdir(), 'claudia-signing-'))
    file = join(folder, 'Claudia', 'signing-key.dpapi')
  })
  afterEach(() => rmSync(folder, { recursive: true, force: true }))

  /** A fake PowerShell whose "protection" reverses the text and answers base64, as DPAPI's script does: enough to see
   * what goes in and out, and where. */
  function fakePowerShell() {
    const reversed = (text: string) => [...text].reverse().join('')
    return recording(({ args, input }) => {
      const script = args.at(-1) ?? ''
      const text = input ?? ''
      if (script.includes('::Protect(')) {
        return { code: 0, stdout: `${Buffer.from(reversed(text)).toString('base64')}\r\n`, stderr: '' }
      }
      if (script.includes('::Unprotect(')) {
        return { code: 0, stdout: reversed(Buffer.from(text.trim(), 'base64').toString('utf8')), stderr: '' }
      }
      return { code: 1, stdout: '', stderr: 'unknown script' }
    })
  }

  it('[must not break: E2.14] keeps only the protected form in a file of its own, and never on a command line', async () => {
    const { calls, run } = fakePowerShell()
    const store = windowsProtected(file, run)
    await store.save(LOCKED)
    const written = readFileSync(file, 'utf8')
    expect(written).not.toContain('PGP PRIVATE KEY')
    expect(await store.load()).toBe(LOCKED)
    for (const call of calls) {
      expect(call.program).toBe('powershell.exe')
      expect(call.args.join(' ')).not.toContain('PGP PRIVATE KEY')
    }
  })

  it.runIf(process.platform !== 'win32')('writes the file for this person only', async () => {
    await windowsProtected(file, fakePowerShell().run).save(LOCKED)
    expect(statSync(file).mode & 0o777).toBe(0o600)
  })

  it('has nothing before a key was kept, and removes it again', async () => {
    const store = windowsProtected(file, fakePowerShell().run)
    expect(await store.load()).toBeNull()
    await store.save(LOCKED)
    await store.remove()
    expect(await store.load()).toBeNull()
    await store.remove()
  })

  it('says what went wrong when Windows cannot open what it protected', async () => {
    const failing = recording(() => ({ code: 1, stdout: '', stderr: 'The data is invalid.' }))
    await windowsProtected(file, fakePowerShell().run).save(LOCKED)
    await expect(windowsProtected(file, failing.run).load()).rejects.toThrow('The data is invalid.')
  })
})
