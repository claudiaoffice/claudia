// What the desktop app's passphrase window says and checks (E2.14 #914, D2209), the same on macOS and Windows; how the
// window is shown is the platform's (platform/macos-passphrase.ts, platform/windows-passphrase.ts). The words are the
// Linux shell's (passphrase_dialog.py). Neither platform's window can check while the person types, so a new key's
// window comes back with the reason until the passphrase can lock a key (passphrases.ts).
import type { PassphraseKind } from './desk.js'
import { newPassphraseProblem } from './passphrases.js'

/** What one window shows. */
export interface PassphraseWords {
  kind: PassphraseKind
  title: string
  text: string
  go: string
  cancel: string
  first: string
  second: string
}

/** What the person typed (`second` is empty for `unlock`), or `null` when she cancelled. */
export type ShowPassphrase = (words: PassphraseWords) => Promise<{ first: string; second: string } | null>

const WORDS = {
  new: {
    title: 'Choose a passphrase for your signing key',
    text: 'It locks the key on this computer. Claudia never sends it anywhere.',
    go: 'Create Key',
  },
  unlock: { title: 'Passphrase of your signing key', text: 'Type the passphrase this key was saved with.', go: 'Use Key' },
} as const

/** Ask with `show` until the answer will do: the passphrase, or `null` when the person cancelled. */
export function passphraseWindow(show: ShowPassphrase): (kind: PassphraseKind) => Promise<string | null> {
  return async (kind) => {
    const words = WORDS[kind]
    let text: string = words.text
    for (;;) {
      const typed = await show({ kind, title: words.title, text, go: words.go, cancel: 'Cancel', first: 'Passphrase', second: 'The same again' })
      if (typed === null) return null
      const problem = kind === 'new' ? newPassphraseProblem(typed.first, typed.second) : typed.first ? null : 'Type the passphrase.'
      if (problem === null) return typed.first
      text = `${problem}\n\n${words.text}`
    }
  }
}

/** The JSON a window's script prints, read without ever repeating it (it holds what was typed). */
export function typedFrom(out: string): { first: string; second: string } {
  try {
    const value: unknown = JSON.parse(out)
    if (typeof value === 'object' && value !== null) {
      const { first, second } = value as Record<string, unknown>
      if (typeof first === 'string' && (typeof second === 'string' || second === undefined || second === null)) {
        return { first, second: typeof second === 'string' ? second : '' }
      }
    }
  } catch {
    // said below without the output
  }
  throw new Error('the passphrase window answered something unexpected')
}
