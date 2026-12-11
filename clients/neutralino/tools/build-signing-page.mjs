// Builds the Linux shell's signing page (E2.14 #914, D2206) into a folder (default: dist/signing-page/):
//   signing-page.html   a page that allows nothing but its own script: no network, no other script, no frames
//   signing-page.js     src/signing/signing-page-entry.ts with openpgp.js, one file for WebKitGTK
// The Linux shell loads it from its own URI scheme, so the document's page cannot reach it (signing_page.py).
// Generated and git-ignored; `npm run build:signing-page` writes it, packaging/debian/build-deb.sh puts it next to the
// shell.

import { build } from 'esbuild'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')
export const PAGE_FILE = 'signing-page.html'
export const SCRIPT_FILE = 'signing-page.js'
/** WebKitGTK 2.44 and newer (Ubuntu 24.04), whose JavaScript is Safari 17's. */
const TARGET = 'safari17'

export const PAGE = `<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'">
<title>Claudia signing</title>
</head>
<body>
<script src="${SCRIPT_FILE}"></script>
</body>
</html>
`

/** Writes the page and its script into `out`. */
export async function buildSigningPage(out, { quiet = false } = {}) {
  mkdirSync(out, { recursive: true })
  writeFileSync(join(out, PAGE_FILE), PAGE)
  await build({
    entryPoints: [join(root, 'src', 'signing', 'signing-page-entry.ts')],
    bundle: true,
    format: 'iife',
    platform: 'browser',
    target: TARGET,
    minify: true,
    legalComments: 'linked',
    outfile: join(out, SCRIPT_FILE),
    logLevel: quiet ? 'silent' : 'warning',
  })
  if (!quiet) console.log(`built the signing page in ${out}`)
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await buildSigningPage(process.argv[2] ?? join(root, 'dist', 'signing-page'))
}
