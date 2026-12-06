// The layout editor and the offer in the installed Windows client (E10.27, layout-editor.feature, "The same editor in
// the desktop clients"; E10.5, layouts.feature, "The same offer in the desktop clients"): a real window of Claudia
// Creates, started by its launcher, driven through its native menu.
//
// The windows.yml test job starts the window with WebView2's remote debugging on
// (WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9222) and runs this script. It attaches Playwright over
// CDP to the window's own WebView2, so what it reads is what the window shows:
//   - the shell page (the page Neutralino serves, the only one with `Neutralino`): a click on a native menu entry is
//     the `mainMenuItemClicked` event Neutralino fires there, and the menu Windows draws is what the page gives
//     `Neutralino.window.setMainMenu`, which this script records as it is handed over;
//   - the framed web app: the band, the dialogs and the canvas.
// Exit code 0 when every step held; the first one that did not is said, with a screenshot in $SHOTS.
//
// Playwright comes from web/node_modules (npm ci there); no browser is downloaded, the window is the browser.

import { mkdirSync, readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { join } from 'node:path'

const require = createRequire(new URL('../../../web/package.json', import.meta.url))
const { chromium } = require('playwright')

const CDP = `http://127.0.0.1:${process.env.CDP_PORT ?? '9222'}`
const SHOTS = process.env.SHOTS ?? 'shots'
const PASSWORD = 'Ann has a password 1'
const log = (...words) => console.log(new Date().toISOString(), ...words)

/** The key of each entry of Creates' menus as Windows shows it (`Ctrl+Shift+Alt+9`), read from the generated menu
 * definition the window's menu is built from (src/generated/menu.creates.json, D1643): what this run expects follows
 * the definition, so a key moved there (D2141) needs no change here. Written like `gtkAccelToWindowsShortcut` in
 * src/platform/windows-menu.ts for the shapes the entries checked here use (modifiers and a letter or digit). */
const KEYS = (() => {
  const definition = JSON.parse(readFileSync(new URL('../src/generated/menu.creates.json', import.meta.url), 'utf8'))
  const keys = {}
  const walk = (node) => {
    if (Array.isArray(node)) node.forEach(walk)
    else if (node && typeof node === 'object') {
      if (typeof node.id === 'string' && Array.isArray(node.accelerators) && node.accelerators.length) {
        const accelerator = node.accelerators[0]
        const name = accelerator.replace(/<(Primary|Shift|Alt)>/g, '')
        const parts = [['Primary', 'Ctrl'], ['Shift', 'Shift'], ['Alt', 'Alt']]
          .filter(([gtk]) => accelerator.includes(`<${gtk}>`))
          .map(([, windows]) => windows)
        if (/^[A-Za-z0-9]$/.test(name)) keys[node.id] = [...parts, name.toUpperCase()].join('+')
      }
      Object.values(node).forEach(walk)
    }
  }
  walk(definition)
  return keys
})()

/** The key of `id` in the menu definition; a failure when the definition gives it none this run can write. */
function keyOf(id) {
  const key = KEYS[id]
  if (!key) throw new Error(`the menu definition gives ${id} no key of letter or digit`)
  return key
}

/** Ask `check` until it gives something truthy, for at most `seconds`; its last answer, or a failure naming `what`. */
async function until(check, seconds, what) {
  const end = Date.now() + seconds * 1000
  let last
  while (Date.now() < end) {
    try {
      last = await check()
      if (last) return last
    } catch (problem) {
      last = problem
    }
    await new Promise((resolve) => setTimeout(resolve, 250))
  }
  throw new Error(`timed out after ${seconds} s waiting for ${what} (last: ${last instanceof Error ? last.message : JSON.stringify(last)})`)
}

const browser = await until(() => chromium.connectOverCDP(CDP), 120, `the window's WebView2 at ${CDP}`)
log('attached to the window over CDP')

let shell
try {
  // -- the shell page and the web app framed in it
  shell = await until(async () => {
    for (const page of browser.contexts().flatMap((c) => c.pages())) {
      if (await page.evaluate(() => typeof window.Neutralino === 'object').catch(() => false)) return page
    }
  }, 60, 'the shell page (the one with Neutralino)')
  // record each menu the shell hands to Windows from now on
  await shell.evaluate(() => {
    const native = window.Neutralino.window
    const set = native.setMainMenu.bind(native)
    native.setMainMenu = (items) => {
      window.__drawnMenu = items
      return set(items)
    }
  })
  const web = () => shell.frames().find((f) => f !== shell.mainFrame() && /^https?:/.test(f.url()))
  const frame = await until(() => web(), 90, 'the web app in the window')
  log('the web app is framed:', frame.url())

  /** A click on a native menu entry, as Neutralino reports it to the shell page. */
  const choose = (id) => shell.evaluate((entry) => window.Neutralino.events.dispatch('mainMenuItemClicked', { id: entry }), id)
  /** The entries of the menu Windows shows now, by id: [words, key]. */
  const drawn = async () => {
    const menu = await shell.evaluate(() => window.__drawnMenu ?? null)
    const out = {}
    const walk = (items) => (items ?? []).forEach((i) => (i.id && (out[i.id] = [i.text, i.shortcut ?? null]), walk(i.menuItems)))
    walk(menu)
    return out
  }

  // -- a new presentation, through the page's own front page
  await frame.waitForSelector('input[name=document]', { timeout: 60000 })
  const slides = frame.locator('.kinds [role=radio]', { hasText: 'Slides' })
  if (await slides.count()) await slides.click()
  await frame.fill('input[name=document]', 'windows-layouts')
  await frame.fill('input[name=user]', 'ann')
  await frame.fill('input[name=password]', PASSWORD)
  await frame.click('text=Create document')
  await frame.waitForSelector('[data-testid=recovery-key]', { timeout: 30000 })
  await frame.check('.modal input[type=checkbox]')
  await frame.click('.modal button:text-is("Continue")')
  await frame.waitForSelector('[data-testid=slide]', { timeout: 30000 })
  log('a presentation is open')

  // -- Format ▸ Layout in the native menu: the web's words, Windows' way of writing the keys (one definition, D1643)
  const menu = await until(async () => {
    const entries = await drawn()
    return entries['format.edit-layout'] ? entries : null
  }, 30, 'the document menu with Format ▸ Layout')
  const same = (id, words) => {
    const [text, shortcut] = menu[id] ?? []
    const key = keyOf(id)
    if (text !== words || shortcut !== key) throw new Error(`${id} shows ${JSON.stringify([text, shortcut])}, not ${words} ${key}`)
  }
  same('format.edit-layout', 'Edit This Layout…')
  same('format.new-layout', 'New Layout…')
  if (menu['format.make-placeholder']) throw new Error('Make Placeholder is shown on a slide, where it does not fit (D1645)')
  log('Format ▸ Layout shows', JSON.stringify([menu['format.edit-layout'], menu['format.new-layout']]))

  // -- Edit This Layout… on a slide that follows Basic: built in, New layout… makes one from it and opens it
  await choose('format.edit-layout')
  await frame.waitForSelector('[data-testid=built-in-layout]:has-text("is built in and cannot be changed")', { timeout: 15000 })
  await frame.click('[data-testid=built-in-new-layout]')
  await frame.waitForSelector('[data-testid=new-layout]:has-text("Starts as a copy of “Basic”")', { timeout: 15000 })
  await frame.fill('[data-testid=new-layout-name]', 'Windows layout')
  await frame.click('[data-testid=new-layout-make]')
  await frame.waitForSelector('[data-testid=layout-band]:has-text("Editing layout “Windows layout”")', { timeout: 15000 })
  log('the editor is open on "Windows layout"')

  // -- Insert ▸ Text Box, then the native Make Placeholder once it fits
  await choose('edit.text-box')
  await frame.waitForSelector('.objects .obj.selected', { timeout: 15000 })
  const fits = await until(async () => (await drawn())['format.make-placeholder'], 15, 'Make Placeholder in the native menu')
  if (fits[0] !== 'Make Placeholder' || fits[1] !== keyOf('format.make-placeholder')) {
    throw new Error(`Make Placeholder shows ${JSON.stringify(fits)}, not ${keyOf('format.make-placeholder')}`)
  }
  await choose('format.make-placeholder')
  const label = await until(async () => {
    const said = await frame.locator('.objects .obj.placeholder .purpose').first().textContent({ timeout: 1000 })
    return said?.startsWith('Text · ') ? said : null
  }, 15, 'the text box to be drawn as a placeholder')
  log('a placeholder:', label)

  // -- Done goes back to the slide
  await frame.click('[data-testid=layout-done]')
  await until(async () => (await frame.locator('[data-testid=layout-band]').count()) === 0, 15, 'the editor to close')

  // -- the offer (E10.5, layouts.feature, "The same offer in the desktop clients"): Choose Layout… from the native
  // menu, a second slide on the new layout, a box moved with the keyboard, and the strip with the browser's words
  const choosing = (await drawn())['format.choose-layout']
  if (choosing?.[0] !== 'Choose Layout…' || !/Alt\+7$|Shift\+7$/.test(choosing?.[1] ?? '')) throw new Error(`Choose Layout… shows ${JSON.stringify(choosing)}`)
  await choose('format.choose-layout')
  await frame.click('[role=listbox] [data-layout]:has-text("Windows layout")', { timeout: 15000 })
  await frame.waitForSelector('[data-testid=layout-picker]:has-text("Windows layout")', { timeout: 15000 })
  await choose('edit.new-slide')
  await until(async () => (await frame.locator('[aria-label=slides] [role=tab]').count()) === 2, 15, 'the second slide')
  const deleting = await until(async () => (await drawn())['edit.delete-slide'], 15, 'Delete Slide in the native menu')
  if (deleting[0] !== 'Delete Slide' || !/Alt\+8$|Shift\+8$/.test(deleting[1] ?? '')) throw new Error(`Delete Slide shows ${JSON.stringify(deleting)}`)
  await frame.focus('.area')
  await shell.keyboard.press('Tab')
  await frame.waitForSelector('.objects .obj.selected', { timeout: 15000 })
  await shell.keyboard.press('ArrowRight')
  await frame.waitForSelector('[data-testid=layout-offer]', { timeout: 15000 })
  const offered = await frame.locator('[data-testid=layout-offer] button').allInnerTexts()
  const want = ['Update layout · 2 slides instead', 'New layout from this slide', 'Undo']
  if (JSON.stringify(offered.map((w) => w.trim())) !== JSON.stringify(want)) throw new Error(`the strip offers ${JSON.stringify(offered)}`)
  log('the strip offers', JSON.stringify(offered))
  await frame.click('[data-testid=offer-undo]')
  await until(async () => (await frame.locator('[data-testid=layout-offer]').count()) === 0, 15, 'the offer to go')
  await choose('edit.delete-slide')
  await until(async () => (await frame.locator('[aria-label=slides] [role=tab]').count()) === 1, 15, 'the slide to be deleted')
  log('the offer, Choose Layout… and Delete Slide work in the Windows client')
  mkdirSync(SHOTS, { recursive: true })
  await shell.screenshot({ path: join(SHOTS, 'windows-layout-editor.png') })
  log('the layout editor works in the Windows client')
  await browser.close()
} catch (problem) {
  console.error('FAILED:', problem.message)
  if (shell) {
    mkdirSync(SHOTS, { recursive: true })
    await shell.screenshot({ path: join(SHOTS, 'windows-layout-editor-failed.png') }).catch(() => {})
  }
  await browser.close().catch(() => {})
  process.exit(1)
}
