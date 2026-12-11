// Where this device keeps the person's signing key (E2.14 #914, D2201): the Mac's keychain, or on Windows a file only
// Windows can open for this person (DPAPI, "CurrentUser"). What is kept is the private key as keys.ts hands it out,
// still locked by its passphrase, so the operating system's protection is a second lock, not the only one.
//
// The key goes to `security` and PowerShell on standard input, never as an argument: arguments can be read by any
// process on the computer (`ps`), standard input cannot. Linux keeps its key through the GTK shell (libsecret).
import { execFile } from 'node:child_process'
import { mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'

export interface KeyStore {
  /** The kept key, or `null` if none was kept. */
  load(): Promise<string | null>
  /** Keep `locked`, replacing the key kept before. */
  save(locked: string): Promise<void>
  /** Forget the kept key; nothing kept is not a problem. */
  remove(): Promise<void>
}

/** The operating system refused; the message is its own words, for the dialog and the log. */
export class KeyStoreProblem extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'KeyStoreProblem'
  }
}

export type Run = (program: string, args: string[], input?: string) => Promise<{ code: number; stdout: string; stderr: string }>

const SERVICE = 'de.claudiaoffice.signing-key'
const ACCOUNT = 'signing-key'
const NOT_FOUND = 44 // errSecItemNotFound, as `security` exits with it

/** The Mac's login keychain, through `security`. The key is kept base64, so no quote or line break in it can end the
 * command that `security -i` reads. */
export function macKeychain(run: Run = defaultRun): KeyStore {
  const item = ['-s', SERVICE, '-a', ACCOUNT]
  return {
    async load() {
      const answer = await run('security', ['find-generic-password', ...item, '-w'])
      if (answer.code === NOT_FOUND) return null
      checked(answer)
      return Buffer.from(answer.stdout.trim(), 'base64').toString('utf8')
    },
    async save(locked) {
      const value = Buffer.from(locked, 'utf8').toString('base64')
      checked(await run('security', ['-i'], `add-generic-password -U ${item.join(' ')} -w "${value}"\n`))
    },
    async remove() {
      const answer = await run('security', ['delete-generic-password', ...item])
      if (answer.code !== NOT_FOUND) checked(answer)
    },
  }
}

const POWERSHELL = ['-NoProfile', '-NonInteractive', '-Command']
const LOAD_SECURITY = 'Add-Type -AssemblyName System.Security; $in = [Console]::In.ReadToEnd();'
const PROTECT = `${LOAD_SECURITY} [Convert]::ToBase64String([Security.Cryptography.ProtectedData]::Protect([Text.Encoding]::UTF8.GetBytes($in), $null, 'CurrentUser'))`
const UNPROTECT = `${LOAD_SECURITY} [Console]::Out.Write([Text.Encoding]::UTF8.GetString([Security.Cryptography.ProtectedData]::Unprotect([Convert]::FromBase64String($in.Trim()), $null, 'CurrentUser')))`

/** Windows' data protection for this person: the protected key is a file in her Claudia folder, which only her Windows
 * account can open again, and it is written for her alone. */
export function windowsProtected(file: string, run: Run = defaultRun): KeyStore {
  return {
    async load() {
      let stored: string
      try {
        stored = readFileSync(file, 'utf8')
      } catch {
        return null
      }
      return checked(await run('powershell.exe', [...POWERSHELL, UNPROTECT], stored)).stdout
    },
    async save(locked) {
      const protectedKey = checked(await run('powershell.exe', [...POWERSHELL, PROTECT], locked)).stdout.trim()
      mkdirSync(dirname(file), { recursive: true })
      const temporary = `${file}.tmp`
      writeFileSync(temporary, protectedKey, { mode: 0o600 })
      renameSync(temporary, file)
    },
    async remove() {
      rmSync(file, { force: true })
    },
  }
}

function checked<T extends { code: number; stderr: string }>(answer: T): T {
  if (answer.code !== 0) throw new KeyStoreProblem(answer.stderr.trim() || `the key store answered ${answer.code}`)
  return answer
}

function defaultRun(program: string, args: string[], input?: string): ReturnType<Run> {
  return new Promise((resolve) => {
    const child = execFile(program, args, { maxBuffer: 1024 * 1024, windowsHide: true }, (problem, stdout, stderr) => {
      const code = problem ? (typeof (problem as { code?: unknown }).code === 'number' ? (problem as { code: number }).code : 1) : 0
      resolve({ code, stdout: String(stdout), stderr: String(stderr || (problem ? problem.message : '')) })
    })
    child.stdin?.end(input ?? '')
  })
}
