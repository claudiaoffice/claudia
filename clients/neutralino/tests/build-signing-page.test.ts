// The Linux shell's signing page (E2.14 #914, D2206), as tools/build-signing-page.mjs builds it: one HTML file that
// allows nothing but its own script, and the script, openpgp.js included. The bundle is run here with a
// stand-in for WebKit's message handler, so the page is checked end to end without a web view.
import { mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import vm from 'node:vm'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'
// @ts-expect-error the build tool is plain JavaScript
import { PAGE_FILE, SCRIPT_FILE, buildSigningPage } from '../tools/build-signing-page.mjs'

interface PageGlobals {
  webkit?: { messageHandlers: { signing: { postMessage(value: string): void } } }
  claudiaSigning?: (json: string) => void
}
const page = globalThis as PageGlobals

/** Runs the built script in this realm (one realm, as in WebKit; a vm context's own Uint8Array would not be
 * openpgp.js's), with a stand-in for WebKit's message handler. Returns what the page posts. */
function loadPage(): string[] {
  const replies: string[] = []
  page.webkit = { messageHandlers: { signing: { postMessage: (value: string) => replies.push(value) } } }
  vm.runInThisContext(readFileSync(join(out, SCRIPT_FILE), 'utf8'))
  return replies
}

function ask(json: string): void {
  page.claudiaSigning!(json)
}

let out: string
beforeAll(async () => {
  out = mkdtempSync(join(tmpdir(), 'claudia-signing-page-'))
  await buildSigningPage(out, { quiet: true })
}, 60_000)
afterAll(() => {
  rmSync(out, { recursive: true, force: true })
  delete page.webkit
  delete page.claudiaSigning
})

describe('the signing page', () => {
  it('allows only its own script: no network, no other script, no frames', () => {
    const html = readFileSync(join(out, PAGE_FILE), 'utf8')
    const policy = /<meta http-equiv="Content-Security-Policy" content="([^"]+)">/.exec(html)?.[1]
    expect(policy).toBe("default-src 'none'; script-src 'self'")
    expect(html).toContain(`<script src="${SCRIPT_FILE}"></script>`)
  })

  it('answers a request through the message handler, as the shell asks it', async () => {
    const replies = loadPage()
    ask(JSON.stringify({ id: 'r1', op: 'create', name: 'Tobi', email: 'tobi@example.org', passphrase: 'test passphrase' }))
    await expect.poll(() => replies.length, { timeout: 30_000 }).toBe(1)
    expect(JSON.parse(replies[0]!)).toMatchObject({ id: 'r1', ok: true, key: { userIds: ['Tobi <tobi@example.org>'] } })
  }, 60_000)

  it('answers what is not JSON as a bad request instead of throwing', async () => {
    const replies = loadPage()
    ask('{not json')
    await expect.poll(() => replies.length).toBe(1)
    expect(JSON.parse(replies[0]!)).toMatchObject({ ok: false, problem: 'bad_request' })
  })
})
