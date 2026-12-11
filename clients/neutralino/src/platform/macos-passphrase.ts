// The Mac's passphrase window for the signing key (E2.14 #914, D2209): typed in a window of the desktop app, never in
// the page, which the server serves. Like the Open panel (macos-dialogs.ts) it is AppKit's own, an NSAlert with secure
// text fields, run by `osascript` in JavaScript for Automation in a process that brings itself to the front.
//
// What the person typed comes back on the script's standard output, as JSON, and goes to the caller and nowhere else:
// it is not logged, and it is never on a command line (the arguments are only the window's words). For a new key it
// is asked twice, and the window comes back with the reason until the passphrase can lock a key (passphrases.ts).
//
// Not run on a real Mac yet: the tests fake `osascript`.

import { execFile } from 'node:child_process'
import type { PassphraseKind } from '../signing/desk.js'
import { passphraseWindow, typedFrom } from '../signing/passphrase-window.js'

export type Run = (program: string, args: string[]) => Promise<{ code: number; stdout: string; stderr: string }>

/** Arguments: kind (`new`/`unlock`), title, text, the two buttons, the two fields' placeholders. Prints
 * `{"first", "second"}` as JSON, or nothing when the person cancelled. */
export const PASSPHRASE_SCRIPT = `
function run(argv) {
  ObjC.import('AppKit')
  var two = argv[0] === 'new'
  var app = $.NSApplication.sharedApplication
  app.setActivationPolicy(1) // NSApplicationActivationPolicyAccessory: no Dock icon, but allowed in front
  app.activateIgnoringOtherApps(true)
  var alert = $.NSAlert.alloc.init
  alert.messageText = $(argv[1])
  alert.informativeText = $(argv[2])
  alert.addButtonWithTitle($(argv[3]))
  alert.addButtonWithTitle($(argv[4]))
  var box = $.NSView.alloc.initWithFrame($.NSMakeRect(0, 0, 280, two ? 56 : 24))
  var first = $.NSSecureTextField.alloc.initWithFrame($.NSMakeRect(0, two ? 32 : 0, 280, 24))
  first.placeholderString = $(argv[5])
  box.addSubview(first)
  var second = null
  if (two) {
    second = $.NSSecureTextField.alloc.initWithFrame($.NSMakeRect(0, 0, 280, 24))
    second.placeholderString = $(argv[6])
    box.addSubview(second)
    first.nextKeyView = second
  }
  alert.accessoryView = box
  alert.window.initialFirstResponder = first
  if (alert.runModal != 1000) return '' // NSAlertFirstButtonReturn
  return JSON.stringify({ first: first.stringValue.js, second: second ? second.stringValue.js : '' })
}
`

/** The passphrase window, through `osascript`; `run` is replaced by the tests. Answers the passphrase, or `null` when
 * the person cancelled; a window that could not be shown is an error, with what osascript said. */
export function macPassphrase(run: Run = defaultRun): (kind: PassphraseKind) => Promise<string | null> {
  return passphraseWindow(async (words) => {
    const answer = await run('osascript', ['-l', 'JavaScript', '-e', PASSPHRASE_SCRIPT, words.kind, words.title, words.text, words.go, words.cancel, words.first, words.second])
    if (answer.code !== 0) throw new Error(answer.stderr.trim() || `osascript ended with ${answer.code}`)
    const out = answer.stdout.trim()
    return out === '' ? null : typedFrom(out)
  })
}

function defaultRun(program: string, args: string[]): ReturnType<Run> {
  return new Promise((resolve) => {
    execFile(program, args, { maxBuffer: 64 * 1024 }, (problem, stdout, stderr) => {
      const code = problem ? (typeof (problem as { code?: unknown }).code === 'number' ? (problem as { code: number }).code : 1) : 0
      resolve({ code, stdout: String(stdout), stderr: String(stderr || (problem ? problem.message : '')) })
    })
  })
}
