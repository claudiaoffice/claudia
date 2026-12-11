// Windows' passphrase window (E2.14 #914, D2209) with a fake PowerShell: the window's words go in the environment,
// what was typed comes back on stdout and is never an argument, and a new passphrase is asked again until it will do.
import { describe, expect, it } from 'vitest'
import { PASSPHRASE_SCRIPT, windowsPassphrase } from '../../src/platform/windows-passphrase.js'

type Answer = { code: number; stdout: string; stderr: string }
const typed = (first: string, second = '') => ({ code: 0, stdout: JSON.stringify({ first, second }), stderr: '' })

function fake(...answers: Answer[]) {
  const calls: Array<{ program: string; args: string[]; env: Record<string, string> }> = []
  const run = async (program: string, args: string[], env: Record<string, string>) => {
    calls.push({ program, args, env })
    return answers.shift() ?? { code: 0, stdout: '', stderr: '' }
  }
  return { calls, run }
}

describe('windowsPassphrase', () => {
  it('shows a top-most Windows Forms window with password fields, its words in the environment', async () => {
    const { calls, run } = fake(typed('secret words'))
    expect(await windowsPassphrase(run)('unlock')).toBe('secret words')
    expect(calls[0]!.program).toBe('powershell.exe')
    expect(calls[0]!.args).toEqual(['-NoProfile', '-NonInteractive', '-STA', '-ExecutionPolicy', 'Bypass', '-Command', PASSPHRASE_SCRIPT])
    expect(calls[0]!.env).toEqual({
      CLAUDIA_KIND: 'unlock',
      CLAUDIA_TITLE: 'Passphrase of your signing key',
      CLAUDIA_TEXT: 'Type the passphrase this key was saved with.',
      CLAUDIA_GO: 'Use Key',
      CLAUDIA_CANCEL: 'Cancel',
      CLAUDIA_FIRST: 'Passphrase',
      CLAUDIA_SECOND: 'The same again',
    })
    expect(PASSPHRASE_SCRIPT).toContain('UseSystemPasswordChar = $true')
    expect(PASSPHRASE_SCRIPT).toContain('TopMost = $true')
    expect(PASSPHRASE_SCRIPT).toContain('[System.Text.Encoding]::UTF8') // a passphrase with umlauts comes back whole
  })

  it('answers null when the person cancelled', async () => {
    expect(await windowsPassphrase(fake({ code: 0, stdout: '', stderr: '' }).run)('new')).toBeNull()
  })

  it('asks a new key\'s passphrase again with the reason, and never puts it on a command line or in the environment', async () => {
    const { calls, run } = fake(typed('kurz', 'kurz'), typed('Grüße an alle', 'Grüße an alle'))
    expect(await windowsPassphrase(run)('new')).toBe('Grüße an alle')
    expect(calls[1]!.env.CLAUDIA_TEXT).toMatch(/^A passphrase has at least 8 characters\./)
    expect(JSON.stringify(calls)).not.toContain('Grüße')
  })

  it('throws with PowerShell\'s words when the window cannot be shown, and never with what was typed', async () => {
    await expect(windowsPassphrase(fake({ code: 1, stdout: '', stderr: 'Add-Type: cannot load System.Windows.Forms' }).run)('new')).rejects.toThrow('System.Windows.Forms')
    await expect(windowsPassphrase(fake({ code: 0, stdout: 'my secret', stderr: '' }).run)('unlock')).rejects.toThrow(/^the passphrase window answered something unexpected$/)
  })
})
