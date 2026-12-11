// Windows' passphrase window for the signing key (E2.14 #914, D2209): typed in a window of the desktop app, never in
// the page, which the server serves. Like the Open dialog (windows-dialogs.ts) it is Windows Forms shown by PowerShell,
// top-most so it comes up in front of the Claudia window, with password fields (`UseSystemPasswordChar`).
//
// The window's words go in the environment, so nothing in them can change what PowerShell runs; what the person typed
// comes back as JSON on standard output (UTF-8) and goes to the caller and nowhere else: not logged, never on a command
// line. What it says and checks is shared with the Mac (signing/passphrase-window.ts).
//
// Not run on a real Windows machine yet: the tests fake PowerShell.

import { execFile } from 'node:child_process'
import type { PassphraseKind } from '../signing/desk.js'
import { passphraseWindow, typedFrom } from '../signing/passphrase-window.js'

export type Run = (program: string, args: string[], env: Record<string, string>) => Promise<{ code: number; stdout: string; stderr: string }>

/** Reads CLAUDIA_KIND (`new`/`unlock`), CLAUDIA_TITLE, CLAUDIA_TEXT, CLAUDIA_GO, CLAUDIA_CANCEL, CLAUDIA_FIRST and
 * CLAUDIA_SECOND; prints `{"first", "second"}` as JSON, or nothing when the person cancelled. */
export const PASSPHRASE_SCRIPT = [
  '$ErrorActionPreference = "Stop"',
  '[Console]::OutputEncoding = [System.Text.Encoding]::UTF8',
  'Add-Type -AssemblyName System.Windows.Forms',
  'Add-Type -AssemblyName System.Drawing',
  '[System.Windows.Forms.Application]::EnableVisualStyles()',
  '$two = $env:CLAUDIA_KIND -eq "new"',
  '$form = New-Object System.Windows.Forms.Form -Property @{ Text = $env:CLAUDIA_TITLE; TopMost = $true; FormBorderStyle = "FixedDialog"; MaximizeBox = $false; MinimizeBox = $false; ShowInTaskbar = $true; StartPosition = "CenterScreen"; AutoSize = $true; AutoSizeMode = "GrowAndShrink"; Padding = (New-Object System.Windows.Forms.Padding 12) }',
  '$panel = New-Object System.Windows.Forms.FlowLayoutPanel -Property @{ FlowDirection = "TopDown"; WrapContents = $false; AutoSize = $true }',
  'function Add-Label($text) { $panel.Controls.Add((New-Object System.Windows.Forms.Label -Property @{ Text = $text; AutoSize = $true; MaximumSize = (New-Object System.Drawing.Size 360, 0) })) }',
  'Add-Label $env:CLAUDIA_TEXT',
  'Add-Label $env:CLAUDIA_FIRST',
  '$first = New-Object System.Windows.Forms.TextBox -Property @{ UseSystemPasswordChar = $true; Width = 360 }',
  '$panel.Controls.Add($first)',
  '$second = New-Object System.Windows.Forms.TextBox -Property @{ UseSystemPasswordChar = $true; Width = 360 }',
  'if ($two) { Add-Label $env:CLAUDIA_SECOND; $panel.Controls.Add($second) }',
  '$buttons = New-Object System.Windows.Forms.FlowLayoutPanel -Property @{ FlowDirection = "RightToLeft"; AutoSize = $true; MinimumSize = (New-Object System.Drawing.Size 360, 0) }',
  '$cancel = New-Object System.Windows.Forms.Button -Property @{ Text = $env:CLAUDIA_CANCEL; DialogResult = [System.Windows.Forms.DialogResult]::Cancel; AutoSize = $true }',
  '$go = New-Object System.Windows.Forms.Button -Property @{ Text = $env:CLAUDIA_GO; DialogResult = [System.Windows.Forms.DialogResult]::OK; AutoSize = $true }',
  '$buttons.Controls.Add($cancel); $buttons.Controls.Add($go)',
  '$panel.Controls.Add($buttons)',
  '$form.Controls.Add($panel)',
  '$form.AcceptButton = $go; $form.CancelButton = $cancel',
  '$form.Add_Shown({ $form.Activate(); [void]$first.Focus() })',
  '$answer = $form.ShowDialog()',
  'if ($answer -eq [System.Windows.Forms.DialogResult]::OK) { [Console]::Out.Write((@{ first = $first.Text; second = $second.Text } | ConvertTo-Json -Compress)) }',
  '$first.Text = ""; $second.Text = ""',
  '$form.Dispose()',
].join('\n')

/** The passphrase window, through PowerShell; `run` is replaced by the tests. Answers the passphrase, or `null` when
 * the person cancelled; a window that could not be shown is an error, with what PowerShell said. */
export function windowsPassphrase(run: Run = defaultRun): (kind: PassphraseKind) => Promise<string | null> {
  return passphraseWindow(async (words) => {
    const answer = await run('powershell.exe', ['-NoProfile', '-NonInteractive', '-STA', '-ExecutionPolicy', 'Bypass', '-Command', PASSPHRASE_SCRIPT], {
      CLAUDIA_KIND: words.kind,
      CLAUDIA_TITLE: words.title,
      CLAUDIA_TEXT: words.text,
      CLAUDIA_GO: words.go,
      CLAUDIA_CANCEL: words.cancel,
      CLAUDIA_FIRST: words.first,
      CLAUDIA_SECOND: words.second,
    })
    if (answer.code !== 0) throw new Error(answer.stderr.trim() || `PowerShell ended with ${answer.code}`)
    const out = answer.stdout.trim()
    return out === '' ? null : typedFrom(out)
  })
}

function defaultRun(program: string, args: string[], env: Record<string, string>): ReturnType<Run> {
  return new Promise((resolve) => {
    execFile(program, args, { env: { ...process.env, ...env }, windowsHide: true, maxBuffer: 64 * 1024 }, (problem, stdout, stderr) => {
      const code = problem ? (typeof (problem as { code?: unknown }).code === 'number' ? (problem as { code: number }).code : 1) : 0
      resolve({ code, stdout: String(stdout), stderr: String(stderr || (problem ? problem.message : '')) })
    })
  })
}
